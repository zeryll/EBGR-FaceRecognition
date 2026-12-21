"""
Ringkasan otomatis hasil pengujian E-BGR (tanpa input manual Panel Uji).
Membaca hasil_uji/lembar_uji_checkin.csv dan lembar_uji_checkout.csv lalu
menulis hasil_uji/ringkasan_uji.md dan hasil_uji/ringkasan_uji.json.

Jalankan manual (opsional, server_uji.py memperbarui otomatis setiap capture):
    venv\\Scripts\\python.exe ringkas_uji_otomatis.py
"""
import csv
import io
import json
import math
import os
from collections import Counter, defaultdict
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
HASIL_DIR = os.path.join(BASE, 'hasil_uji')
CHECKIN_CSV = os.path.join(HASIL_DIR, 'lembar_uji_checkin.csv')
CHECKOUT_CSV = os.path.join(HASIL_DIR, 'lembar_uji_checkout.csv')
RINGKASAN_MD = os.path.join(HASIL_DIR, 'ringkasan_uji.md')
RINGKASAN_JSON = os.path.join(HASIL_DIR, 'ringkasan_uji.json')


def _baca(path):
    if not os.path.exists(path):
        return []
    raw = open(path, encoding='utf-8-sig').read()
    rows = []
    for r in csv.DictReader(io.StringIO(raw), delimiter=';'):
        r = {(k or '').strip(): (v or '').strip() for k, v in r.items() if k}
        if any(r.values()):
            rows.append(r)
    return rows


def _num(x):
    try:
        return float(str(x).replace(',', '.'))
    except (TypeError, ValueError):
        return None


def _stat(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return {'n': 0, 'rata': None, 'simpangan': None, 'min': None, 'maks': None}
    rata = sum(xs) / len(xs)
    sim = math.sqrt(sum((x - rata) ** 2 for x in xs) / (len(xs) - 1)) if len(xs) > 1 else None
    return {'n': len(xs), 'rata': rata, 'simpangan': sim, 'min': min(xs), 'maks': max(xs)}


def _pct(a, b):
    return (a / b * 100.0) if b else None


def _fmt(x, d=1):
    if x is None:
        return '–'
    return f'{x:.{d}f}'.replace('.', ',')


def _fmt_stat(s, d=1):
    if not s['n']:
        return ['0', '–', '–', '–', '–']
    return [str(s['n']), _fmt(s['rata'], d), _fmt(s['simpangan'], d) if s['simpangan'] is not None else '–',
            _fmt(s['min'], d), _fmt(s['maks'], d)]


def _kelas_checkout(r):
    """Klasifikasi TP/FN/FP/TN/FAIL memakai label terdaftar/id_tamu_sebenarnya."""
    hasil = (r.get('hasil_sistem') or '').strip().lower()
    if hasil == 'fail' or (hasil == '' and r.get('reason')):
        return 'FAIL'
    terdaftar = (r.get('terdaftar') or '').strip().lower() in ('ya', 'y', '1', 'true', 'terdaftar')
    if hasil == 'matched':
        if not terdaftar:
            return 'FP'
        a = r.get('id_tamu_dikenali') or ''
        b = r.get('id_tamu_sebenarnya') or ''
        if not b:
            return 'TP'  # label tidak tersedia: anggap cocok ke ID miliknya
        return 'TP' if a == b else 'FP'
    if hasil == 'not_matched':
        return 'FN' if terdaftar else 'TN'
    return '?'


def ringkas_checkin(rows):
    out = {}
    if not rows:
        return {'total': 0, 'pesan': 'Belum ada data check-in.'}
    status = Counter(r.get('status', '') for r in rows)
    reason = Counter(r.get('reason', '') for r in rows if (r.get('status') or '') == 'fail')
    ok = [r for r in rows if (r.get('status') or '') in ('captured', 'complete')]
    gagal = [r for r in rows if (r.get('status') or '') == 'fail']
    out.update({
        'total_permintaan': len(rows),
        'berhasil': len(ok),
        'gagal': len(gagal),
        'tingkat_keberhasilan_persen': _pct(len(ok), len(rows)),
        'status': dict(status),
        'alasan_gagal': dict(reason.most_common()),
    })

    # per foto ke-1/2/3 berdasarkan urutan percobaan tiap id_tamu
    per_foto = defaultdict(lambda: {'sukses': 0, 'gagal': 0, 'alasan_gagal': Counter(),
                                    'latency_ms': [], 'var_blur': [], 'kecerahan': [],
                                    'lebar_wajah_px': [], 'tinggi_wajah_px': []})
    per_id = defaultdict(list)
    for r in rows:
        per_id[r.get('id_tamu') or ''].append(r)
    pendaftaran = []
    for id_tamu, rs in per_id.items():
        target = 1
        selesai = False
        for r in rs:
            st = (r.get('status') or '').strip()
            if st not in ('captured', 'complete', 'fail'):
                continue
            if selesai:
                # baris tambahan setelah pendaftaran selesai (mis. sesi rusak): abaikan dari per-foto
                continue
            fk = _num(r.get('foto_ke'))
            if st in ('captured', 'complete') and fk in (1, 2, 3):
                target = int(fk)
            info = per_foto[target]
            if st in ('captured', 'complete'):
                info['sukses'] += 1
                if st == 'complete':
                    selesai = True
                else:
                    target = min(3, target + 1)
            elif st == 'fail':
                info['gagal'] += 1
                info['alasan_gagal'][r.get('reason', '')] += 1
                if (r.get('reason') or '').strip().lower() == 'inconsistent':
                    target = 1  # engine mereset capture_count ke 0 setelah inkonsisten
            info['latency_ms'].append(_num(r.get('latency_ms')))
            info['var_blur'].append(_num(r.get('var_blur')))
            info['kecerahan'].append(_num(r.get('kecerahan')))
            info['lebar_wajah_px'].append(_num(r.get('lebar_wajah_px')))
            info['tinggi_wajah_px'].append(_num(r.get('tinggi_wajah_px')))
        # rekap pendaftaran: hitung percobaan sampai selesai (complete) atau hingga akhir
        total_attempts = len(rs)
        complete_rows = [r for r in rs if (r.get('status') or '') == 'complete']
        sukses_foto = [r for r in rs if (r.get('status') or '') in ('captured', 'complete')]
        lat_sukses = [num for num in (_num(r.get('latency_ms')) for r in sukses_foto) if num is not None]
        enrollment_ok = False
        for r in complete_rows:
            h = (r.get('hasil_enrollment') or '').strip().lower()
            catatan = (r.get('catatan') or '').strip().lower()
            if h == 'success' or ('enrollment:' not in catatan and h in ('', 'success')):
                enrollment_ok = True
                break
        pendaftaran.append({
            'id_tamu': id_tamu,
            'total_permintaan': total_attempts,
            'foto_berhasil': len(sukses_foto),
            'gagal': sum(1 for r in rs if (r.get('status') or '') == 'fail'),
            'selesai': bool(complete_rows),
            'enrollment_ok': enrollment_ok,
            'total_latency_foto_berhasil_ms': sum(lat_sukses) if len(lat_sukses) == 3 else None,
        })

    per_foto_out = {}
    for k in sorted(per_foto):
        d = per_foto[k]
        percobaan = d['sukses'] + d['gagal']
        per_foto_out[f'foto_{k}'] = {
            'percobaan': percobaan,
            'berhasil': d['sukses'],
            'gagal': d['gagal'],
            'tingkat_keberhasilan_persen': _pct(d['sukses'], percobaan),
            'alasan_gagal': dict(d['alasan_gagal'].most_common()),
            'latency_ms': _stat(d['latency_ms']),
            'var_blur': _stat(d['var_blur']),
            'kecerahan': _stat(d['kecerahan']),
            'lebar_wajah_px': _stat(d['lebar_wajah_px']),
            'tinggi_wajah_px': _stat(d['tinggi_wajah_px']),
        }
    out['per_foto'] = per_foto_out
    out['total_gagal_validasi'] = len(gagal)
    out['rata_gagal_per_pendaftaran'] = (len(gagal) / len(pendaftaran)) if pendaftaran else None
    out['pendaftaran'] = pendaftaran
    out['latency_permintaan_ms'] = _stat([_num(r.get('latency_ms')) for r in rows])
    tot = [p['total_latency_foto_berhasil_ms'] for p in pendaftaran
           if p['total_latency_foto_berhasil_ms'] is not None]
    out['total_latency_3_foto_ms'] = _stat(tot)
    return out


def ringkas_checkout(rows):
    out = {}
    if not rows:
        return {'total': 0, 'pesan': 'Belum ada data check-out.'}
    hasil = Counter((r.get('hasil_sistem') or '').strip() for r in rows)
    gagal = [r for r in rows if (r.get('hasil_sistem') or '').strip() == 'fail']
    reason = Counter(r.get('reason', '') for r in rows if r.get('reason'))
    kelas = Counter(_kelas_checkout(r) for r in rows)
    tp, tn, fp, fn = kelas['TP'], kelas['TN'], kelas['FP'], kelas['FN']
    n = tp + tn + fp + fn
    acc = (tp + tn) / n if n else None
    pre = tp / (tp + fp) if (tp + fp) else None
    rec = tp / (tp + fn) if (tp + fn) else None
    f1 = 2 * pre * rec / (pre + rec) if pre and rec else None
    far = fp / (fp + tn) if (fp + tn) else None
    frr = fn / (fn + tp) if (fn + tp) else None

    def jarak_kelompok(sel):
        return _stat([_num(r.get('distance')) for r in sel])

    matched = [r for r in rows if (r.get('hasil_sistem') or '') == 'matched']
    not_matched = [r for r in rows if (r.get('hasil_sistem') or '') == 'not_matched']
    out.update({
        'total_pemindaian': len(rows),
        'matched': len(matched),
        'not_matched': len(not_matched),
        'fail_validasi': len(gagal),
        'alasan_gagal': dict(reason.most_common()),
        'kelas': dict(kelas),
        'confusion_matrix': {'TP': tp, 'TN': tn, 'FP': fp, 'FN': fn, 'n': n},
        'akurasi_persen': acc * 100 if acc is not None else None,
        'presisi_persen': pre * 100 if pre is not None else None,
        'recall_persen': rec * 100 if rec is not None else None,
        'f1_persen': f1 * 100 if f1 is not None else None,
        'far_persen': far * 100 if far is not None else None,
        'frr_persen': frr * 100 if frr is not None else None,
        'distance_matched': jarak_kelompok(matched),
        'distance_not_matched': jarak_kelompok(not_matched),
        'distance_semua_valid': jarak_kelompok(matched + not_matched),
        'latency_ms_semua': _stat([_num(r.get('latency_ms')) for r in rows]),
        'latency_ms_valid': _stat([_num(r.get('latency_ms')) for r in matched + not_matched]),
        'match_pct_matched': _stat([_num(r.get('match_pct')) for r in matched]),
        'var_blur_valid': _stat([_num(r.get('var_blur')) for r in matched + not_matched]),
        'kecerahan_valid': _stat([_num(r.get('kecerahan')) for r in matched + not_matched]),
        'lebar_wajah_px_valid': _stat([_num(r.get('lebar_wajah_px')) for r in matched + not_matched]),
    })
    # per kondisi (jika Panel diisi)
    for faktor in ('skenario', 'jarak_m', 'cahaya', 'pose', 'aksesoris'):
        grup = defaultdict(list)
        for r in rows:
            v = (r.get(faktor) or '').strip()
            if v:
                grup[v].append(r)
        if len(grup) > 1 or (len(grup) == 1 and list(grup.keys())[0] not in ('', 'jarak', '1,0', 'sedang', 'frontal', 'tanpa')):
            out[f'per_{faktor}'] = {
                k: {
                    'n': len(rs),
                    'matched': sum(1 for r in rs if (r.get('hasil_sistem') or '') == 'matched'),
                    'not_matched': sum(1 for r in rs if (r.get('hasil_sistem') or '') == 'not_matched'),
                    'fail': sum(1 for r in rs if (r.get('hasil_sistem') or '') == 'fail'),
                } for k, rs in grup.items()
            }
    return out


def buat_ringkasan(tulis_file=True):
    checkin_rows = _baca(CHECKIN_CSV)
    checkout_rows = _baca(CHECKOUT_CSV)
    data = {
        'dibuat': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'checkin': ringkas_checkin(checkin_rows),
        'checkout': ringkas_checkout(checkout_rows),
    }
    if tulis_file:
        os.makedirs(HASIL_DIR, exist_ok=True)
        with open(RINGKASAN_JSON, 'w', encoding='utf-8') as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
        with open(RINGKASAN_MD, 'w', encoding='utf-8') as fh:
            fh.write(_ke_markdown(data))
    return data


def _ke_markdown(data):
    out = ['# Ringkasan Otomatis Hasil Pengujian E-BGR', '',
           f"Dibuat otomatis: {data['dibuat']}", '',
           'Data mentah: `hasil_uji/lembar_uji_checkin.csv`, `hasil_uji/lembar_uji_checkout.csv`.', '']
    ci = data['checkin']
    out += ['## A. Check-in (pendaftaran)', '']
    if not ci.get('total_permintaan'):
        out += ['Belum ada data check-in.', '']
    else:
        out += [f"Total permintaan Ambil Foto: {ci['total_permintaan']}; berhasil: {ci['berhasil']}; "
                f"gagal: {ci['gagal']} (tingkat keberhasilan {_fmt(ci['tingkat_keberhasilan_persen'])}%).", '',
                f"Rata-rata gagal validasi per pendaftaran: {_fmt(ci.get('rata_gagal_per_pendaftaran'), 2)}", '',
                '### Akurasi/keberhasilan tiap foto', '',
                '| Foto ke- | Percobaan | Berhasil | Gagal | Tingkat keberhasilan | Latency rata-rata (ms) | Var blur rata-rata | Kecerahan rata-rata |',
                '| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
        for k, v in ci.get('per_foto', {}).items():
            out.append(f"| {k.replace('foto_', '')} | {v['percobaan']} | {v['berhasil']} | {v['gagal']} | "
                       f"{_fmt(v['tingkat_keberhasilan_persen'])}% | "
                       f"{_fmt(v['latency_ms']['rata'], 0)} | {_fmt(v['var_blur']['rata'])} | "
                       f"{_fmt(v['kecerahan']['rata'])} |")
        out += ['', 'Alasan gagal:', '']
        if ci.get('alasan_gagal'):
            out += ['| Alasan | Jumlah |', '| --- | ---: |']
            for k, v in ci['alasan_gagal'].items():
                out.append(f'| {k or "–"} | {v} |')
        else:
            out.append('Tidak ada kegagalan validasi.')
        out += ['', '### Latency', '',
                '| Kelompok | n | Rata-rata | Simpangan baku | Min | Maks |',
                '| --- | ---: | ---: | ---: | ---: | ---: |',
                '| Permintaan Ambil Foto (ms) | ' + ' | '.join(_fmt_stat(ci['latency_permintaan_ms'], 0)) + ' |',
                '| Total 3 foto per pendaftaran (ms) | ' + ' | '.join(_fmt_stat(ci['total_latency_3_foto_ms'], 0)) + ' |',
                '']
        out += ['### Rekap per pendaftaran', '',
                '| ID tamu | Total permintaan | Foto berhasil | Gagal | Selesai (complete) | Total latency 3 foto (ms) |',
                '| --- | ---: | ---: | ---: | --- | ---: |']
        for p in ci.get('pendaftaran', []):
            out.append(f"| {p['id_tamu']} | {p['total_permintaan']} | {p['foto_berhasil']} | {p['gagal']} | "
                       f"{'ya' if p['selesai'] else 'tidak'} | {_fmt(p['total_latency_foto_berhasil_ms'], 0)} |")
        out.append('')
    co = data['checkout']
    out += ['## B. Check-out (verifikasi)', '']
    if not co.get('total_pemindaian'):
        out += ['Belum ada data check-out.', '']
    else:
        out += [f"Total pemindaian: {co['total_pemindaian']}; matched: {co['matched']}; "
                f"not_matched: {co['not_matched']}; fail validasi: {co['fail_validasi']}.", '',
                '### Confusion matrix & metrik', '',
                '| Kondisi sebenarnya | Diterima (matched) | Ditolak (not_matched) |',
                '| --- | ---: | ---: |',
                f"| Tamu terdaftar | TP = {co['confusion_matrix']['TP']} | FN = {co['confusion_matrix']['FN']} |",
                f"| Tidak terdaftar | FP = {co['confusion_matrix']['FP']} | TN = {co['confusion_matrix']['TN']} |",
                '',
                '| Metrik | Nilai |', '| --- | ---: |',
                f"| Akurasi | {_fmt(co['akurasi_persen'])}% |",
                f"| Presisi | {_fmt(co['presisi_persen'])}% |",
                f"| Recall | {_fmt(co['recall_persen'])}% |",
                f"| F1-score | {_fmt(co['f1_persen'])}% |",
                f"| FAR | {_fmt(co['far_persen'])}% |",
                f"| FRR | {_fmt(co['frr_persen'])}% |", '',
                '### Jarak (distance) dan latency', '',
                '| Kelompok | n | Rata-rata | Simpangan baku | Min | Maks |',
                '| --- | ---: | ---: | ---: | ---: | ---: |',
                '| distance matched | ' + ' | '.join(_fmt_stat(co['distance_matched'], 4)) + ' |',
                '| distance not_matched | ' + ' | '.join(_fmt_stat(co['distance_not_matched'], 4)) + ' |',
                '| latency semua pemindaian (ms) | ' + ' | '.join(_fmt_stat(co['latency_ms_semua'], 0)) + ' |',
                '| latency pemindaian valid (ms) | ' + ' | '.join(_fmt_stat(co['latency_ms_valid'], 0)) + ' |',
                '| kecocokan matched (%) | ' + ' | '.join(_fmt_stat(co['match_pct_matched'], 1)) + ' |',
                '',
                '### Alasan gagal validasi', '']
        if co.get('alasan_gagal'):
            out += ['| Alasan | Jumlah |', '| --- | ---: |']
            for k, v in co['alasan_gagal'].items():
                out.append(f'| {k or "–"} | {v} |')
        else:
            out.append('Tidak ada kegagalan validasi.')
        out.append('')
        for faktor in ('skenario', 'jarak_m', 'cahaya', 'pose', 'aksesoris'):
            if f'per_{faktor}' in co:
                out += [f'### Per {faktor}', '', '| Nilai | n | matched | not_matched | fail |',
                        '| --- | ---: | ---: | ---: | ---: |']
                for k, v in co[f'per_{faktor}'].items():
                    out.append(f"| {k} | {v['n']} | {v['matched']} | {v['not_matched']} | {v['fail']} |")
                out.append('')
    return '\n'.join(out) + '\n'


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(encoding='utf-8')
    hasil = buat_ringkasan()
    print(f"Ringkasan ditulis: {RINGKASAN_MD}")
    print(f"Ringkasan JSON   : {RINGKASAN_JSON}")
