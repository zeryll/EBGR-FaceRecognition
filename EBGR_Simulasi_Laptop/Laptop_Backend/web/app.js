/* ==========================================================================
   E-BGR MONITORING DASHBOARD v2 — Web Streaming Edition
   Kontrol kamera RPi langsung dari web browser laptop.
   ========================================================================== */

const MQTT_WS       = 'wss://broker.emqx.io:8084/mqtt';
const TOPIC_CHECKIN  = 'ebgr/tamu/checkin';
const TOPIC_CHECKOUT = 'ebgr/tamu/checkout';

let mqttClient  = null;
let currentRole = 'user';
let currentUser = '';
let allLogs     = [];
let engineUrl   = '';   // IP RPi — didapat dari /api/engine-url

// State popup streaming
let streamMode      = null;  // 'checkin' | 'checkout'
let streamIdTamu    = null;
let streamNama      = null;
let matchedCheckout = null;  // data tamu yang cocok saat checkout

// ==================== INIT ====================

async function init() {
    let authData;
    try {
        const res = await fetch('/api/auth-check', { cache: 'no-store' });
        if (!res.ok) { window.location.replace('/'); return; }
        authData = await res.json();
        if (authData.status !== 'ok') { window.location.replace('/'); return; }
    } catch (_) {
        authData = { username: 'offline', role: 'user', is_admin: false };
    }

    currentRole = authData.role || 'user';
    currentUser = authData.username || '';
    const isAdmin = (currentRole === 'admin');

    // Header user info
    const elName   = document.getElementById('user-name');
    const elBadge  = document.getElementById('user-badge');
    const elAvatar = document.getElementById('user-avatar');
    if (elName)   elName.textContent   = currentUser;
    if (elBadge)  { elBadge.textContent = isAdmin ? 'Admin' : 'User'; elBadge.className = 'role-badge ' + (isAdmin ? 'badge-admin' : 'badge-user'); }
    if (elAvatar) elAvatar.textContent = currentUser.charAt(0).toUpperCase();

    // RBAC
    document.querySelectorAll('[data-role="admin"]').forEach(el => { el.style.display = isAdmin ? '' : 'none'; });
    document.querySelectorAll('[data-role="user-only"]').forEach(el => { el.style.display = isAdmin ? 'none' : ''; });

    if (!isAdmin) {
        showPage('checkin-user');
    } else {
        showPage('dashboard');
        fetchDatabaseLogs();
        checkEngineStatus();
        setInterval(checkEngineStatus, 15000);
    }

    // Ambil engine URL (IP RPi)
    fetchEngineUrl();

    startClock();
    initMqtt();
}

async function fetchEngineUrl() {
    try {
        const res  = await fetch('/api/engine-url', { cache: 'no-store' });
        const data = await res.json();
        engineUrl  = data.engine_url || '';
    } catch (_) {}
}

// ==================== LOGOUT ====================

async function doLogout() {
    try { await fetch('/api/logout', { method: 'POST', cache: 'no-store' }); } catch (_) {}
    window.location.replace('/');
}

// ==================== NAVIGATION ====================

function showPage(name) {
    document.querySelectorAll('.page').forEach(p => { p.classList.remove('active'); p.classList.add('hidden'); });
    document.querySelectorAll('.nav-item').forEach(n => n.classList.remove('active'));
    const page = document.getElementById(`page-${name}`);
    const nav  = document.getElementById(`nav-${name}`);
    if (page) { page.classList.remove('hidden'); page.classList.add('active'); }
    if (nav)  nav.classList.add('active');

    const titles = { dashboard: 'Monitoring Kehadiran Tamu', logs: 'Log Kehadiran', status: 'Status IoT Node', 'checkin-user': 'Pendaftaran Tamu' };
    setText('page-title', titles[name] || 'E-BGR');
    if (name === 'logs') fetchDatabaseLogs();
}

// ==================== ENGINE STATUS ====================

async function checkEngineStatus() {
    try {
        const res  = await fetch('/api/engine-status', { cache: 'no-store' });
        const data = await res.json();
        const online = data.engine_online;
        if (data.engine_url) engineUrl = data.engine_url;

        setIndicator('engine-status-light', online);
        setText('engine-status-text', online ? 'Engine Online' : 'Engine Offline');
        setText('engine-stat-text',  online ? 'Online' : 'Offline');
        setIndicator('iot-status-light', online);
        setText('iot-status-label', online ? 'Raspberry Pi Engine — ONLINE' : 'Raspberry Pi Engine — OFFLINE');
    } catch (_) {
        setText('engine-status-text', 'Tidak bisa cek engine');
    }
}

function setIndicator(id, online) {
    const el = document.getElementById(id);
    if (!el) return;
    el.style.background = online ? '#10b981' : '#ef4444';
    el.style.boxShadow  = online ? '0 0 8px #10b981' : '0 0 8px #ef4444';
}

// ==================== MODAL CHECK-IN (INPUT NAMA) ====================

function openCheckinModal() {
    document.getElementById('checkin-modal').classList.remove('hidden');
    document.getElementById('input-nama-tamu').value = '';
    hideFeedback();
    setTimeout(() => document.getElementById('input-nama-tamu').focus(), 100);
}

function closeCheckinModal() {
    document.getElementById('checkin-modal').classList.add('hidden');
    hideFeedback();
}

function showFeedback(msg, isError = false) {
    const el = document.getElementById('checkin-feedback');
    el.style.display = 'block';
    el.style.background = isError ? 'rgba(239,68,68,.12)' : 'rgba(16,185,129,.12)';
    el.style.border = `1px solid ${isError ? 'rgba(239,68,68,.3)' : 'rgba(16,185,129,.3)'}`;
    el.style.color = isError ? '#ef4444' : '#10b981';
    el.textContent = msg;
}

function hideFeedback() {
    const el = document.getElementById('checkin-feedback');
    if (el) el.style.display = 'none';
}

async function submitCheckin() {
    const nama = document.getElementById('input-nama-tamu').value.trim();
    if (!nama) { showFeedback('Nama tamu tidak boleh kosong!', true); return; }

    const btn = document.getElementById('btn-submit-checkin');
    btn.disabled    = true;
    btn.textContent = 'Mengirim perintah ke RPi...';
    hideFeedback();

    try {
        const res  = await fetch('/api/checkin/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ nama }),
            cache: 'no-store',
        });
        const data = await res.json();

        if (data.status === 'success') {
            if (data.engine_url) engineUrl = data.engine_url;
            closeCheckinModal();
            openStreamPopup('checkin', data.id_tamu, nama);
            showToast('Kamera RPi dibuka untuk ' + nama, 'success');
        } else {
            showFeedback(data.message, true);
            showToast('Error: ' + data.message, 'error');
        }
    } catch (e) {
        showFeedback('Tidak bisa terhubung ke server!', true);
    } finally {
        btn.disabled    = false;
        btn.textContent = 'Mulai Check-In';
    }
}

// ==================== START CHECKOUT ====================

async function startCheckout(btn) {
    if (btn) { btn.disabled = true; btn.style.opacity = '.6'; }
    showToast('Mengirim perintah ke RPi...', 'info');

    try {
        const res  = await fetch('/api/checkout/start', { method: 'POST', cache: 'no-store' });
        const data = await res.json();

        if (data.status === 'success') {
            if (data.engine_url) engineUrl = data.engine_url;
            openStreamPopup('checkout');
            showToast('Kamera verifikasi dibuka!', 'success');
        } else {
            showToast('Error: ' + data.message, 'error');
        }
    } catch (e) {
        showToast('Tidak bisa terhubung ke server!', 'error');
    } finally {
        if (btn) { btn.disabled = false; btn.style.opacity = '1'; }
    }
}

// ==================== STREAMING POPUP ====================

function resetStreamControls() {
    const btnCap   = document.getElementById('btn-capture');
    const btnScan  = document.getElementById('btn-scan');
    const btnYes   = document.getElementById('btn-confirm-yes');
    const btnNo    = document.getElementById('btn-confirm-no');

    if (btnCap)  { btnCap.disabled = false; }
    if (btnScan) { btnScan.disabled = false; }
    if (btnYes)  { btnYes.disabled = false; btnYes.style.display = 'none'; }
    if (btnNo)   { btnNo.disabled = false; btnNo.style.display = 'none'; }

    const previews = document.getElementById('stream-previews');
    if (previews) { previews.innerHTML = ''; previews.style.display = 'none'; }

    setStreamStatusColor('#f1f5f9');
}

function openStreamPopup(mode, id_tamu = null, nama = null) {
    streamMode      = mode;
    streamIdTamu    = id_tamu;
    streamNama      = nama;
    matchedCheckout = null;

    const modal    = document.getElementById('stream-modal');
    const img      = document.getElementById('stream-img');
    const offline  = document.getElementById('stream-offline');
    const dots     = document.getElementById('stream-dots');
    const btnCap   = document.getElementById('btn-capture');
    const btnScan  = document.getElementById('btn-scan');

    // Reset UI dan aktifkan kembali tombol
    resetStreamControls();
    offline.style.display = 'flex';

    if (mode === 'checkin') {
        setText('stream-title', 'Pendaftaran: ' + nama + ' (' + id_tamu + ')');
        setText('stream-info', 'ID: ' + id_tamu + '  |  Nama: ' + nama);
        setText('stream-status', 'Pose 1/3: tampak DEPAN — hadap lurus ke kamera');
        setText('stream-sub', 'Foto 0/3 diambil');
        dots.style.display = 'block';
        resetDots();
        btnCap.style.display = '';
        btnCap.disabled = false;
        btnCap.textContent = '\ud83d\udcf8 Ambil Foto: Depan';
        btnScan.style.display = 'none';
    } else {
        setText('stream-title', 'Verifikasi / Check-Out');
        setText('stream-info', 'Mode: Verifikasi Wajah');
        setText('stream-status', 'Posisikan wajah di dalam kotak, lalu klik Scan Wajah');
        setText('stream-sub', '');
        dots.style.display = 'none';
        btnCap.style.display = 'none';
        btnScan.style.display = '';
        btnScan.disabled = false;
    }

    // Mulai stream
    if (engineUrl) {
        img.src = engineUrl + '/engine/stream?' + Date.now();
        img.onload = () => { offline.style.display = 'none'; };
        img.onerror = () => {
            offline.textContent = 'Tidak bisa terhubung ke kamera RPi. Pastikan engine.py berjalan.';
        };
    }

    modal.classList.remove('hidden');
}

async function closeStreamModal() {
    document.getElementById('stream-modal').classList.add('hidden');
    document.getElementById('stream-img').src = '';

    // Stop session di RPi
    try { await fetch('/api/engine/stop', { method: 'POST', cache: 'no-store' }); } catch (_) {}

    streamMode      = null;
    streamIdTamu    = null;
    streamNama      = null;
    matchedCheckout = null;

    resetStreamControls();

    fetchDatabaseLogs();
}

// ==================== CAPTURE ====================

async function doCapture() {
    const btnCap  = document.getElementById('btn-capture');
    const btnScan = document.getElementById('btn-scan');
    if (btnCap)  btnCap.disabled  = true;
    if (btnScan) btnScan.disabled = true;

    setText('stream-status', 'Mengambil gambar dan memproses...');
    setText('stream-sub', 'Mohon tetap diam.');

    try {
        const res  = await fetch('/api/engine/capture', { method: 'POST', cache: 'no-store' });
        const data = await res.json();

        switch (data.status) {
            case 'captured':
                // Check-in: foto diterima, belum 3 — lanjut ke pose berikutnya
                updateDots(data.capture_count);
                addPreview(data.preview, data.label_pose_foto || ('Foto ' + data.capture_count));
                setText('stream-status', 'Foto ' + data.capture_count + '/3' + (data.label_pose_foto ? ' (' + data.label_pose_foto + ')' : '') + ' diterima!');
                if (data.label_pose_berikutnya) {
                    setText('stream-sub', 'Pose ' + (data.capture_count + 1) + '/3: tampak ' + data.label_pose_berikutnya.toUpperCase() + ' — lalu klik Ambil Foto');
                    if (btnCap) btnCap.textContent = '\ud83d\udcf8 Ambil Foto: ' + data.label_pose_berikutnya;
                } else {
                    setText('stream-sub', 'Ubah sedikit sudut wajah, lalu klik Ambil Foto lagi.');
                }
                setStreamStatusColor('#10b981');
                if (btnCap) btnCap.disabled = false;
                break;

            case 'complete':
                // Check-in: 3 foto selesai
                updateDots(3);
                if (data.preview) addPreview(data.preview, data.label_pose_foto || 'Foto 3');
                if (data.enrollment_status === 'success') {
                    setText('stream-status', 'Check-In Berhasil!');
                    setText('stream-sub', data.message);
                    setStreamStatusColor('#10b981');
                    showToast('Check-In berhasil: ' + streamNama, 'success');
                } else {
                    setText('stream-status', 'Gagal menyimpan data!');
                    setText('stream-sub', data.message);
                    setStreamStatusColor('#ef4444');
                }
                if (btnCap) btnCap.style.display = 'none';
                setTimeout(() => closeStreamModal(), 3500);
                break;

            case 'matched':
                // Check-out: wajah cocok
                matchedCheckout = { id_tamu: data.id_tamu, nama: data.nama, distance: data.distance };
                setText('stream-status', 'Wajah Dikenali: ' + data.nama);
                setText('stream-sub', 'ID: ' + data.id_tamu + '  |  Kecocokan: ' + data.match_pct + '%  |  Konfirmasi identitas:');
                setStreamStatusColor('#10b981');
                if (data.preview) addPreview(data.preview);
                if (btnScan) btnScan.style.display = 'none';
                const btnYes = document.getElementById('btn-confirm-yes');
                const btnNo  = document.getElementById('btn-confirm-no');
                if (btnYes) { btnYes.style.display = ''; btnYes.disabled = false; }
                if (btnNo)  { btnNo.style.display  = ''; btnNo.disabled  = false; }
                break;

            case 'not_matched':
                setText('stream-status', 'Wajah Tidak Dikenali');
                setText('stream-sub', data.message);
                setStreamStatusColor('#ef4444');
                if (data.preview) addPreview(data.preview);
                if (btnScan) btnScan.disabled = false;
                break;

            case 'fail':
                // Validasi gagal (blur, no face, inconsistent, dll)
                setText('stream-status', data.message);
                if (data.reason === 'inconsistent') {
                    resetDots();
                    const previews = document.getElementById('stream-previews');
                    if (previews) { previews.innerHTML = ''; previews.style.display = 'none'; }
                    setText('stream-sub', 'Ulangi dari pose 1/3: tampak DEPAN — lalu klik Ambil Foto');
                    if (btnCap) btnCap.textContent = '\ud83d\udcf8 Ambil Foto: Depan';
                } else {
                    setText('stream-sub', 'Coba lagi.');
                }
                setStreamStatusColor('#ef4444');
                if (btnCap)  btnCap.disabled  = false;
                if (btnScan) btnScan.disabled = false;
                break;

            default:
                setText('stream-status', data.message || 'Error tidak dikenal');
                setStreamStatusColor('#ef4444');
                if (btnCap)  btnCap.disabled  = false;
                if (btnScan) btnScan.disabled = false;
        }
    } catch (e) {
        setText('stream-status', 'Gagal terhubung ke server!');
        setStreamStatusColor('#ef4444');
        if (btnCap)  btnCap.disabled  = false;
        if (btnScan) btnScan.disabled = false;
    }
}

// ==================== CONFIRM CHECKOUT ====================

async function confirmCheckout() {
    if (!matchedCheckout) return;

    const btnYes = document.getElementById('btn-confirm-yes');
    const btnNo  = document.getElementById('btn-confirm-no');
    if (btnYes) btnYes.disabled = true;
    if (btnNo)  btnNo.disabled  = true;
    setText('stream-status', 'Mengirim konfirmasi check-out...');

    try {
        const res  = await fetch('/api/engine/confirm-checkout', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ id_tamu: matchedCheckout.id_tamu, distance: matchedCheckout.distance }),
            cache: 'no-store',
        });
        const data = await res.json();

        if (data.status === 'success') {
            setText('stream-status', 'Check-Out Berhasil! Terima kasih, ' + matchedCheckout.nama);
            setStreamStatusColor('#10b981');
            showToast('Check-Out berhasil: ' + matchedCheckout.nama, 'success');
        } else {
            setText('stream-status', 'Gagal: ' + data.message);
            setStreamStatusColor('#ef4444');
        }
    } catch (_) {
        setText('stream-status', 'Gagal terhubung ke server!');
        setStreamStatusColor('#ef4444');
    }

    if (btnYes) btnYes.style.display = 'none';
    if (btnNo)  btnNo.style.display  = 'none';
    setTimeout(() => closeStreamModal(), 3000);
}

function rejectCheckout() {
    matchedCheckout = null;
    const btnYes  = document.getElementById('btn-confirm-yes');
    const btnNo   = document.getElementById('btn-confirm-no');
    const btnScan = document.getElementById('btn-scan');
    if (btnYes)  { btnYes.style.display = 'none'; btnYes.disabled = false; }
    if (btnNo)   { btnNo.style.display  = 'none'; btnNo.disabled  = false; }
    if (btnScan) { btnScan.style.display = ''; btnScan.disabled = false; }
    setText('stream-status', 'Check-Out dibatalkan. Coba scan ulang.');
    setStreamStatusColor('#f59e0b');
}

// ==================== STREAM UI HELPERS ====================

function resetDots() {
    document.querySelectorAll('.sdot').forEach(d => { d.textContent = '\u25cb'; d.style.color = '#334155'; });
}

function updateDots(count) {
    const dots = document.querySelectorAll('.sdot');
    dots.forEach((d, i) => {
        if (i < count) { d.textContent = '\u25cf'; d.style.color = '#10b981'; }
        else           { d.textContent = '\u25cb'; d.style.color = '#334155'; }
    });
}

function addPreview(src, label) {
    if (!src) return;
    const container = document.getElementById('stream-previews');
    container.style.display = 'flex';
    const wrap = document.createElement('div');
    wrap.style.cssText = 'text-align:center';
    const img = document.createElement('img');
    img.src = src;
    img.style.cssText = 'width:100px;height:100px;object-fit:cover;border-radius:10px;border:2px solid rgba(255,255,255,.15);display:block';
    wrap.appendChild(img);
    if (label) {
        const cap = document.createElement('div');
        cap.textContent = label;
        cap.style.cssText = 'font-size:11px;color:#94a3b8;margin-top:4px;max-width:100px';
        wrap.appendChild(cap);
    }
    container.appendChild(wrap);
}

function setStreamStatusColor(color) {
    const el = document.getElementById('stream-status');
    if (el) el.style.color = color;
}

// ==================== LOGS ====================

async function fetchDatabaseLogs() {
    try {
        const res  = await fetch('/api/logs', { cache: 'no-store' });
        if (!res.ok) return;
        const data = await res.json();

        allLogs = data.logs || [];
        const stats = data.stats || {};
        const totalIn  = allLogs.filter(l => l.event === 'check-in').length;
        const totalOut = allLogs.filter(l => l.event === 'check-out').length;

        setText('count-checkedin', stats['checked-in'] || 0);
        setText('count-total-in',  totalIn);
        setText('count-total-out', totalOut);
        setText('log-count-in',    totalIn);
        setText('log-count-out',   totalOut);
        setText('log-count-total', allLogs.length);
        renderTable(allLogs);
    } catch (_) {}
}

function renderTable(logs) {
    const tbody  = document.getElementById('table-body');
    if (!tbody) return;
    const search = (document.getElementById('input-search')?.value || '').toLowerCase();
    const filtered = search ? logs.filter(l =>
        l.nama?.toLowerCase().includes(search) || l.id_tamu?.toLowerCase().includes(search)) : logs;

    if (!filtered.length) {
        tbody.innerHTML = '<tr><td colspan="8" style="text-align:center;padding:40px;color:var(--text-dim)">Belum ada data log.</td></tr>';
        return;
    }

    tbody.innerHTML = filtered.map((l, i) => {
        const evBadge = l.event === 'check-in'
            ? '<span style="background:rgba(16,185,129,.15);color:#10b981;padding:3px 10px;border-radius:20px;font-size:11px;font-weight:600">CHECK-IN</span>'
            : '<span style="background:rgba(168,85,247,.15);color:#a855f7;padding:3px 10px;border-radius:20px;font-size:11px;font-weight:600">CHECK-OUT</span>';
        const stBadge = l.status_verifikasi === 'success'
            ? '<span style="color:#10b981;font-size:13px">Sukses</span>'
            : '<span style="color:#ef4444;font-size:13px">Gagal</span>';
        const ts = l.timestamp ? new Date(l.timestamp + 'Z').toLocaleString('id-ID') : '-';
        const photoBtn = l.has_photos
            ? `<button onclick="openFaceModal('${l.id_tamu}','${l.nama}')" style="background:rgba(59,130,246,.15);color:#60a5fa;border:1px solid rgba(59,130,246,.3);border-radius:8px;padding:4px 12px;font-size:12px;cursor:pointer">Lihat</button>`
            : '<span style="color:var(--text-dim);font-size:12px">Tidak ada</span>';
        return `<tr>
            <td>${i + 1}</td>
            <td><code style="font-size:11px">${l.id_tamu}</code></td>
            <td>${l.nama || '-'}</td>
            <td>${evBadge}</td>
            <td style="font-size:12px">${ts}</td>
            <td style="font-size:12px">Face Recognition</td>
            <td>${stBadge}</td>
            <td>${photoBtn}</td>
        </tr>`;
    }).join('');
}

// ==================== FACE PREVIEW MODAL ====================

async function openFaceModal(id_tamu, nama) {
    setText('modal-title', 'Preview: ' + nama + ' (' + id_tamu + ')');
    document.getElementById('modal-body').innerHTML = '<div class="modal-loading">Memuat foto...</div>';
    document.getElementById('face-modal').classList.remove('hidden');

    try {
        const res  = await fetch('/api/tamu-photos/' + id_tamu, { cache: 'no-store' });
        const data = await res.json();
        if (data.status === 'success' && data.photos.length) {
            document.getElementById('modal-body').innerHTML = `
                <div style="display:flex;gap:12px;flex-wrap:wrap;padding:8px 0">
                    ${data.photos.map(p => `<img src="${p.data}" style="width:180px;height:180px;object-fit:cover;border-radius:12px;border:2px solid rgba(255,255,255,.1)">`).join('')}
                </div>
                <p style="color:var(--text-muted);font-size:12px;margin-top:12px">Total: ${data.photos.length} foto biometrik</p>`;
        } else {
            document.getElementById('modal-body').innerHTML = '<p style="color:var(--text-dim);padding:20px">Foto tidak ditemukan.</p>';
        }
    } catch (_) {
        document.getElementById('modal-body').innerHTML = '<p style="color:#ef4444;padding:20px">Gagal memuat foto.</p>';
    }
}

function closeModal() { document.getElementById('face-modal').classList.add('hidden'); }

// Tutup modal dengan klik backdrop
document.addEventListener('click', e => {
    if (e.target.id === 'face-modal')    closeModal();
    if (e.target.id === 'checkin-modal') closeCheckinModal();
    if (e.target.id === 'stream-modal')  closeStreamModal();
});

// ==================== MQTT ====================

function initMqtt() {
    if (typeof mqtt === 'undefined') { setMqttStatus(false); return; }
    try {
        mqttClient = mqtt.connect(MQTT_WS);
        mqttClient.on('connect', () => {
            mqttClient.subscribe([TOPIC_CHECKIN, TOPIC_CHECKOUT]);
            setMqttStatus(true);
        });
        mqttClient.on('error',   () => setMqttStatus(false));
        mqttClient.on('offline', () => setMqttStatus(false));
        mqttClient.on('message', (topic, msg) => {
            try {
                const data = JSON.parse(msg.toString());
                addFeedItem(topic, data);
                fetchDatabaseLogs();
            } catch (_) {}
        });
    } catch (_) { setMqttStatus(false); }
}

function setMqttStatus(online) {
    setIndicator('mqtt-status-light', online);
    setText('mqtt-status-text', online ? 'MQTT Terhubung' : 'MQTT Offline');
}

function addFeedItem(topic, data) {
    const isIn  = topic.includes('checkin');
    const list  = document.getElementById('feed-list');
    const empty = document.getElementById('empty-feed-msg');
    if (empty) empty.style.display = 'none';

    const item = document.createElement('div');
    item.innerHTML = `
        <div style="display:flex;align-items:center;gap:12px;padding:14px 16px;
                    background:rgba(255,255,255,.04);border-radius:12px;margin-bottom:8px;
                    border-left:3px solid ${isIn ? '#10b981' : '#a855f7'}">
            <span style="font-size:28px">${isIn ? '✅' : '🚪'}</span>
            <div>
                <div style="font-weight:600;font-size:14px">${data.nama || 'Unknown'}</div>
                <div style="font-size:12px;color:var(--text-muted)">${isIn ? 'Check-In' : 'Check-Out'} | ID: ${data.id_tamu || '-'} | ${new Date().toLocaleTimeString('id-ID')}</div>
            </div>
        </div>`;
    list.prepend(item);
}

// ==================== SIMULASI ====================

const simBtn = document.getElementById('btn-simulasi');
if (simBtn) simBtn.addEventListener('click', () => {
    if (mqttClient?.connected) {
        const data = { id_tamu: 'SIM001', nama: 'Tamu Simulasi', event: 'check-in', status: 'success' };
        mqttClient.publish(TOPIC_CHECKIN, JSON.stringify(data));
        showToast('Simulasi MQTT dikirim!', 'info');
    } else {
        showToast('MQTT belum terhubung.', 'error');
    }
});

// ==================== SEARCH ====================

const searchInput = document.getElementById('input-search');
if (searchInput) searchInput.addEventListener('input', () => renderTable(allLogs));

// ==================== TOAST ====================

function showToast(msg, type = 'info') {
    const colors = { success: '#10b981', error: '#ef4444', info: '#3b82f6', warning: '#f59e0b' };
    const container = document.getElementById('toast-container');
    if (!container) return;
    const t = document.createElement('div');
    t.style.cssText = `background:rgba(15,23,42,.95);border:1px solid ${colors[type]};color:#f1f5f9;
                       padding:14px 18px;border-radius:12px;font-size:13px;font-family:Inter,sans-serif;
                       box-shadow:0 8px 32px rgba(0,0,0,.5);max-width:360px;backdrop-filter:blur(10px);
                       border-left:3px solid ${colors[type]};margin-top:8px;`;
    t.textContent = msg;
    container.appendChild(t);
    setTimeout(() => t.remove(), 4000);
}

// ==================== CLOCK ====================

function startClock() {
    const update = () => {
        const now = new Date().toLocaleTimeString('id-ID', { hour: '2-digit', minute: '2-digit', second: '2-digit' });
        document.querySelectorAll('.live-clock').forEach(el => el.textContent = now + ' WIB');
    };
    update();
    setInterval(update, 1000);
}

// ==================== UTILS ====================

function setText(id, val) {
    const el = document.getElementById(id);
    if (el) el.textContent = val;
}

// ==================== START ====================
document.addEventListener('DOMContentLoaded', init);
window.addEventListener('load', () => {
    if (!mqttClient && typeof mqtt !== 'undefined') initMqtt();
});
