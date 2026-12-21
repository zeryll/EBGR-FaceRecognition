"""
Mengumpulkan SEMUA hasil pengujian (laptop + Raspberry Pi) menjadi lembar Bab IV, lalu
langsung menjalankan PENULISAN/analisis/analisis_pengujian.py.

    venv\\Scripts\\python.exe kumpulkan_hasil_uji.py            # pratinjau: hasil di hasil_uji/untuk_bab4/
    venv\\Scripts\\python.exe kumpulkan_hasil_uji.py --salin    # + salin ke PENULISAN/analisis & jalankan analisis

Opsi:
    --rpi <folder>      folder berisi CSV dari RPi (bawaan: ../Raspberry_Engine/hasil_uji)
    --banyak-subjek     jangan anggap semua scan milik satu orang (lihat "Mode satu subjek")

Yang dikerjakan otomatis:
  1. Check-in  : hasil_uji/lembar_uji_checkin.csv disalin apa adanya.
  2. Check-out : hasil_uji/lembar_uji_checkout.csv, dengan perbaikan label:
       - cahaya ditentukan dari kecerahan citra (redup < 80, terang >= 160, selain itu sedang);
       - skenario ditentukan dari kondisi: faktor yang berbeda dari kondisi standar
         (1,0 m · sedang · frontal · tanpa). Jika semua standar, skenario dari Panel dipakai.
         Jika > 1 faktor berbeda, faktor yang diuji = pose > aksesoris > jarak > cahaya, dan
         kondisi lainnya dicantumkan di tabel "Kondisi latar" (wajib disebut di naskah);
       - --banyak-subjek: kode S.. = terdaftar, N.. = tidak terdaftar, ID sebenarnya = ID check-in
         terakhir milik kode itu sebelum scan;
       - Mode satu subjek (bawaan): kode_subjek = S01, terdaftar = ya, dan
         id_tamu_sebenarnya = ID check-in terakhir yang berhasil sebelum scan tersebut.
  3. Integrasi : I4 dan I5 dari basis data + folder foto, I6 dan I7 dari hasil_uji/log_mqtt.csv
     (dibuat server_uji.py). I1, I2, I3, I8, I9 diisi manual di hasil_uji/integrasi_manual.csv
     (templat dibuat otomatis; isi kolom berhasil dengan ya/tidak).
  4. Sumber daya: semua lembar_uji_sumberdaya_*.csv dari RPi yang waktunya bertepatan dengan
     pengujian di laptop digabung (file uji coba di jam lain otomatis dilewati).
     File capture_*.csv yang bertepatan digabung menjadi waktu_tahap_rpi.csv.
  5. --salin: lembar lama di PENULISAN/analisis dicadangkan ke _arsip_lembar_<waktu>/, lembar baru
     disalin, lalu analisis_pengujian.py dijalankan -> PENULISAN/analisis/hasil/analisis_pengujian.md

File sumber di hasil_uji/ dan di folder RPi TIDAK diubah.
"""
import csv
import glob
import io
import os
import re
import shutil
import sqlite3
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timedelta

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(BASE, '..', '..'))
HASIL = os.path.join(BASE, 'hasil_uji')
KELUAR = os.path.join(HASIL, 'untuk_bab4')
DB = os.path.join(BASE, 'data', 'local_ebgr.db')
TAMU = os.path.join(BASE, 'data', 'tamu')
ANALISIS = os.path.join(ROOT, 'PENULISAN', 'analisis')
RPI_BAWAAN = os.path.join(BASE, '..', 'Raspberry_Engine', 'hasil_uji')

STANDAR = {'jarak_m': '1,0', 'cahaya': 'sedang', 'pose': 'frontal', 'aksesoris': 'tanpa'}
FAKTOR = {'jarak_m': 'jarak', 'cahaya': 'cahaya', 'pose': 'pose', 'aksesoris': 'aksesoris'}
PRIORITAS = ['pose', 'aksesoris', 'jarak', 'cahaya']
KODE_SATU = 'S01'
TOLERANSI_WAKTU = timedelta(minutes=20)

INTEGRASI_HEADER = ['no', 'tanggal', 'kasus', 'ulangan', 'berhasil', 'latency_ms', 'catatan']
KASUS = {
    'I1': 'I1 Status engine online', 'I2': 'I2 Status engine offline', 'I3': 'I3 Rollback check-in',
    'I4': 'I4 Enrollment tersimpan', 'I5': 'I5 Check-out tersimpan', 'I6': 'I6 Notifikasi MQTT check-in',
    'I7': 'I7 Notifikasi MQTT check-out', 'I8': 'I8 Tanpa internet', 'I9': 'I9 Hak akses user',
}
MANUAL = ['I1', 'I2', 'I3', 'I8', 'I9']

laporan = []      # baris laporan_kumpul.md
peringatan = []


def lapor(teks=''):
    laporan.append(teks)
    print(teks)


def baca(path):
    if not os.path.exists(path):
        return [], []
    raw = open(path, encoding='utf-8-sig').read()
    r = csv.DictReader(io.StringIO(raw), delimiter=';')
    rows = [{k: (v or '').strip() for k, v in row.items() if k} for row in r]
    return r.fieldnames or [], [x for x in rows if any(x.values())]


def tulis(path, header, rows):
    with open(path, 'w', newline='', encoding='utf-8-sig') as fh:
        w = csv.writer(fh, delimiter=';')
        w.writerow(header)
        for i, r in enumerate(rows, 1):
            r = dict(r, no=i)
            w.writerow([r.get(k, '') for k in header])


def num(x):
    try:
        return float((x or '').replace(',', '.'))
    except ValueError:
        return None


def waktu(x):
    try:
        return datetime.strptime(x, '%Y-%m-%d %H:%M:%S')
    except (TypeError, ValueError):
        return None


def koma(x, d=0):
    return f'{x:.{d}f}'.replace('.', ',')


def norm_jarak(x):
    v = num(x)
    return koma(v, 1) if v is not None else x


def cahaya_dari_kecerahan(kecerahan):
    v = num(kecerahan)
    if v is None:
        return None
    return 'terang' if v >= 160 else ('sedang' if v >= 80 else 'redup')


# ─── Check-in ────────────────────────────────────────────────────────────────

def olah_checkin():
    header, rows = baca(os.path.join(HASIL, 'lembar_uji_checkin.csv'))
    if not rows:
        print('[!] hasil_uji/lembar_uji_checkin.csv belum ada / kosong.')
    pendaftaran = []  # (waktu complete, id_tamu, total latency 3 foto, kode_subjek)
    per_id = defaultdict(dict)
    for r in rows:
        if r.get('status') in ('captured', 'complete') and r.get('foto_ke') in ('1', '2', '3'):
            per_id[r['id_tamu']][r['foto_ke']] = num(r.get('latency_ms'))
        if r.get('status') == 'complete' and 'enrollment:' not in r.get('catatan', ''):
            t = per_id[r['id_tamu']]
            total = sum(t.values()) if len(t) == 3 and None not in t.values() else None
            pendaftaran.append((waktu(r.get('tanggal')), r['id_tamu'], total,
                                (r.get('kode_subjek') or '').upper()))
    ok = sum(r.get('status') in ('captured', 'complete') for r in rows)
    lapor(f'- Check-in: {len(rows)} permintaan Ambil Foto, {ok} diterima, {len(pendaftaran)} pendaftaran selesai.')
    return header, rows, pendaftaran


# ─── Check-out ───────────────────────────────────────────────────────────────

def olah_checkout(pendaftaran, satu_subjek):
    header, rows = baca(os.path.join(HASIL, 'lembar_uji_checkout.csv'))
    if not rows:
        print('[!] hasil_uji/lembar_uji_checkout.csv belum ada / kosong.')
        return header, rows
    ubah = Counter()
    campuran, beda_id, tanpa_id, tanpa_kecerahan = [], [], [], []
    daftar = sorted([p for p in pendaftaran if p[0]], key=lambda p: p[0])
    for r in rows:
        no = r.get('no', '?')
        asli = dict(r)
        r['jarak_m'] = norm_jarak(r.get('jarak_m', ''))
        c = cahaya_dari_kecerahan(r.get('kecerahan'))
        if c:
            r['cahaya'] = c
        elif not (r.get('cahaya') or '').strip():
            tanpa_kecerahan.append(no)
        beda = [FAKTOR[k] for k, v in STANDAR.items() if (r.get(k) or '').lower() != v]
        if beda:
            # Lebih dari satu faktor berbeda: faktor wajah (pose, lalu aksesoris) dianggap faktor
            # yang diuji; jarak/cahaya menjadi kondisi latar dan dilaporkan di "Kondisi latar".
            r['skenario'] = next(f for f in PRIORITAS if f in beda)
            if len(beda) > 1:
                campuran.append(no)
        elif r.get('skenario') not in FAKTOR.values():
            r['skenario'] = 'jarak'
        t = waktu(r.get('tanggal'))
        if satu_subjek:
            r['kode_subjek'], r['terdaftar'] = KODE_SATU, 'ya'
            aktif = [p[1] for p in daftar if t and p[0] <= t]
            if aktif:
                r['id_tamu_sebenarnya'] = aktif[-1]
            else:
                tanpa_id.append(no)
        else:
            # Banyak subjek: kode S.. = terdaftar, N.. = tidak terdaftar; ID sebenarnya = ID
            # check-in terakhir milik kode subjek itu sebelum scan.
            kode = (r.get('kode_subjek') or '').strip().upper()
            r['kode_subjek'] = kode
            if kode.startswith('N'):
                r['terdaftar'], r['id_tamu_sebenarnya'] = 'tidak', ''
            elif kode.startswith('S'):
                r['terdaftar'] = 'ya'
                aktif = [p[1] for p in daftar if t and p[0] <= t and p[3] == kode]
                if aktif:
                    r['id_tamu_sebenarnya'] = aktif[-1]
                elif not r.get('id_tamu_sebenarnya'):
                    tanpa_id.append(no)
            else:
                tanpa_id.append(f'{no} (kode subjek kosong/tidak dikenal)')
        if r.get('hasil_sistem') == 'matched' and r.get('id_tamu_sebenarnya') and \
                r.get('id_tamu_dikenali') != r.get('id_tamu_sebenarnya'):
            beda_id.append(f"{no} (dikenali {r.get('id_tamu_dikenali')}, seharusnya {r.get('id_tamu_sebenarnya')})")
        for k in ('kode_subjek', 'terdaftar', 'id_tamu_sebenarnya', 'skenario', 'jarak_m', 'cahaya'):
            if asli.get(k, '') != r.get(k, ''):
                ubah[k] += 1
    lapor(f'- Check-out: {len(rows)} pemindaian. Label yang diperbaiki otomatis: '
          + (', '.join(f'{k} {v} baris' for k, v in ubah.items()) or 'tidak ada') + '.')
    per = Counter(r['skenario'] for r in rows)
    lapor('  Skenario hasil penentuan: ' + ', '.join(f'{k} {v}' for k, v in per.most_common()) + '.')
    if campuran:
        peringatan.append(f'{len(campuran)} scan check-out mengubah lebih dari satu faktor sekaligus. '
                          f'Faktor yang diuji ditentukan berurutan {" > ".join(PRIORITAS)}; '
                          f'kondisi lainnya WAJIB disebut di naskah (lihat "Kondisi latar").')
    lapor('')
    lapor('### Kondisi latar tiap skenario (sebutkan di Bab IV)')
    lapor('')
    lapor('| Skenario | Nilai faktor | n | Jarak (m) | Cahaya (kecerahan) | Pose | Aksesoris |')
    lapor('| --- | --- | --- | --- | --- | --- | --- |')
    kol = {v: k for k, v in FAKTOR.items()}
    grup = defaultdict(list)
    for r in rows:
        grup[(r['skenario'], r.get(kol[r['skenario']], ''))].append(r)
    for (sk, nilai), rs in grup.items():
        def ragam(k):
            return ', '.join(sorted({x.get(k, '') or '–' for x in rs}))
        kec = [num(x.get('kecerahan')) for x in rs if num(x.get('kecerahan')) is not None]
        kec_t = (f'{koma(min(kec))}–{koma(max(kec))}' if min(kec) != max(kec) else koma(kec[0])) if kec else '–'
        lapor(f'| {sk} | {nilai} | {len(rs)} | {ragam("jarak_m")} | {ragam("cahaya")} ({kec_t}) | '
              f'{ragam("pose")} | {ragam("aksesoris")} |')
    lapor('')
    if beda_id:
        peringatan.append(f'{len(beda_id)} scan subjek terdaftar cocok ke ID tamu lain (FP salah orang). '
                          f'Jika subjeknya memang orang yang sama, cek apakah ada dua ID miliknya yang checked-in: '
                          f'baris {"; ".join(beda_id[:10])}')
    if tanpa_id:
        peringatan.append(f'{len(tanpa_id)} scan tanpa ID tamu sebenarnya (belum ada check-in berhasil untuk kode itu): baris {", ".join(tanpa_id)}')
    if tanpa_kecerahan:
        peringatan.append(f'{len(tanpa_kecerahan)} scan tanpa nilai kecerahan (kolom cahaya dari Panel dipakai): '
                          f'baris {", ".join(tanpa_kecerahan[:20])}')
    return header, rows


# ─── Integrasi ───────────────────────────────────────────────────────────────

def olah_integrasi(pendaftaran):
    rows = []
    if not os.path.exists(DB):
        peringatan.append('Basis data tidak ditemukan; I4/I5 tidak dihitung.')
        db_tamu, db_log = {}, defaultdict(list)
    else:
        con = sqlite3.connect(DB)
        con.row_factory = sqlite3.Row
        db_tamu = {r['id_tamu']: dict(r) for r in con.execute('SELECT * FROM tamu')}
        db_log = defaultdict(list)
        for r in con.execute('SELECT * FROM log_verifikasi'):
            db_log[r['id_tamu']].append(dict(r))
        con.close()
    _, mqtt = baca(os.path.join(HASIL, 'log_mqtt.csv'))
    ada_mqtt = os.path.exists(os.path.join(HASIL, 'log_mqtt.csv'))
    mqtt_ok = {(r['id_tamu'], r['event']): r for r in mqtt}

    def baris(kode, tgl, ok, lat='', cat=''):
        rows.append({'tanggal': tgl, 'kasus': KASUS[kode], 'ulangan': sum(x['kasus'] == KASUS[kode] for x in rows) + 1,
                     'berhasil': 'ya' if ok else 'tidak', 'latency_ms': lat, 'catatan': cat})

    for t, id_tamu, total, _ in pendaftaran:
        tgl = t.strftime('%Y-%m-%d %H:%M:%S') if t else ''
        foto = len(glob.glob(os.path.join(TAMU, id_tamu, '*.jpg')))
        log_in = any(l['tipe_event'] == 'check-in' and l['status_verifikasi'] == 'success'
                     for l in db_log.get(id_tamu, []))
        st = (db_tamu.get(id_tamu) or {}).get('status')
        salah = [s for s, b in ((f'foto {foto}/3', foto == 3), ('log check-in tidak ada', log_in),
                                (f'status {st}', st in ('checked-in', 'checked-out'))) if not b]
        baris('I4', tgl, not salah, koma(total) if total else '', f'{id_tamu}; ' + '; '.join(salah) if salah else id_tamu)
        if ada_mqtt:
            m = mqtt_ok.get((id_tamu, 'check-in'))
            baris('I6', tgl, m is not None, m['tunda_ms'] if m else '', id_tamu if m else f'{id_tamu}; pesan tidak kembali dari broker')
    for id_tamu, logs in db_log.items():
        out = [l for l in logs if l['tipe_event'] == 'check-out']
        if not out:
            continue
        st = (db_tamu.get(id_tamu) or {}).get('status')
        ok = st == 'checked-out' and all(l['distance_score'] is not None for l in out)
        baris('I5', '', ok, '', id_tamu if ok else f'{id_tamu}; status {st}, distance kosong?')
        if ada_mqtt:
            m = mqtt_ok.get((id_tamu, 'check-out'))
            baris('I7', '', m is not None, m['tunda_ms'] if m else '', id_tamu if m else f'{id_tamu}; pesan tidak kembali dari broker')
    if not ada_mqtt:
        peringatan.append('hasil_uji/log_mqtt.csv belum ada (data dari server_uji.py versi lama): '
                          'I6/I7 tidak dihitung otomatis. Isi lewat integrasi_manual.csv bila perlu.')

    # Kasus manual
    manual_path = os.path.join(HASIL, 'integrasi_manual.csv')
    if not os.path.exists(manual_path):
        tulis(manual_path, INTEGRASI_HEADER,
              [{'kasus': KASUS[k], 'ulangan': 1, 'berhasil': '', 'catatan': ''} for k in MANUAL])
        lapor(f'- Templat kasus manual dibuat: {manual_path} (isi kolom berhasil: ya/tidak).')
    _, manual = baca(manual_path)
    kosong = [r['kasus'].split()[0] for r in manual if not r.get('berhasil')]
    rows += [r for r in manual if r.get('berhasil')]
    if kosong:
        peringatan.append(f'Kasus integrasi manual belum diisi: {", ".join(kosong)} '
                          f'(isi hasil_uji/integrasi_manual.csv).')
    hit = Counter(r['kasus'].split()[0] for r in rows)
    lapor('- Integrasi: ' + (', '.join(f'{k} {v}×' for k, v in sorted(hit.items())) or 'belum ada') + '.')
    return rows


# ─── Data Raspberry Pi ───────────────────────────────────────────────────────

def rentang_laptop(*kumpulan):
    ts = [waktu(r.get('tanggal')) for rows in kumpulan for r in rows]
    ts = [t for t in ts if t]
    return (min(ts) - TOLERANSI_WAKTU, max(ts) + TOLERANSI_WAKTU) if ts else None


def waktu_sumberdaya(path, rows):
    m = re.search(r'(\d{8})_\d{6}', os.path.basename(path))
    if not m:
        return []
    hari = datetime.strptime(m.group(1), '%Y%m%d')
    hasil, sebelum = [], None
    for r in rows:
        try:
            jam = datetime.strptime(r.get('catatan', ''), '%H:%M:%S').time()
        except ValueError:
            hasil.append(None)
            continue
        t = datetime.combine(hari, jam)
        if sebelum and t < sebelum:  # lewat tengah malam
            hari += timedelta(days=1)
            t += timedelta(days=1)
        sebelum = t
        hasil.append(t)
    return hasil


def olah_rpi(folder, rentang):
    sd_rows, cap_rows, cap_header = [], [], []
    if not os.path.isdir(folder):
        peringatan.append(f'Folder RPi tidak ditemukan: {folder} (Tabel sumber daya kosong).')
        return [], [], []
    for path in sorted(glob.glob(os.path.join(folder, 'lembar_uji_sumberdaya_*.csv'))):
        _, rows = baca(path)
        ts = [t for t in waktu_sumberdaya(path, rows) if t]
        pakai = bool(ts) and rentang and ts[0] <= rentang[1] and ts[-1] >= rentang[0]
        lapor(f'- RPi {os.path.basename(path)}: {ts[0]:%H:%M}–{ts[-1]:%H:%M}, {len(rows)} sampel -> '
              f'{"DIPAKAI" if pakai else "dilewati (di luar waktu pengujian)"}' if ts else
              f'- RPi {os.path.basename(path)}: tidak ada waktu -> dilewati')
        if pakai:
            sd_rows += rows
    for path in sorted(glob.glob(os.path.join(folder, 'capture_*.csv'))):
        header, rows = baca(path)
        ts = [waktu(r.get('waktu')) for r in rows]
        ts = [t for t in ts if t]
        pakai = bool(ts) and rentang and ts[0] <= rentang[1] and ts[-1] >= rentang[0]
        lapor(f'- RPi {os.path.basename(path)}: {len(rows)} capture -> {"DIPAKAI" if pakai else "dilewati"}')
        if pakai:
            cap_header = cap_header or header
            cap_rows += rows
    if not sd_rows:
        peringatan.append('Tidak ada lembar sumber daya RPi yang bertepatan dengan pengujian laptop.')
    return sd_rows, cap_header, cap_rows


def ringkas_tahap(cap_rows):
    if not cap_rows:
        return
    kolom = ['blur_ms', 'deteksi_ms', 'vektor_ms', 'ambil_data_ms', 'cocok_ms', 'konsistensi_ms', 'kirim_ms',
             'total_rpi_ms']
    grup = defaultdict(list)
    for r in cap_rows:
        if r.get('status') in ('captured', 'complete', 'matched', 'not_matched'):
            grup[(r.get('mode'), r.get('status'))].append(r)
    lapor('')
    lapor('### Rata-rata waktu tiap tahap di Raspberry Pi (ms, pemindaian lolos validasi)')
    lapor('')
    lapor('| Mode | Status | n | ' + ' | '.join(k.replace('_ms', '') for k in kolom) + ' |')
    lapor('|' + ' --- |' * (len(kolom) + 3))
    for (mode, st), rs in sorted(grup.items()):
        nilai = []
        for k in kolom:
            xs = [num(r.get(k)) for r in rs if num(r.get(k)) is not None]
            nilai.append(koma(sum(xs) / len(xs), 1) if xs else '–')
        lapor(f'| {mode} | {st} | {len(rs)} | ' + ' | '.join(nilai) + ' |')
    lapor('')


# ─── Utama ───────────────────────────────────────────────────────────────────

def main():
    salin = '--salin' in sys.argv
    satu = '--banyak-subjek' not in sys.argv
    rpi = sys.argv[sys.argv.index('--rpi') + 1] if '--rpi' in sys.argv else RPI_BAWAAN
    os.makedirs(KELUAR, exist_ok=True)

    lapor(f'# Pengumpulan hasil uji ({datetime.now():%Y-%m-%d %H:%M})')
    lapor('')
    lapor(f'Mode: {"satu subjek (semua scan = S01)" if satu else "banyak subjek (label dari Panel)"}')
    lapor('')
    h_in, r_in, pendaftaran = olah_checkin()
    h_out, r_out = olah_checkout(pendaftaran, satu)
    r_int = olah_integrasi(pendaftaran)
    sd, cap_h, cap = olah_rpi(os.path.abspath(rpi), rentang_laptop(r_in, r_out))

    hasil = {
        'lembar_uji_checkin.csv': (h_in, r_in),
        'lembar_uji_checkout.csv': (h_out, r_out),
        'lembar_uji_integrasi.csv': (INTEGRASI_HEADER, r_int),
        'lembar_uji_sumberdaya.csv': (['no', 'kondisi', 'cpu_persen', 'ram_terpakai_mb', 'ram_total_mb',
                                       'suhu_c', 'catatan'], sd),
    }
    for nama, (header, rows) in hasil.items():
        if header:
            tulis(os.path.join(KELUAR, nama), header, rows)
    if cap:
        tulis(os.path.join(KELUAR, 'waktu_tahap_rpi.csv'), cap_h, cap)
    ringkas_tahap(cap)

    if peringatan:
        lapor('## Peringatan')
        lapor('')
        for p in peringatan:
            lapor(f'- {p}')
        lapor('')
    lapor(f'Lembar siap di: {KELUAR}')

    if salin:
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        arsip = os.path.join(ANALISIS, f'_arsip_lembar_{stamp}')
        os.makedirs(arsip, exist_ok=True)
        for nama in list(hasil) + ['waktu_tahap_rpi.csv', os.path.join('hasil', 'analisis_pengujian.md')]:
            src = os.path.join(ANALISIS, nama)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(arsip, os.path.basename(nama)))
        for nama in list(hasil) + ['waktu_tahap_rpi.csv']:
            src = os.path.join(KELUAR, nama)
            if os.path.exists(src):
                shutil.copy2(src, os.path.join(ANALISIS, nama))
        lapor(f'Lembar lama dicadangkan ke {arsip}; lembar baru disalin ke {ANALISIS}.')
        lapor('Menjalankan analisis_pengujian.py ...')
        p = subprocess.run([sys.executable, 'analisis_pengujian.py'], cwd=ANALISIS,
                           capture_output=True, text=True, encoding='utf-8',
                           env=dict(os.environ, PYTHONIOENCODING='utf-8'))
        if p.returncode != 0:
            lapor('[!] analisis_pengujian.py gagal:\n' + p.stderr)
        else:
            lapor(f'Selesai -> {os.path.join(ANALISIS, "hasil", "analisis_pengujian.md")}')
    else:
        lapor('Pratinjau saja. Jalankan dengan --salin untuk menyalin ke PENULISAN/analisis dan membuat tabel Bab IV.')

    with open(os.path.join(KELUAR, 'laporan_kumpul.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(laporan) + '\n')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
