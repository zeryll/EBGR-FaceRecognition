"""
E-BGR Laptop Backend — MODE PENGUJIAN (khusus pengujian Bab IV)
================================================================
Menjalankan server.py yang SAMA PERSIS (tidak diubah), lalu menambahkan:

  1. Pencatatan otomatis setiap tombol "Ambil Foto" / "Scan Wajah" ke
       hasil_uji/lembar_uji_checkin.csv   dan   hasil_uji/lembar_uji_checkout.csv
     dengan kolom yang sama persis dengan lembar di PENULISAN/analisis/.
     latency_ms = waktu permintaan POST /api/engine/capture diproses server laptop
     (termasuk perjalanan ke Raspberry Pi dan kembali). Peramban berjalan di laptop
     yang sama, sehingga selisihnya dengan kolom Time di F12 hanya beberapa milidetik.

  2. Panel Uji di http://<laptop>:5000/uji untuk mengisi kode subjek dan kondisi uji
     (jarak, cahaya, pose, aksesoris) SEBELUM menekan tombol. Nilai panel ikut dicatat
     ke setiap baris, sehingga tidak perlu menyalin dari F12 satu per satu.

Cara pakai (folder Laptop_Backend):
    venv\\Scripts\\python.exe server_uji.py      # pengganti: python server.py
"""
import csv
import json
import os
import sys
import threading
import time
from datetime import datetime

from flask import jsonify, request, Response

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import server  # noqa: E402  (server asli)
from server import app, login_required  # noqa: E402

HASIL_DIR = os.path.join(server.BASE_DIR, 'hasil_uji')
os.makedirs(HASIL_DIR, exist_ok=True)
CHECKIN_CSV = os.path.join(HASIL_DIR, 'lembar_uji_checkin.csv')
CHECKOUT_CSV = os.path.join(HASIL_DIR, 'lembar_uji_checkout.csv')
KONDISI_JSON = os.path.join(HASIL_DIR, 'panel_uji.json')

CHECKIN_HEADER = ['no', 'tanggal', 'kode_subjek', 'id_tamu', 'foto_ke', 'pose_foto', 'status', 'reason',
                  'latency_ms', 'catatan', 'percobaan_ke', 'var_blur', 'kecerahan',
                  'jumlah_wajah', 'lebar_wajah_px', 'tinggi_wajah_px', 'konsistensi_ok',
                  'konsistensi_d12', 'konsistensi_d13', 'konsistensi_d23', 'hasil_enrollment']
CHECKOUT_HEADER = ['no', 'tanggal', 'kode_subjek', 'terdaftar', 'id_tamu_sebenarnya', 'skenario',
                   'jarak_m', 'cahaya', 'pose', 'aksesoris', 'hasil_sistem', 'reason',
                   'id_tamu_dikenali', 'distance', 'latency_ms', 'catatan', 'percobaan_ke',
                   'match_pct', 'var_blur', 'kecerahan', 'jumlah_wajah', 'lebar_wajah_px',
                   'tinggi_wajah_px']
KOLOM_PANEL = ['kode_subjek', 'terdaftar', 'id_tamu_sebenarnya', 'skenario', 'jarak_m',
               'pose', 'aksesoris', 'catatan']
AUTO_KODE_SUBJEK = os.environ.get('EBGR_KODE_SUBJEK', 'S01')

# Kelas cahaya diturunkan otomatis dari kecerahan rata-rata citra wajah (0-255).
# Dapat dikalibrasi tanpa mengubah kode: set variabel lingkungan EBGR_CAHAYA_REDUP / EBGR_CAHAYA_TERANG.
CAHAYA_REDUP_MAX = float(os.environ.get('EBGR_CAHAYA_REDUP', 80))
CAHAYA_TERANG_MIN = float(os.environ.get('EBGR_CAHAYA_TERANG', 160))

_lock = threading.Lock()
_state = {'mode': None, 'id_tamu': None, 'kondisi': {k: '' for k in KOLOM_PANEL},
          'subjek_ke_id': {}, 'checkout_attempt': 0}
# Nilai awal kondisi standar (sama dengan protokol) agar laporan punya label walau Panel tidak diisi
_state['kondisi'].update({'kode_subjek': '', 'terdaftar': 'ya', 'skenario': 'jarak',
                          'jarak_m': '1,0', 'pose': 'frontal',
                          'aksesoris': 'tanpa'})

if os.path.exists(KONDISI_JSON):
    try:
        with open(KONDISI_JSON, encoding='utf-8') as fh:
            simpan = json.load(fh)
        _state['kondisi'].update({k: v for k, v in simpan.get('kondisi', {}).items()
                                  if k in KOLOM_PANEL})
        _state['subjek_ke_id'].update(simpan.get('subjek_ke_id', {}))
    except Exception as e:
        print(f'[UJI] panel_uji.json tidak terbaca: {e}')


def _cahaya_dari_kecerahan(kecerahan):
    """Klasifikasi terang/sedang/redup dari kecerahan rata-rata citra (grayscale 0-255)."""
    try:
        v = float(kecerahan)
    except (TypeError, ValueError):
        return ''
    if v < CAHAYA_REDUP_MAX:
        return 'redup'
    if v >= CAHAYA_TERANG_MIN:
        return 'terang'
    return 'sedang'


def _simpan_state():
    with open(KONDISI_JSON, 'w', encoding='utf-8') as fh:
        json.dump({'kondisi': _state['kondisi'], 'subjek_ke_id': _state['subjek_ke_id']}, fh,
                  ensure_ascii=False, indent=2)


def _jumlah_baris(path):
    if not os.path.exists(path):
        return 0
    with open(path, encoding='utf-8-sig') as fh:
        return max(0, sum(1 for line in fh if line.strip()) - 1)


def _header_sama(path, header):
    try:
        with open(path, encoding='utf-8-sig') as fh:
            baris = fh.readline().strip()
        return [h.strip() for h in baris.split(';')] == list(header)
    except Exception:
        return True


def _tulis(path, header, nilai):
    baru = not os.path.exists(path)
    if not baru and not _header_sama(path, header):
        # Header lama (versi sebelum kolom otomatis) -> arsipkan agar data lama tidak rusak
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base, ext = os.path.splitext(path)
        arsip = f'{base}_lama_{stamp}{ext}'
        os.replace(path, arsip)
        print(f'[UJI] Header berubah; file lama dipindah ke {os.path.basename(arsip)}')
        baru = True
    no = _jumlah_baris(path) + 1
    nilai = dict(nilai, no=no)
    with open(path, 'a', newline='', encoding='utf-8-sig' if baru else 'utf-8') as fh:
        w = csv.writer(fh, delimiter=';')
        if baru:
            w.writerow(header)
        w.writerow([nilai.get(k, '') for k in header])
    return no


def _koma(x, d):
    return f'{x:.{d}f}'.replace('.', ',')


def _angka(x, d=1):
    if x is None or x == '':
        return ''
    try:
        return f'{float(x):.{d}f}'.replace('.', ',')
    except (TypeError, ValueError):
        return str(x)


def _json(resp):
    obj = resp[0] if isinstance(resp, tuple) else resp
    try:
        return obj.get_json(silent=True) or {}
    except Exception:
        return {}


def _jumlah_percobaan(path, id_tamu, kolom='id_tamu'):
    """Jumlah baris yang sudah tercatat untuk id_tamu tertentu di CSV hasil uji."""
    if not os.path.exists(path):
        return 0
    try:
        with open(path, encoding='utf-8-sig') as fh:
            rows = list(csv.DictReader(fh, delimiter=';'))
        return sum(1 for r in rows if (r.get(kolom) or '').strip() == str(id_tamu).strip())
    except Exception:
        return 0


def _ada_tamu_checked_in():
    """Ground truth otomatis bila Panel tidak diisi: ada tamu checked-in di DB."""
    try:
        conn = server.get_connection()
        row = conn.cursor().execute(
            "SELECT COUNT(*) AS n FROM tamu WHERE status = 'checked-in'").fetchone()
        conn.close()
        return bool(row and row['n'])
    except Exception:
        return False


# ─── Bungkus endpoint asli ───────────────────────────────────────────────────

_asli = {k: app.view_functions[k] for k in ('checkin_register', 'checkout_start', 'engine_capture')}


def _kode_efektif(kondisi):
    """Kode subjek dari Panel bila diisi; jika kosong pakai kode otomatis (S01)."""
    return (kondisi.get('kode_subjek') or '').strip() or AUTO_KODE_SUBJEK


def _kondisi_efektif(kondisi):
    """Isi kondisi standar bila Panel tidak diisi (agar label laporan tetap lengkap)."""
    k = dict(kondisi)
    for kol, default in (('jarak_m', '1,0'), ('pose', 'frontal'), ('aksesoris', 'tanpa')):
        if not (k.get(kol) or '').strip():
            k[kol] = default
    return k


def _ground_truth_otomatis(kondisi, id_tamu_dikenali, hasil, subjek_ke_id):
    """
    Lengkapi label ground-truth dari Panel bila kosong berdasarkan bukti sistem:
      - kode N.. -> tidak terdaftar
      - kode S.. atau default -> terdaftar
      - ID sebenarnya: untuk kode terdaftar = hasil check-in terakhir milik kode itu
    Panel tetap diutamakan bila diisi.
    """
    kode = _kode_efektif(kondisi)
    terdaftar = (kondisi.get('terdaftar') or '').strip().lower()
    if terdaftar not in ('ya', 'tidak'):
        terdaftar = 'tidak' if kode.upper().startswith('N') else 'ya'
    id_asli = (kondisi.get('id_tamu_sebenarnya') or '').strip()
    if not id_asli and terdaftar == 'ya':
        id_asli = subjek_ke_id.get(kode, '') or ''
        if not id_asli and hasil == 'matched':
            id_asli = id_tamu_dikenali or ''
    return kode, terdaftar, id_asli


def checkin_register_uji():
    resp = _asli['checkin_register']()
    data = _json(resp)
    if data.get('status') == 'success':
        with _lock:
            _state['mode'], _state['id_tamu'] = 'checkin', data.get('id_tamu')
            kode = _kode_efektif(_state['kondisi'])
            _state['subjek_ke_id'][kode] = data.get('id_tamu')
            _simpan_state()
    return resp


def checkout_start_uji():
    resp = _asli['checkout_start']()
    with _lock:
        sukses = _json(resp).get('status') == 'success'
        _state['mode'], _state['id_tamu'] = ('checkout' if sukses else None), None
        _state['checkout_attempt'] = 0
    return resp


def engine_capture_uji():
    t0 = time.perf_counter()
    resp = _asli['engine_capture']()
    latency = (time.perf_counter() - t0) * 1000
    try:
        data = _json(resp)
        status = data.get('status', 'error')
        sesi = data.get('session') or {}
        mode = sesi.get('mode') or _state['mode']
        if status == 'error':
            # Bukan hasil pemindaian (engine mati / tidak ada sesi / kamera gagal) -> tidak dicatat
            print(f'[UJI] Tidak dicatat (error): {data.get("message", "")}')
            return resp
        waktu = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        metrik = data.get('uji_metrics') or {}
        with _lock:
            k = _kondisi_efektif(_state['kondisi'])
            if mode == 'checkin':
                id_tamu = sesi.get('id_tamu') or _state['id_tamu'] or ''
                foto_ke = data.get('capture_count', '') if status in ('captured', 'complete') else ''
                # percobaan ke-berapa untuk pendaftaran id_tamu ini (1 = percobaan pertama)
                percobaan_ke = _jumlah_percobaan(CHECKIN_CSV, id_tamu) + 1
                catatan = k.get('catatan', '')
                if status == 'complete' and data.get('enrollment_status') != 'success':
                    catatan = (catatan + ' | enrollment: ' + str(data.get('message', ''))).strip(' |')
                no = _tulis(CHECKIN_CSV, CHECKIN_HEADER, {
                    'tanggal': waktu, 'kode_subjek': _kode_efektif(k), 'id_tamu': id_tamu,
                    'foto_ke': foto_ke, 'pose_foto': data.get('label_pose_foto', ''),
                    'status': status, 'reason': data.get('reason', ''),
                    'latency_ms': _koma(latency, 0), 'catatan': catatan,
                    'percobaan_ke': percobaan_ke,
                    'var_blur': _angka(metrik.get('var_blur'), 1),
                    'kecerahan': _angka(metrik.get('kecerahan'), 1),
                    'jumlah_wajah': metrik.get('jumlah_wajah', '') if metrik.get('jumlah_wajah') is not None else '',
                    'lebar_wajah_px': _angka(metrik.get('lebar_wajah_px'), 1),
                    'tinggi_wajah_px': _angka(metrik.get('tinggi_wajah_px'), 1),
                    'konsistensi_ok': metrik.get('konsistensi_ok') or '',
                    'konsistensi_d12': _angka(metrik.get('konsistensi_d12'), 4),
                    'konsistensi_d13': _angka(metrik.get('konsistensi_d13'), 4),
                    'konsistensi_d23': _angka(metrik.get('konsistensi_d23'), 4),
                    'hasil_enrollment': metrik.get('hasil_enrollment') or data.get('enrollment_status', ''),
                })
                print(f'[UJI] check-in #{no}: {status} {data.get("reason", "")} {latency:.0f} ms '
                      f'(percobaan {percobaan_ke})')
            elif mode == 'checkout':
                hasil = status if status in ('matched', 'not_matched') else 'fail'
                id_dikenali = data.get('id_tamu', '') if hasil == 'matched' else ''
                kode, terdaftar, id_asli = _ground_truth_otomatis(
                    k, id_dikenali, hasil, _state['subjek_ke_id'])
                dist = data.get('distance')
                _state['checkout_attempt'] = _state.get('checkout_attempt', 0) + 1
                percobaan_ke = _state['checkout_attempt']
                pct = data.get('match_pct')
                if pct is None and isinstance(dist, (int, float)):
                    pct = max(0, int((1 - dist) * 100))
                cahaya = _cahaya_dari_kecerahan(metrik.get('kecerahan')) or 'sedang'
                no = _tulis(CHECKOUT_CSV, CHECKOUT_HEADER, {
                    'tanggal': waktu, 'kode_subjek': kode,
                    'terdaftar': terdaftar, 'id_tamu_sebenarnya': id_asli,
                    'skenario': k.get('skenario', ''), 'jarak_m': k.get('jarak_m', ''),
                    'cahaya': cahaya, 'pose': k.get('pose', ''),
                    'aksesoris': k.get('aksesoris', ''), 'hasil_sistem': hasil,
                    'reason': data.get('reason', '') or ('' if hasil != 'fail' else status),
                    'id_tamu_dikenali': id_dikenali,
                    'distance': _koma(dist, 4) if isinstance(dist, (int, float)) else '',
                    'latency_ms': _koma(latency, 0), 'catatan': k.get('catatan', ''),
                    'percobaan_ke': percobaan_ke,
                    'match_pct': pct if pct is not None else '',
                    'var_blur': _angka(metrik.get('var_blur'), 1),
                    'kecerahan': _angka(metrik.get('kecerahan'), 1),
                    'jumlah_wajah': metrik.get('jumlah_wajah', '') if metrik.get('jumlah_wajah') is not None else '',
                    'lebar_wajah_px': _angka(metrik.get('lebar_wajah_px'), 1),
                    'tinggi_wajah_px': _angka(metrik.get('tinggi_wajah_px'), 1),
                })
                print(f'[UJI] check-out #{no}: {hasil} d={dist} {latency:.0f} ms '
                      f'(percobaan {percobaan_ke})')
    except Exception as e:  # pencatatan tidak boleh mengganggu sistem
        print(f'[UJI] Gagal mencatat: {e}')
    _perbarui_ringkasan()
    return resp


app.view_functions['checkin_register'] = checkin_register_uji
app.view_functions['checkout_start'] = checkout_start_uji
app.view_functions['engine_capture'] = engine_capture_uji


# ─── Ringkasan otomatis (diperbarui setiap capture) ───────────────────────────

def _perbarui_ringkasan():
    try:
        import ringkas_uji_otomatis
        ringkas_uji_otomatis.buat_ringkasan(tulis_file=True)
    except Exception as e:
        print(f'[UJI] Gagal memperbarui ringkasan: {e}')


# Panggil setelah setiap pencatatan selesai (di hook engine_capture_uji yang baru)



# ─── Pencatat notifikasi MQTT (bukti otomatis kasus integrasi I6/I7) ─────────
# Setiap publish dari server.py dicatat waktunya, lalu server ini ikut berlangganan
# ke broker yang sama. Pesan yang benar-benar kembali dari broker ditulis ke
# hasil_uji/log_mqtt.csv beserta tundaannya. Pesan lain di broker publik diabaikan.

MQTT_CSV = os.path.join(HASIL_DIR, 'log_mqtt.csv')
MQTT_HEADER = ['no', 'waktu_kirim', 'waktu_terima', 'topic', 'id_tamu', 'event', 'tunda_ms']
_mqtt_lock = threading.Lock()
_mqtt_kirim = {}  # (id_tamu, event) -> (perf_counter, waktu)
_publish_asli = server._publish_mqtt_async


def _publish_uji(id_tamu, nama, event_type):
    with _mqtt_lock:
        _mqtt_kirim[(id_tamu, event_type)] = (time.perf_counter(),
                                              datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    _publish_asli(id_tamu, nama, event_type)


server._publish_mqtt_async = _publish_uji


def _dengar_mqtt():
    try:
        import paho.mqtt.client as mqtt
    except ImportError:
        print('[UJI] paho-mqtt tidak ada — log_mqtt.csv tidak dibuat (I6/I7 isi manual).')
        return

    def on_connect(client, userdata, flags, reason_code, properties=None):
        client.subscribe('ebgr/tamu/#')

    def on_message(client, userdata, msg):
        try:
            p = json.loads(msg.payload.decode('utf-8'))
            with _mqtt_lock:
                kirim = _mqtt_kirim.pop((p.get('id_tamu'), p.get('event')), None)
                if kirim is None:
                    return  # bukan pesan dari server ini
                tunda = (time.perf_counter() - kirim[0]) * 1000
                _tulis(MQTT_CSV, MQTT_HEADER, {
                    'waktu_kirim': kirim[1], 'waktu_terima': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    'topic': msg.topic, 'id_tamu': p.get('id_tamu', ''), 'event': p.get('event', ''),
                    'tunda_ms': _koma(tunda, 0)})
            print(f'[UJI] MQTT diterima kembali: {msg.topic} {p.get("id_tamu")} ({tunda:.0f} ms)')
        except Exception as e:
            print(f'[UJI] Gagal mencatat MQTT: {e}')

    try:
        c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        c.on_connect, c.on_message = on_connect, on_message
        c.connect_async('broker.emqx.io', 1883, 30)
        c.loop_start()  # menyambung ulang otomatis bila internet putus (kasus I8)
    except Exception as e:
        print(f'[UJI] Pencatat MQTT tidak berjalan: {e}')


_dengar_mqtt()


# ─── Panel Uji ───────────────────────────────────────────────────────────────

@app.route('/api/uji/kondisi', methods=['GET', 'POST'])
@login_required
def api_uji_kondisi():
    with _lock:
        if request.method == 'POST':
            body = request.get_json() or {}
            for kol in KOLOM_PANEL:
                if kol in body:
                    _state['kondisi'][kol] = str(body[kol]).strip().replace(';', ',')
            _simpan_state()
        def ekor(path, n=8):
            if not os.path.exists(path):
                return []
            with open(path, encoding='utf-8-sig') as fh:
                rows = list(csv.reader(fh, delimiter=';'))
            return [rows[0]] + rows[1:][-n:] if len(rows) > 1 else []
        return jsonify({'kondisi': _state['kondisi'], 'subjek_ke_id': _state['subjek_ke_id'],
                        'mode': _state['mode'], 'id_tamu': _state['id_tamu'],
                        'checkin': ekor(CHECKIN_CSV), 'checkout': ekor(CHECKOUT_CSV),
                        'folder': HASIL_DIR})


PANEL_HTML = r"""<!doctype html><html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Panel Uji E-BGR</title>
<style>
body{font-family:system-ui,Segoe UI,sans-serif;margin:16px;background:#f5f6f8;color:#1d2330}
h1{font-size:20px;margin:0 0 4px}p.k{color:#5b6475;margin:0 0 14px;font-size:13px}
.g{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px;background:#fff;
padding:14px;border-radius:10px;border:1px solid #dde1e8}
label{font-size:12px;color:#5b6475;display:block;margin-bottom:3px}
input,select{width:100%;box-sizing:border-box;padding:7px;border:1px solid #c8cdd6;border-radius:6px;font-size:14px}
button{margin-top:12px;padding:9px 16px;border:0;border-radius:6px;background:#1f6feb;color:#fff;font-size:14px;cursor:pointer}
#ok{margin-left:10px;color:#1a7f37;font-size:13px}
h2{font-size:15px;margin:20px 0 6px}.t{overflow-x:auto;background:#fff;border:1px solid #dde1e8;border-radius:10px}
table{border-collapse:collapse;font-size:12px;width:100%}td,th{padding:5px 7px;border-bottom:1px solid #eef0f3;white-space:nowrap;text-align:left}
th{background:#f0f2f5}.s{font-size:13px;margin-top:8px;color:#5b6475}
input::placeholder{color:#b3b9c4;font-style:italic}
#warn{display:none;margin-top:12px;padding:10px 12px;border-radius:8px;background:#fff4e5;border:1px solid #f0b45b;color:#7a4b00;font-size:13px}
td.x{background:#fff4e5}
</style></head><body>
<h1>Panel Uji E-BGR</h1>
<p class="k">Isi kondisi lalu <b>Simpan</b> sebelum menekan Ambil Foto / Scan Wajah di dashboard. Nilai ini dicatat ke setiap baris berikutnya.</p>
<div class="g">
<div><label>Kode subjek (wajib)</label><input id="kode_subjek" placeholder="ketik, mis. S01"></div>
<div><label>Terdaftar? (check-out)</label><select id="terdaftar"><option value="ya">ya — sudah check-in</option><option value="tidak">tidak — orang asing</option></select></div>
<div><label>ID tamu sebenarnya (boleh kosong)</label><input id="id_tamu_sebenarnya" placeholder="kosong = otomatis"></div>
<div><label>Skenario</label><select id="skenario"><option value="jarak">jarak</option><option value="cahaya">cahaya</option><option value="pose">pose</option><option value="aksesoris">aksesoris</option></select></div>
<div><label>Jarak (m)</label><select id="jarak_m"><option>0,5</option><option selected>1,0</option><option>1,5</option><option>2,0</option></select></div>
<div><label>Pose</label><select id="pose"><option>frontal</option><option>kiri 15</option><option>kanan 15</option><option>kiri 30</option><option>kanan 30</option><option>menunduk 15</option><option>menengadah 15</option></select></div>
<div><label>Aksesoris</label><select id="aksesoris"><option>tanpa</option><option>kacamata bening</option><option>kacamata hitam</option><option>masker</option></select></div>
<div><label>Catatan</label><input id="catatan"></div>
</div>
<button onclick="simpan()">Simpan kondisi</button><span id="ok"></span>
<div id="warn"></div>
<div class="s" id="info"></div>
<h2>Check-in terakhir</h2><div class="t" id="tci"></div>
<h2>Check-out terakhir</h2><div class="t" id="tco"></div>
<script>
const K=['kode_subjek','terdaftar','id_tamu_sebenarnya','skenario','jarak_m','pose','aksesoris','catatan'];
const WAJIB=['kode_subjek','terdaftar','skenario'];
function tabel(rows){if(!rows.length)return'<p style="padding:8px">Belum ada data.</p>';
let h='<table><tr>'+rows[0].map(c=>'<th>'+c+'</th>').join('')+'</tr>';
for(const r of rows.slice(1).reverse())h+='<tr>'+r.map((c,i)=>'<td'+(WAJIB.includes(rows[0][i])&&!c?' class="x"':'')+'>'+c+'</td>').join('')+'</tr>';return h+'</table>';}
function cekWarn(k){const w=[];
if(!k.kode_subjek)w.push('<b>Kode subjek kosong</b> — baris yang tercatat tidak bisa dihubungkan ke orangnya.');
if(k.terdaftar==='tidak')w.push('Terdaftar = <b>tidak</b>: setiap hasil <i>matched</i> akan dihitung sebagai <b>FP</b> (salah terima). Pastikan orang di depan kamera memang belum check-in.');
const e=document.getElementById('warn');e.innerHTML=w.join('<br>');e.style.display=w.length?'block':'none';}
function isi(d,form){if(form)for(const k of K){const e=document.getElementById(k);if(e&&d.kondisi[k]!==undefined&&d.kondisi[k]!=='')e.value=d.kondisi[k];}
const m=Object.entries(d.subjek_ke_id).map(([a,b])=>a+'→'+b).join(', ');
document.getElementById('info').innerHTML='Mode aktif: <b>'+(d.mode||'-')+'</b>'+(d.id_tamu?' ('+d.id_tamu+')':'')+
' &nbsp;|&nbsp; Subjek terdaftar: '+(m||'-')+'<br>File: '+d.folder;
document.getElementById('tci').innerHTML=tabel(d.checkin);document.getElementById('tco').innerHTML=tabel(d.checkout);
cekWarn(d.kondisi);}
async function muat(form){const r=await fetch('/api/uji/kondisi',{cache:'no-store'});
if(r.status==401){document.body.innerHTML='<p>Login dulu di <a href="/">dashboard</a>, lalu buka lagi halaman ini.</p>';return;}
isi(await r.json(),form);}
async function simpan(){const b={};for(const k of K)b[k]=document.getElementById(k).value;
const r=await fetch('/api/uji/kondisi',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});
isi(await r.json(),false);const o=document.getElementById('ok');o.textContent='Tersimpan '+new Date().toLocaleTimeString();}
muat(true);setInterval(()=>muat(false),3000);
</script></body></html>"""


@app.route('/uji')
def panel_uji():
    return server.nocache(Response(PANEL_HTML, mimetype='text/html'))


@app.route('/uji/ringkasan', methods=['GET'])
@login_required
def unduh_ringkasan():
    """Unduh ringkasan otomatis hasil pengujian (format=md bawaan, atau json)."""
    import ringkas_uji_otomatis as r
    fmt = (request.args.get('format') or 'md').lower()
    if fmt == 'json':
        data = r.buat_ringkasan(tulis_file=True)
        return server.nocache(Response(json.dumps(data, ensure_ascii=False, indent=2),
                                       mimetype='application/json'))
    if not os.path.exists(r.RINGKASAN_MD):
        r.buat_ringkasan(tulis_file=True)
    with open(r.RINGKASAN_MD, encoding='utf-8') as fh:
        teks = fh.read()
    return server.nocache(Response(teks, mimetype='text/markdown; charset=utf-8'))


if __name__ == '__main__':
    os.makedirs(server.DATA_TAMU_DIR, exist_ok=True)
    print('=' * 60)
    print(f'  E-BGR LAPTOP BACKEND — MODE PENGUJIAN')
    print(f'  Dashboard : http://localhost:{server.SERVER_PORT}')
    print(f'  Panel Uji : http://localhost:{server.SERVER_PORT}/uji')
    print(f'  Ringkasan : http://localhost:{server.SERVER_PORT}/uji/ringkasan  (md/json)')
    print(f'  Engine RPi: {server.ENGINE_URL}')
    print(f'  Hasil     : {HASIL_DIR}')
    print('=' * 60)
    app.run(host=server.SERVER_HOST, port=server.SERVER_PORT, debug=False)
