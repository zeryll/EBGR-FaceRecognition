"""
Membuat tabel-tabel Bab IV (Tabel 13-19) langsung dari log hasil pengujian.

    venv\\Scripts\\python.exe buat_tabel_bab4.py

Sumber data: hasil_uji/untuk_bab4/*.csv (dibangun otomatis oleh kumpulkan_hasil_uji.py
dari hasil_uji/lembar_uji_*.csv + log Raspberry Pi).
Keluaran   : hasil_uji/untuk_bab4/tabel_bab4.md (markdown siap tempel ke Word).

Opsi:
    --sumber <folder>    folder yang berisi untuk_bab4/ (bawaan: hasil_uji)
    --keluaran <file>    path file markdown keluaran
    --tidak-kumpul       jangan jalankan kumpulkan_hasil_uji.py dulu
"""
import csv
import io
import math
import os
import subprocess
import sys
from collections import defaultdict
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
HASIL = os.path.join(BASE, 'hasil_uji')
KUMPUL = os.path.join(BASE, 'kumpulkan_hasil_uji.py')

AMBANG_UJI = [0.40, 0.45, 0.50, 0.55, 0.60]
URUT_SKENARIO = {'cahaya': 0, 'jarak': 1, 'pose': 2, 'aksesoris': 3}


def baca(path):
    if not os.path.exists(path):
        return [], []
    raw = open(path, encoding='utf-8-sig').read()
    rd = csv.DictReader(io.StringIO(raw), delimiter=';')
    rows = [{(k or '').strip(): (v or '').strip() for k, v in r.items() if k} for r in rd]
    return rd.fieldnames or [], [r for r in rows if any(r.values())]


def num(x):
    try:
        return float(str(x).replace(',', '.').strip())
    except (TypeError, ValueError):
        return None


def stat(xs):
    xs = [x for x in xs if x is not None]
    n = len(xs)
    if not n:
        return {'n': 0, 'rata': None, 'sd': None, 'min': None, 'maks': None}
    rata = sum(xs) / n
    sd = math.sqrt(sum((x - rata) ** 2 for x in xs) / (n - 1)) if n > 1 else None
    return {'n': n, 'rata': rata, 'sd': sd, 'min': min(xs), 'maks': max(xs)}


def angka(x, d=0):
    if x is None:
        return '–'
    s = f'{x:,.{d}f}'
    return s.replace(',', '_').replace('.', ',').replace('_', '.')


def persen(x, d=1):
    return '–' if x is None else angka(x, d) + '%'


def baris_stat(s, d=0):
    return [str(s['n']), angka(s['rata'], d) if s['n'] else '–',
            angka(s['sd'], d) if s['sd'] is not None else '–',
            angka(s['min'], d) if s['n'] else '–', angka(s['maks'], d) if s['n'] else '–']


def _dikenali_benar(r):
    if (r.get('hasil_sistem') or '').lower() != 'matched':
        return False
    asli = (r.get('id_tamu_sebenarnya') or '').strip()
    return (not asli) or (r.get('id_tamu_dikenali') or '') == asli


def _label_kondisi(sk, nilai, r):
    nilai = (nilai or '').strip()
    if sk == 'pose':
        return f'Pose {nilai}°' if nilai and nilai[-1].isdigit() else f'Pose {nilai}'
    if sk == 'aksesoris':
        return f'Aksesoris {nilai}'
    if sk == 'jarak':
        return f'Jarak {nilai} m'
    pose = (r.get('pose') or '').strip()
    return f'Cahaya {nilai}' + (f', {pose}' if pose else '')


def tabel13(rows):
    if not rows:
        return ['Belum ada data check-out.']
    kol_sken = {'jarak': 'jarak_m', 'cahaya': 'cahaya', 'pose': 'pose', 'aksesoris': 'aksesoris'}
    grup = defaultdict(list)
    for r in rows:
        sk = (r.get('skenario') or 'jarak').strip().lower()
        if sk not in kol_sken:
            sk = 'jarak'
        grup[(sk, r.get(kol_sken[sk], ''))].append(r)

    out = ['| Kondisi uji | Jarak (m) | Cahaya (kecerahan) | Pemindaian | Wajah terdeteksi | Dikenali benar | Tingkat deteksi |',
           '| --- | --- | --- | ---: | ---: | ---: | ---: |']
    tot_det = tot_benar = tot_n = 0
    for (sk, nilai), rs in sorted(grup.items(), key=lambda kv: (URUT_SKENARIO.get(kv[0][0], 9), kv[0][1])):
        n = len(rs)
        det = sum(1 for r in rs if (r.get('hasil_sistem') or '').lower() in ('matched', 'not_matched'))
        benar = sum(1 for r in rs if _dikenali_benar(r))
        tot_n += n
        tot_det += det
        tot_benar += benar
        jarak = ', '.join(sorted({(r.get('jarak_m') or '–') for r in rs}))
        cahaya = ', '.join(sorted({(r.get('cahaya') or '–') for r in rs}))
        kec = [num(r.get('kecerahan')) for r in rs if num(r.get('kecerahan')) is not None]
        if kec:
            rng = angka(min(kec), 1) if min(kec) == max(kec) else f'{angka(min(kec), 1)}–{angka(max(kec), 1)}'
            cahaya = f'{cahaya} (kecerahan {rng})'
        out.append(f'| {_label_kondisi(sk, nilai, rs[0])} | {jarak} | {cahaya} | {n} | {det} | {benar} | '
                   f'{persen(det / n * 100 if n else None)} |')
    out.append(f'| **Jumlah** | | | **{tot_n}** | **{tot_det}** | **{tot_benar}** | '
               f'**{persen(tot_det / tot_n * 100 if tot_n else None)}** |')
    return out


def tabel14(rows):
    cm = {'tp': 0, 'fn': 0, 'fp_salah': 0, 'fp': 0, 'tn': 0, 'ada_asing': False}
    if not rows:
        return ['Belum ada data check-out.'], cm
    daftar = [r for r in rows if (r.get('terdaftar') or '').lower() != 'tidak']
    asing = [r for r in rows if (r.get('terdaftar') or '').lower() == 'tidak']
    tp = sum(1 for r in daftar if _dikenali_benar(r))
    fp_salah = sum(1 for r in daftar if (r.get('hasil_sistem') or '').lower() == 'matched' and not _dikenali_benar(r))
    fn = sum(1 for r in daftar if (r.get('hasil_sistem') or '').lower() == 'not_matched')
    fp = sum(1 for r in asing if (r.get('hasil_sistem') or '').lower() == 'matched')
    tn = sum(1 for r in asing if (r.get('hasil_sistem') or '').lower() == 'not_matched')
    cm = {'tp': tp, 'fn': fn, 'fp_salah': fp_salah, 'fp': fp, 'tn': tn, 'ada_asing': bool(asing)}
    if asing:
        baris_asing = [f'FP = {fp}', f'TN = {tn}']
    else:
        baris_asing = ['FP = tidak diuji', 'TN = tidak diuji']
    tabel = ['| Kondisi sebenarnya | Diterima (matched) | Ditolak (not_matched) |',
             '| --- | --- | --- |',
             f'| Tamu terdaftar | TP = {tp}; FP salah orang = {fp_salah} | FN = {fn} |',
             f'| Orang tidak terdaftar | {baris_asing[0]} | {baris_asing[1]} |',
             '',
             f'_TP={tp}, FN={fn}, FP salah orang={fp_salah}, FP={fp}, TN={tn}._']
    return tabel, cm


def tabel15(rows, cm):
    n = cm['tp'] + cm['fn'] + cm['fp'] + cm['tn']
    recall = cm['tp'] / (cm['tp'] + cm['fn']) * 100 if (cm['tp'] + cm['fn']) else None
    akurasi = (cm['tp'] + cm['tn']) / n * 100 if n else None
    presisi = cm['tp'] / (cm['tp'] + cm['fp']) * 100 if (cm['tp'] + cm['fp']) else None
    f1 = (2 * presisi * recall / (presisi + recall)) if (presisi is not None and recall is not None and (presisi + recall)) else None
    frr = cm['fn'] / (cm['fn'] + cm['tp']) * 100 if (cm['fn'] + cm['tp']) else None
    far = cm['fp'] / (cm['fp'] + cm['tn']) * 100 if (cm['fp'] + cm['tn']) else None
    det = sum(1 for r in rows if (r.get('hasil_sistem') or '').lower() in ('matched', 'not_matched'))
    total = len(rows)
    tdet = det / total * 100 if total else None

    def ket(nilai, f=False):
        if nilai is None:
            return 'Tidak dapat dihitung'
        if f:
            return 'Memenuhi' if nilai >= 90 else 'Tidak memenuhi'
        return '–'

    out = ['| Metrik | Nilai | Kriteria minimal | Keterangan |',
           '| --- | ---: | ---: | --- |',
           f'| Recall | {persen(recall)} ({cm["tp"]}/{cm["tp"] + cm["fn"]}) | 90% | {ket(recall, True)} |',
           f'| Akurasi | {persen(akurasi)} ({cm["tp"] + cm["tn"]}/{n}) | 90% | {ket(akurasi, True)} |',
           f'| Presisi | {persen(presisi)} ({cm["tp"]}/{cm["tp"] + cm["fp"]}) | 90% | {ket(presisi, True)} |',
           f'| F1-score | {persen(f1)} | – | – |',
           f'| FRR | {persen(frr)} ({cm["fn"]}/{cm["fn"] + cm["tp"]}) | – | {"Tidak ada tamu terdaftar yang ditolak" if not cm["fn"] else ""} |',
           f'| FAR | {"Tidak dapat dihitung" if far is None else persen(far)} | – | '
           f'{"Tidak ada orang tidak terdaftar; lihat Tabel 12" if far is None else ""} |',
           f'| Tingkat deteksi | {persen(tdet)} ({det}/{total}) | – | Termasuk kegagalan deteksi wajah |']
    return out


def tabel16(rows):
    valid = [r for r in rows if (r.get('hasil_sistem') or '').lower() in ('matched', 'not_matched')
             and (r.get('terdaftar') or '').lower() != 'tidak']
    ds = [num(r.get('distance')) for r in valid]
    ds = [d for d in ds if d is not None]
    out = ['| Ambang (t) | TP | FN | Recall | FRR | Orang tidak terdaftar diterima keliru (Tabel 12) |',
           '| --- | ---: | ---: | ---: | ---: | ---: |']
    for t in AMBANG_UJI:
        tp = sum(1 for d in ds if d < t)
        fn = len(ds) - tp
        rec = tp / (tp + fn) * 100 if (tp + fn) else None
        frr = fn / (tp + fn) * 100 if (tp + fn) else None
        out.append(f'| {angka(t, 2)} | {tp} | {fn} | {persen(rec)} | {persen(frr)} | – |')
    out += ['', '_Kolom "Orang tidak terdaftar diterima keliru" diisi dari simulasi Tabel 12 (bukan dari log)._']
    return out


def tabel17(rows):
    if not rows:
        return ['Belum ada data check-in.'], ['Belum ada data.']
    per_id = defaultdict(list)
    for r in rows:
        per_id[r.get('id_tamu') or ''].append(r)
    foto = {1: [], 2: [], 3: []}
    total = []
    for id_tamu, rs in per_id.items():
        attempt = {}
        selesai = False
        for r in rs:
            if selesai:
                break
            st = (r.get('status') or '').strip()
            try:
                fk = int(float((r.get('foto_ke') or '').replace(',', '.')))
            except (ValueError, TypeError):
                fk = None
            lat = num(r.get('latency_ms'))
            if st in ('captured', 'complete') and fk in (1, 2, 3):
                if lat is not None:
                    foto[fk].append(lat)
                attempt[fk] = lat
                if st == 'complete':
                    if all(attempt.get(k) is not None for k in (1, 2, 3)):
                        total.append(sum(attempt[k] for k in (1, 2, 3)))
                    selesai = True
            elif st == 'fail' and (r.get('reason') or '').strip().lower() == 'inconsistent':
                attempt = {}
    s1, s2, s3, st = stat(foto[1]), stat(foto[2]), stat(foto[3]), stat(total)
    out = ['| Permintaan | n | Rata-rata (ms) | Simpangan baku (ms) | Minimum (ms) | Maksimum (ms) |',
           '| --- | ---: | ---: | ---: | ---: | ---: |',
           '| Foto ke-1 | ' + ' | '.join(baris_stat(s1)) + ' |',
           '| Foto ke-2 | ' + ' | '.join(baris_stat(s2)) + ' |',
           '| Foto ke-3 (termasuk uji konsistensi, pengiriman, dan penyimpanan) | ' + ' | '.join(baris_stat(s3)) + ' |',
           '| Total tiga foto per pendaftaran | ' + ' | '.join(baris_stat(st)) + ' |']

    gagal = [r for r in rows if (r.get('status') or '').strip() == 'fail']
    gagal_lat = [num(r.get('latency_ms')) for r in gagal if num(r.get('latency_ms')) is not None]
    per_reason = defaultdict(list)
    for r in gagal:
        per_reason[(r.get('reason') or '–').strip() or '–'].append(num(r.get('latency_ms')))
    out2 = []
    if gagal:
        sg = stat(gagal_lat)
        out2 += [f'- Permintaan gagal validasi: n={len(gagal)}, rata-rata {angka(sg["rata"], 0) if sg["n"] else "–"} ms '
                 f'(rentang {angka(sg["min"], 0)}–{angka(sg["maks"], 0)} ms).']
        for k, xs in sorted(per_reason.items()):
            s = stat(xs)
            out2.append(f'  - {k}: n={len(xs)}, rata-rata {angka(s["rata"], 0) if s["n"] else "–"} ms')
    return out, out2


def tabel18(rows):
    if not rows:
        return ['Belum ada data check-out.']
    valid = [r for r in rows if (r.get('hasil_sistem') or '').lower() in ('matched', 'not_matched')]
    semua = rows
    sv = stat([num(r.get('latency_ms')) for r in valid])
    sa = stat([num(r.get('latency_ms')) for r in semua])
    return ['| Kelompok pemindaian | n | Rata-rata (ms) | Simpangan baku (ms) | Minimum (ms) | Maksimum (ms) |',
            '| --- | ---: | ---: | ---: | ---: | ---: |',
            '| Lolos validasi (sampai pencocokan) | ' + ' | '.join(baris_stat(sv)) + ' |',
            '| Seluruh pemindaian | ' + ' | '.join(baris_stat(sa)) + ' |']


def tabel19(rows):
    if not rows:
        return ['Belum ada data sumber daya.']
    label = {'idle': 'Idle (engine.py berjalan, tanpa sesi)',
             'stream': 'Sesi aktif dengan stream',
             'capture': 'Saat pemrosesan capture'}
    grup = defaultdict(list)
    for r in rows:
        grup[(r.get('kondisi') or '').strip().lower()].append(r)
    out = ['| Kondisi | Jumlah sampel | CPU (%) | RAM terpakai (MB) | Suhu (°C) |',
           '| --- | ---: | ---: | ---: | ---: |']
    for k in ('idle', 'stream', 'capture'):
        rs = grup.get(k, [])
        if not rs:
            continue
        cpu = stat([num(r.get('cpu_persen')) for r in rs])
        ram = stat([num(r.get('ram_terpakai_mb')) for r in rs])
        suhu = stat([num(r.get('suhu_c')) for r in rs])
        out.append(f'| {label[k]} | {len(rs)} | {angka(cpu["rata"], 1)} | {angka(ram["rata"], 0)} | {angka(suhu["rata"], 1)} |')
    for k, rs in grup.items():
        if k not in label:
            out.append(f'| {k or "lain"} | {len(rs)} | | | |')
    return out


def tahap_rpi(rows):
    if not rows:
        return []
    kolom = ['blur_ms', 'deteksi_ms', 'vektor_ms', 'ambil_data_ms', 'cocok_ms', 'konsistensi_ms', 'kirim_ms', 'total_rpi_ms']
    grup = defaultdict(list)
    for r in rows:
        if r.get('status') in ('captured', 'complete', 'matched', 'not_matched'):
            grup[(r.get('mode'), r.get('status'))].append(r)
    out = ['| Mode | Status | n | ' + ' | '.join(k.replace('_ms', '') for k in kolom) + ' |',
           '|' + ' --- |' * (len(kolom) + 3)]
    for (mode, st), rs in sorted(grup.items()):
        nilai = []
        for k in kolom:
            xs = [num(r.get(k)) for r in rs if num(r.get(k)) is not None]
            nilai.append(angka(sum(xs) / len(xs), 1) if xs else '–')
        out.append(f'| {mode} | {st} | {len(rs)} | ' + ' | '.join(nilai) + ' |')
    return out


def main():
    args = sys.argv[1:]
    sumber = HASIL
    keluaran = None
    if '--sumber' in args:
        sumber = os.path.abspath(args[args.index('--sumber') + 1])
    if '--keluaran' in args:
        keluaran = os.path.abspath(args[args.index('--keluaran') + 1])

    if sumber == HASIL and '--tidak-kumpul' not in args and os.path.exists(KUMPUL):
        print('Menjalankan kumpulkan_hasil_uji.py ...')
        subprocess.run([sys.executable, KUMPUL], cwd=BASE,
                       env=dict(os.environ, PYTHONIOENCODING='utf-8'))

    bab4 = os.path.join(sumber, 'untuk_bab4')
    if not os.path.isdir(bab4):
        print(f'[!] Folder {bab4} belum ada. Jalankan dulu: venv\\Scripts\\python.exe kumpulkan_hasil_uji.py')
        sys.exit(1)

    _, co = baca(os.path.join(bab4, 'lembar_uji_checkout.csv'))
    _, ci = baca(os.path.join(bab4, 'lembar_uji_checkin.csv'))
    _, sd = baca(os.path.join(bab4, 'lembar_uji_sumberdaya.csv'))
    _, cap = baca(os.path.join(bab4, 'waktu_tahap_rpi.csv'))

    md = [f'# Tabel Bab IV — dibuat otomatis ({datetime.now():%Y-%m-%d %H:%M})', '',
          'Sumber: `hasil_uji/untuk_bab4/` (log hasil pengujian otomatis).', '']

    md += ['## Tabel 13. Hasil pemindaian check-out pada setiap kondisi pengujian', ''] + tabel13(co) + ['']

    t14, cm = tabel14(co)
    md += ['## Tabel 14. Confusion matrix pengujian verifikasi', ''] + t14 + ['']
    md += ['## Tabel 15. Nilai metrik evaluasi verifikasi', ''] + tabel15(co, cm) + ['']
    md += ['## Tabel 16. Hasil verifikasi apabila ambang jarak diturunkan', ''] + tabel16(co) + ['']

    t17, gagal_info = tabel17(ci)
    md += ['## Tabel 17. Latency proses check-in', ''] + t17
    if gagal_info:
        md += [''] + gagal_info
    md += ['']
    md += ['## Tabel 18. Latency proses check-out', ''] + tabel18(co) + ['']
    md += ['## Tabel 19. Pemakaian sumber daya Raspberry Pi 4B (RAM 4 GB)', ''] + tabel19(sd) + ['']

    t_tahap = tahap_rpi(cap)
    if t_tahap:
        md += ['## Lampiran: Rata-rata waktu tiap tahap di Raspberry Pi (ms, pemindaian lolos validasi)', ''] + t_tahap + ['']

    md += ['---', '', '_File ini dihasilkan otomatis oleh `buat_tabel_bab4.py`; jangan diedit manual._']

    if not keluaran:
        keluaran = os.path.join(bab4, 'tabel_bab4.md')
    os.makedirs(os.path.dirname(keluaran), exist_ok=True)
    with open(keluaran, 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(md) + '\n')
    print(f'Tabel Bab IV ditulis ke: {keluaran}')


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    main()
