"""
E-BGR Laptop Backend Server (Distributed Architecture v2)

Menjalankan:
- Web Dashboard (port 5000)
- Database SQLite
- API untuk Browser (autentikasi, log, foto)
- API untuk Raspberry Pi Engine (receive-enrollment, receive-verification, embeddings)
- API untuk perintah ke RPi Engine
"""
from flask import Flask, jsonify, send_from_directory, request, session, redirect
import os
import base64
import json
import functools
import requests as http_client

import sys
sys.path.append(os.path.dirname(__file__))

from config import ENGINE_URL, SERVER_HOST, SERVER_PORT
from modules.database import get_connection, generate_auto_id_tamu, init_db

BASE_DIR      = os.path.dirname(os.path.abspath(__file__))
WEB_DIR       = os.path.join(BASE_DIR, 'web')
DATA_TAMU_DIR = os.path.join(BASE_DIR, 'data', 'tamu')

app = Flask(__name__, static_folder=WEB_DIR)
app.secret_key = 'ebgr_pln_updl_bogor_2025_xK9z'

# Akun: { username: (password, role) }
ACCOUNTS = {
    'admin':  ('ebgr2025', 'admin'),
    'denzel': ('ta2025',   'user'),
}


# ─── HELPERS ──────────────────────────────────────────────────────

def nocache(response):
    response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
    response.headers['Pragma']        = 'no-cache'
    response.headers['Expires']       = '0'
    return response


def login_required(f):
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('logged_in'):
            return jsonify({'status': 'unauthorized'}), 401
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @functools.wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('logged_in'):
            return jsonify({'status': 'unauthorized'}), 401
        if session.get('role') != 'admin':
            return jsonify({'status': 'forbidden', 'message': 'Akses ditolak. Hanya Admin.'}), 403
        return f(*args, **kwargs)
    return decorated


# ─── PAGE ROUTING ─────────────────────────────────────────────────

@app.route('/')
def root():
    if session.get('logged_in'):
        return nocache(send_from_directory(WEB_DIR, 'index.html'))
    return nocache(send_from_directory(WEB_DIR, 'login.html'))

@app.route('/login')
def login_page():
    if session.get('logged_in'):
        return redirect('/')
    return nocache(send_from_directory(WEB_DIR, 'login.html'))

@app.route('/<path:filename>')
def serve_static(filename):
    if filename == 'index.html' and not session.get('logged_in'):
        return redirect('/')
    return send_from_directory(WEB_DIR, filename)


# ─── AUTH API ─────────────────────────────────────────────────────

@app.route('/api/login', methods=['POST'])
def api_login():
    body     = request.get_json() or {}
    username = body.get('username', '').strip().lower()
    password = body.get('password', '').strip()
    account  = ACCOUNTS.get(username)
    if account and account[0] == password:
        session.clear()
        session['logged_in'] = True
        session['username']  = username
        session['role']      = account[1]
        return jsonify({'status': 'success', 'role': account[1], 'username': username})
    return jsonify({'status': 'error', 'message': 'Username atau password salah.'}), 401

@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.clear()
    return nocache(jsonify({'status': 'success'}))

@app.route('/api/auth-check', methods=['GET'])
def api_auth_check():
    if not session.get('logged_in'):
        return jsonify({'status': 'unauthorized'}), 401
    return jsonify({
        'status':   'ok',
        'username': session.get('username'),
        'role':     session.get('role'),
        'is_admin': (session.get('role') == 'admin'),
    })


# ─── PERINTAH KE RASPBERRY PI ENGINE (v2 Web Streaming) ──────────

@app.route('/api/checkin/register', methods=['POST'])
@login_required
def checkin_register():
    """
    Dipanggil browser saat admin input nama tamu.
    1. Generate ID tamu, simpan ke DB
    2. Kirim perintah start-session ke RPi engine
    """
    body = request.get_json() or {}
    nama = body.get('nama', '').strip()
    if not nama:
        return jsonify({'status': 'error', 'message': 'Nama tamu tidak boleh kosong.'}), 400

    # Generate ID & simpan ke DB
    id_tamu = generate_auto_id_tamu()
    conn = get_connection()
    c    = conn.cursor()
    c.execute("INSERT INTO tamu (id_tamu, nama, status) VALUES (?, ?, 'registered')", (id_tamu, nama))
    conn.commit()
    conn.close()

    # Kirim perintah start-session ke RPi engine
    try:
        res = http_client.post(
            f"{ENGINE_URL}/engine/start-session",
            json={'mode': 'checkin', 'id_tamu': id_tamu, 'nama': nama},
            timeout=8
        )
        engine_resp = res.json()
    except http_client.exceptions.ConnectionError:
        # Hapus tamu dari DB jika RPi tidak bisa dihubungi
        conn = get_connection()
        conn.cursor().execute("DELETE FROM tamu WHERE id_tamu = ?", (id_tamu,))
        conn.commit()
        conn.close()
        return jsonify({'status': 'error',
                        'message': f'Tidak bisa terhubung ke Raspberry Pi Engine ({ENGINE_URL}). '
                                   f'Pastikan engine.py berjalan di RPi.'}), 503
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500

    return jsonify({
        'status':       'success',
        'id_tamu':      id_tamu,
        'nama':         nama,
        'engine_url':   ENGINE_URL,
        'engine_resp':  engine_resp,
        'message':      f'Kamera RPi dibuka untuk {nama} (ID: {id_tamu})',
    })


@app.route('/api/checkout/start', methods=['POST'])
@login_required
def checkout_start():
    """Kirim perintah start-session mode checkout ke RPi engine."""
    try:
        res = http_client.post(
            f"{ENGINE_URL}/engine/start-session",
            json={'mode': 'checkout'},
            timeout=8
        )
        resp = res.json()
        resp['engine_url'] = ENGINE_URL
        return jsonify(resp)
    except http_client.exceptions.ConnectionError:
        return jsonify({'status': 'error',
                        'message': f'Tidak bisa terhubung ke RPi Engine ({ENGINE_URL}).'}), 503
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/engine/capture', methods=['POST'])
@login_required
def engine_capture():
    """Proxy: kirim perintah capture ke RPi engine."""
    try:
        res = http_client.post(f"{ENGINE_URL}/engine/capture", timeout=30)
        return jsonify(res.json())
    except http_client.exceptions.ConnectionError:
        return jsonify({'status': 'error', 'message': 'RPi Engine tidak terhubung.'}), 503
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/engine/stop', methods=['POST'])
@login_required
def engine_stop():
    """Proxy: stop session di RPi engine."""
    try:
        res = http_client.post(f"{ENGINE_URL}/engine/stop-session", timeout=5)
        return jsonify(res.json())
    except Exception:
        return jsonify({'status': 'success', 'message': 'Session dihentikan.'})


@app.route('/api/engine/confirm-checkout', methods=['POST'])
@login_required
def engine_confirm_checkout():
    """Proxy: konfirmasi check-out di RPi engine."""
    try:
        body = request.get_json() or {}
        res = http_client.post(f"{ENGINE_URL}/engine/confirm-checkout", json=body, timeout=10)
        return jsonify(res.json())
    except http_client.exceptions.ConnectionError:
        return jsonify({'status': 'error', 'message': 'RPi Engine tidak terhubung.'}), 503
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/engine-status', methods=['GET'])
@login_required
def engine_status():
    """Cek status engine RPi dari browser."""
    try:
        res = http_client.get(f"{ENGINE_URL}/engine/status", timeout=4)
        data = res.json()
        data['engine_online'] = True
        data['engine_url'] = ENGINE_URL
        return jsonify(data)
    except Exception:
        return jsonify({'engine_online': False, 'status': 'offline'})


@app.route('/api/engine-url', methods=['GET'])
@login_required
def get_engine_url():
    """Browser perlu tahu IP RPi untuk koneksi langsung ke MJPEG stream."""
    return jsonify({'engine_url': ENGINE_URL})




# ─── CALLBACK DARI RASPBERRY PI ───────────────────────────────────

@app.route('/api/receive-enrollment', methods=['POST'])
def receive_enrollment():
    """
    Dipanggil RPi setelah check-in berhasil.
    Body: { id_tamu, photos: [base64,...], embeddings: [[...], ...] }
    """
    data       = request.get_json() or {}
    id_tamu    = data.get('id_tamu')
    photos_b64 = data.get('photos', [])
    embeddings = data.get('embeddings', [])

    if not id_tamu:
        return jsonify({'status': 'error', 'message': 'id_tamu tidak ada'}), 400

    # Simpan foto ke disk
    tamu_dir = os.path.join(DATA_TAMU_DIR, str(id_tamu))
    os.makedirs(tamu_dir, exist_ok=True)

    for i, b64 in enumerate(photos_b64):
        try:
            img_bytes = base64.b64decode(b64)
            with open(os.path.join(tamu_dir, f'foto_{i+1}.jpg'), 'wb') as f:
                f.write(img_bytes)
        except Exception as e:
            print(f"[ENROLLMENT] Gagal simpan foto {i+1}: {e}")

    # Update database
    try:
        emb1 = json.dumps(embeddings[0]) if len(embeddings) > 0 else None
        emb2 = json.dumps(embeddings[1]) if len(embeddings) > 1 else None
        emb3 = json.dumps(embeddings[2]) if len(embeddings) > 2 else None

        conn = get_connection()
        c    = conn.cursor()
        c.execute('''
            UPDATE tamu SET
                status          = 'checked-in',
                foto_dir_path   = ?,
                embedding_1     = ?,
                embedding_2     = ?,
                embedding_3     = ?,
                checked_in_at   = CURRENT_TIMESTAMP
            WHERE id_tamu = ?
        ''', (tamu_dir, emb1, emb2, emb3, id_tamu))

        c.execute('''
            INSERT INTO log_verifikasi (id_tamu, tipe_event, status_verifikasi)
            VALUES (?, 'check-in', 'success')
        ''', (id_tamu,))
        conn.commit()
        conn.close()

        # Ambil nama tamu untuk MQTT
        conn = get_connection()
        row  = conn.cursor().execute("SELECT nama FROM tamu WHERE id_tamu = ?", (id_tamu,)).fetchone()
        conn.close()
        nama = row['nama'] if row else id_tamu

        # Publish MQTT notification (async)
        _publish_mqtt_async(id_tamu, nama, 'check-in')

        print(f"[ENROLLMENT] ✅ {nama} ({id_tamu}) check-in berhasil, {len(photos_b64)} foto disimpan.")
        return jsonify({'status': 'success', 'message': f'{nama} berhasil check-in', 'id_tamu': id_tamu})

    except Exception as e:
        print(f"[ENROLLMENT] ❌ Error: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/receive-verification', methods=['POST'])
def receive_verification():
    """
    Dipanggil RPi setelah konfirmasi check-out.
    Body: { id_tamu, status: 'success'|'failed', distance: float }
    """
    data     = request.get_json() or {}
    id_tamu  = data.get('id_tamu')
    status   = data.get('status', 'failed')
    distance = data.get('distance')

    if status != 'success' or not id_tamu:
        return jsonify({'status': 'success', 'message': 'Verifikasi gagal dicatat.'})

    try:
        conn = get_connection()
        c    = conn.cursor()
        c.execute('''
            UPDATE tamu SET status = 'checked-out', checked_out_at = CURRENT_TIMESTAMP
            WHERE id_tamu = ?
        ''', (id_tamu,))
        c.execute('''
            INSERT INTO log_verifikasi (id_tamu, tipe_event, distance_score, status_verifikasi)
            VALUES (?, 'check-out', ?, 'success')
        ''', (id_tamu, distance))
        conn.commit()

        row  = conn.cursor().execute("SELECT nama FROM tamu WHERE id_tamu = ?", (id_tamu,)).fetchone()
        conn.close()
        nama = row['nama'] if row else id_tamu

        _publish_mqtt_async(id_tamu, nama, 'check-out')
        print(f"[VERIFICATION] ✅ {nama} ({id_tamu}) check-out berhasil.")
        return jsonify({'status': 'success', 'message': f'{nama} berhasil check-out'})

    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


# ─── DATA API (untuk RPi & Browser) ───────────────────────────────

@app.route('/api/embeddings', methods=['GET'])
def get_embeddings():
    """
    Dipanggil RPi saat check-out untuk mendapatkan semua embedding tamu checked-in.
    Tidak memerlukan login session karena dipanggil antar-server (RPi → Laptop).
    """
    try:
        conn   = get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id_tamu, nama, status, embedding_1, embedding_2, embedding_3
            FROM tamu
            WHERE status = 'checked-in'
              AND embedding_1 IS NOT NULL
        """)
        rows = cursor.fetchall()
        conn.close()

        records = []
        for r in rows:
            embs = []
            for col in (r['embedding_1'], r['embedding_2'], r['embedding_3']):
                if col:
                    embs.append(json.loads(col))
            records.append({
                'id_tamu':    r['id_tamu'],
                'nama':       r['nama'],
                'status':     r['status'],
                'embeddings': embs,
            })

        return jsonify({'status': 'success', 'records': records, 'count': len(records)})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/logs', methods=['GET'])
@admin_required
def get_logs():
    """Ambil semua log kehadiran untuk ditampilkan di dashboard."""
    try:
        conn   = get_connection()
        cursor = conn.cursor()
        cursor.execute('''
            SELECT l.id_log, l.id_tamu, t.nama, l.tipe_event,
                   l.status_verifikasi, l.timestamp, t.status as status_tamu
            FROM log_verifikasi l
            LEFT JOIN tamu t ON l.id_tamu = t.id_tamu
            ORDER BY l.id_log DESC
        ''')
        rows = cursor.fetchall()
        cursor.execute("SELECT status, COUNT(*) as total FROM tamu GROUP BY status")
        stats = {r['status']: r['total'] for r in cursor.fetchall()}
        conn.close()

        logs = []
        for r in rows:
            id_t     = r['id_tamu']
            foto_dir = os.path.join(DATA_TAMU_DIR, str(id_t))
            logs.append({
                'id_log':            r['id_log'],
                'id_tamu':           id_t,
                'nama':              r['nama'] or 'Tamu Terdaftar',
                'event':             r['tipe_event'],
                'status_verifikasi': r['status_verifikasi'],
                'timestamp':         r['timestamp'],
                'status_tamu':       r['status_tamu'],
                'has_photos':        os.path.isdir(foto_dir) and bool(os.listdir(foto_dir)),
            })

        return jsonify({'status': 'success', 'logs': logs, 'stats': stats})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/tamu-photos/<id_tamu>', methods=['GET'])
@admin_required
def get_tamu_photos(id_tamu):
    """Preview foto wajah tamu (hanya Admin)."""
    try:
        foto_dir = os.path.join(DATA_TAMU_DIR, str(id_tamu))
        if not os.path.isdir(foto_dir):
            return jsonify({'status': 'error', 'message': 'Folder foto tidak ada.'}), 404
        photos = []
        for fn in sorted(os.listdir(foto_dir)):
            if fn.lower().endswith(('.jpg', '.jpeg', '.png')):
                with open(os.path.join(foto_dir, fn), 'rb') as f:
                    enc = base64.b64encode(f.read()).decode()
                    photos.append({'filename': fn, 'data': f'data:image/jpeg;base64,{enc}'})
        return jsonify({'status': 'success', 'photos': photos})
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


# ─── MQTT HELPER ──────────────────────────────────────────────────

def _publish_mqtt_async(id_tamu, nama, event_type):
    """Publish MQTT notification di background thread."""
    import threading
    import paho.mqtt.client as mqtt

    def _send():
        try:
            payload = json.dumps({
                'id_tamu': id_tamu, 'nama': nama,
                'event': event_type, 'status': 'success',
                'timestamp': 'CURRENT_TIMESTAMP'
            })
            topic  = f'ebgr/tamu/{event_type.replace("-", "")}'
            client = mqtt.Client()
            client.connect('broker.emqx.io', 1883, 10)
            client.publish(topic, payload)
            client.disconnect()
            print(f"[MQTT] Published: {topic} → {payload}")
        except Exception as e:
            print(f"[MQTT] Gagal publish: {e}")

    t = threading.Thread(target=_send, daemon=True)
    t.start()


# ─── MAIN ─────────────────────────────────────────────────────────

if __name__ == '__main__':
    os.makedirs(DATA_TAMU_DIR, exist_ok=True)
    print("=" * 60)
    print(f"  E-BGR LAPTOP BACKEND  |  http://localhost:{SERVER_PORT}")
    print(f"  Engine RPi URL        |  {ENGINE_URL}")
    print(f"  Admin: admin / ebgr2025")
    print(f"  User:  denzel / ta2025")
    print("=" * 60)
    app.run(host=SERVER_HOST, port=SERVER_PORT, debug=False)
