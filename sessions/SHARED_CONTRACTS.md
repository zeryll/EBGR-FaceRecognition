# SHARED_CONTRACTS.md — Kontrak Bersama Antar-Sesi

Kontrak ini **mengikat** semua sesi. Perubahan apa pun pada bagian di bawah wajib dicatat di
`CHANGELOG.md` dengan tag `[KONTRAK]` (SESI-1/SESI-2) atau `[KONTRAK-NASKAH]` (SESI-3), dan
kode/naskah terkait harus disesuaikan pada hari yang sama.

## 1. Endpoint Laptop Backend (port 5000)

| Metode | Path | Auth | Body / respon | Dipakai oleh |
| --- | --- | --- | --- | --- |
| POST | `/api/login` | — | `{username,password}` → `{status,role,username}` | Browser |
| POST | `/api/logout` | session | — | Browser |
| GET | `/api/auth-check` | session | `{status,role,is_admin}` | Browser |
| POST | `/api/checkin/register` | login | `{nama}` → `{id_tamu,nama,engine_resp}` | Browser |
| POST | `/api/checkout/start` | login | — → `{status,message}` | Browser |
| POST | `/api/engine/capture` | login | proxy ke RPi → `{status,reason,distance,...}` | Browser |
| POST | `/api/engine/stop` | login | proxy ke RPi | Browser |
| POST | `/api/engine/confirm-checkout` | login | `{id_tamu,distance}` | Browser |
| GET | `/api/engine-status` | login | `{engine_online,engine_url,...}` | Browser |
| GET | `/api/engine-url` | login | `{engine_url}` | Browser |
| POST | `/api/receive-enrollment` | — (antar-node) | `{id_tamu,photos[],embeddings[][]}` | RPi → Laptop |
| POST | `/api/receive-verification` | — (antar-node) | `{id_tamu,status,distance}` | RPi → Laptop |
| GET | `/api/embeddings` | — (antar-node) | `{records:[{id_tamu,nama,status,embeddings}]}` | RPi → Laptop |
| GET | `/api/logs` | admin | `{logs,stats}` | Browser |
| GET | `/api/tamu-photos/<id_tamu>` | admin | `{photos:[{filename,data}]}` | Browser |

Endpoint khusus mode uji (hanya ada saat menjalankan `server_uji.py`):
- `GET/POST /api/uji/kondisi` (login)
- `GET /uji` (panel HTML, wajib login)
- `GET /uji/ringkasan?format=md|json` (login)
- `POST /api/checkin/register`, `/api/checkout/start`, `/api/engine/capture` dibungkus
  (`view_functions`) → mencatat CSV + menyisipkan `uji_metrics` pada respon.

## 2. Endpoint Raspberry Engine (port 5001)

| Metode | Path | Body / respon |
| --- | --- | --- |
| GET | `/engine/status` | `{status,camera_open,session}` |
| GET | `/engine/stream` | MJPEG stream |
| POST | `/engine/start-session` | `{mode:'checkin'\|'checkout',id_tamu?,nama?}` |
| POST | `/engine/stop-session` | — |
| POST | `/engine/capture` | frame terbaru → status capture |
| POST | `/engine/confirm-checkout` | `{id_tamu,distance}` → kirim ke laptop |

Nilai status `capture`: `captured` | `complete` | `matched` | `not_matched` | `fail` | `error`.
Nilai `reason` saat `fail`: `blur` | `no_face` | `multi_face` | `inconsistent` | `no_data`.

## 3. Konfigurasi jaringan

- Laptop `config.py`: `ENGINE_URL` (IP:5001 RPi), `SERVER_HOST`, `SERVER_PORT`.
- RPi `engine_config.py`: `LAPTOP_URL` (env `EBGR_LAPTOP_URL` → `laptop_ip.txt` → default),
  `ENGINE_HOST=0.0.0.0`, `ENGINE_PORT=5001`, `CAMERA_SOURCE=0`, `BLUR_THRESHOLD=100.0`.
- Simulasi: `EBGR_Simulasi_Laptop/*/config.py` & `engine_config.py` menunjuk `127.0.0.1`.

## 4. Skema basis data (SQLite `data/local_ebgr.db`)

Tabel `tamu`: `id_tamu` (PK, format `T###`), `nama`, `nik`, `periode_akses`, `status`
(`registered` | `checked-in` | `checked-out`), `foto_dir_path`, `embedding_1..3` (JSON 128-D),
`checked_in_at`, `checked_out_at`, `duration_visit`.

Tabel `log_verifikasi`: `id_log` (PK), `id_tamu`, `tipe_event` (`check-in` | `check-out`),
`distance_score`, `status_verifikasi`, `foto_verifikasi_path`, `timestamp`.

## 5. Kontrak data pengujian Bab IV (JANGAN ubah nama kolom tanpa catatan `[KONTRAK]`)

Header CSV ditulis oleh `server_uji.py`:

- **`hasil_uji/lembar_uji_checkin.csv`**:
  `no;tanggal;kode_subjek;id_tamu;foto_ke;pose_foto;status;reason;latency_ms;catatan;percobaan_ke;var_blur;`
  `kecerahan;jumlah_wajah;lebar_wajah_px;tinggi_wajah_px;konsistensi_ok;konsistensi_d12;`
  `konsistensi_d13;konsistensi_d23;hasil_enrollment`
  (`pose_foto` = Depan / Samping kiri / Samping kanan)
- **`hasil_uji/lembar_uji_checkout.csv`**:
  `no;tanggal;kode_subjek;terdaftar;id_tamu_sebenarnya;skenario;jarak_m;cahaya;pose;`
  `aksesoris;hasil_sistem;reason;id_tamu_dikenali;distance;latency_ms;catatan;percobaan_ke;`
  `match_pct;var_blur;kecerahan;jumlah_wajah;lebar_wajah_px;tinggi_wajah_px`
- **`hasil_uji/integrasi_manual.csv`**:
  `no;tanggal;kasus;ulangan;berhasil;latency_ms;catatan` — kasus I1,I2,I3,I8,I9 (berhasil: ya/tidak).
- **`Raspberry_Engine/hasil_uji/capture_<stamp>.csv`**: kolom `waktu`, `mode`, `status`, `reason`,
  `var_blur`, `distance`, `id_tamu_dikenali`, `total_rpi_ms`, `blur_ms`, `deteksi_ms`, `vektor_ms`,
  `ambil_data_ms`, `cocok_ms`, `konsistensi_ms`, `kirim_ms`, `suhu_c`, dst.
- **`Raspberry_Engine/hasil_uji/lembar_uji_sumberdaya_<stamp>.csv`**:
  `no;kondisi;cpu_persen;ram_terpakai_mb;ram_total_mb;suhu_c;catatan` (`kondisi`: idle/stream/capture).
- **`hasil_uji/log_mqtt.csv`**: `no;waktu_kirim;waktu_terima;topic;id_tamu;event;tunda_ms`.

## 6. Jalur & definisi angka Bab IV (sumber kebenaran)

1. Sumber mentah: `EBGR_Distributed/Laptop_Backend/hasil_uji/*.csv`,
   `EBGR_Distributed/Raspberry_Engine/hasil_uji/*.csv`.
2. Agregasi: `kumpulkan_hasil_uji.py --salin` → `Penulisan/analisis/hasil/analisis_pengujian.md`.
3. Generator tabel: `buat_tabel_bab4.py` → `hasil_uji/untuk_bab4/tabel_bab4.md`
   (atau klik dua kali `Ambil_Data_Skripsi.bat`). Menghasilkan Tabel 13-19 + lampiran tahap RPi.
4. Naskah Bab IV mengutip dari `analisis_pengujian.md` / `untuk_bab4/laporan_kumpul.md` /
   `tabel_bab4.md`.

Definisi baku (wajib sama dengan naskah):
- Ambang blur (Variance of Laplacian): **100.0**.
- Ambang konsistensi 3 foto (jarak Euclidean embedding): **0.4**.
- Ambang pencocokan wajah: **0.6**.
- `latency_ms` check-in/out: diukur di server laptop, dari `POST /api/engine/capture` masuk
  sampai respon dikirim (termasuk perjalanan ke RPi).
- Kondisi standar uji: jarak 1,0 m · cahaya sedang (kecerahan citra 80–160) · frontal · tanpa aksesoris.
- Kelas cahaya (`terang`/`sedang`/`redup`) diturunkan otomatis dari `kecerahan` (rata-rata
  grayscale citra, 0–255): `redup` < 80, `terang` ≥ 160, selain itu `sedang`; ambang dapat
  disetel lewat env `EBGR_CAHAYA_REDUP` / `EBGR_CAHAYA_TERANG`. Input/kolom `lux` DIHAPUS.
- Kode subjek: `S..` = terdaftar, `N..` = tidak terdaftar; default `S01` satu subjek.

## 7. Template naskah ↔ kode (jika salah satu berubah, cek yang lain)

| Bagian naskah | Kode/sumber terkait |
| --- | --- |
| Arsitektur terdistribusi | `engine.py`, `server.py`, `laptop_api.py` |
| Validasi blur (VoL) | `modules/vision.py`, `engine_config.BLUR_THRESHOLD` |
| Deteksi HOG & embedding ResNet | `modules/face_engine.py` |
| Konsistensi 3 foto (0.4) | `face_engine.is_consistent` |
| Matching (0.6) | `face_engine.find_match` |
| MQTT | `server._publish_mqtt_async` (topik `ebgr/tamu/checkin`, `ebgr/tamu/checkout`) |
| Metrik Bab IV | `ringkas_uji_otomatis.py`, `kumpulkan_hasil_uji.py`, `analisis_pengujian.py` |
| Waktu tiap tahap RPi | `engine_uji.py` (kolom `*_ms` di `capture_*.csv`) |
| Sumber daya RPi | `engine_uji.py` (`lembar_uji_sumberdaya_*.csv`) |
