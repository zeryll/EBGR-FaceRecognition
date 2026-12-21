# CHANGELOG.md — Catatan Perubahan Antar-Sesi

Setiap sesi **wajib** menambah baris di tabel paling atas setelah selesai mengubah sesuatu
(kode, data uji, atau naskah). Tulis singkat, jelas, dan sebutkan dampaknya ke sesi lain.

Format: `| YYYY-MM-DD HH:MM | SESI-x | path | perubahan | dampak naskah | uji ulang? |`

## Perubahan

| Waktu | Sesi | File/Area | Perubahan | Dampak ke naskah | Uji ulang? |
| --- | --- | --- | --- | --- | --- |
| 2026-12-21 16:00 | SESI-1 | `.gitignore`, `.gitattributes`, repo GitHub `zeryll/EBGR-FaceRecognition` | Integrasi GitHub: commit `6f2a98b` (`main`) berisi EBGR_Distributed, EBGR_Simulasi_Laptop, Penulisan draf, dokumen koordinasi. venv/data/foto/template/zip di-ignore; `.sh`/`.desktop` dipaksa LF. Tamu remote lama (FaceRecognition_EBGR dll) tetap dibiarkan. Login GitHub tersimpan via GCM. | Tidak mengubah naskah; kode kini bisa diunduh dari GitHub ke RPi (`git clone`). | Tidak |
| 2026-12-21 15:40 | SESI-1 | `Laptop_Backend/data/_hasil_uji_20261221_153453/`, `Raspberry_Engine/hasil_uji_lama_20261221_153453/`, `Laptop_Backend/buat_tabel_bab4.py`, `Laptop_Backend/Ambil_Data_Skripsi.bat`, `Laptop_Backend/server_uji.py` | `[DATA-UJI]` Backup semua data uji lama (DB+foto+CSV+untuk_bab4, 22 file) via `siapkan_db_uji.py --ulang` → `data/_hasil_uji_20261221_153453`; CSV RPi lama → `Raspberry_Engine/hasil_uji_lama_20261221_153453`. Data aktif dikosongkan (DB baru: tamu 0, log 0; `data/tamu/` kosong; `hasil_uji/` belum ada). Baru: generator Tabel 13-19 `buat_tabel_bab4.py` + launcher `Ambil_Data_Skripsi.bat`; kolom `pose_foto` ditambah ke `CHECKIN_HEADER`. | Naskah masih memakai snapshot lama (73 scan/26 matched, sekarang di arsip); data baru nanti dipakai untuk Bab IV. `pose_foto` urutan Depan-Samping kiri-Samping kanan. | Ya — pengujian baru dimulai dari nol |
| 2026-12-21 15:36 | SESI-1 | `EBGR_Distributed/Laptop_Backend/buat_tabel_bab4.py` | Generator Tabel 13-19 Bab IV dari `hasil_uji/untuk_bab4/*.csv`; auto jalankan `kumpulkan_hasil_uji.py` dulu; keluaran `tabel_bab4.md` | Tabel Bab IV kini otomatis (tidak input manual) | Tidak |
| 2026-12-21 16:05 | SESI-2 | `EBGR_Distributed/Raspberry_Engine/engine.py`, `EBGR_Simulasi_Laptop/Raspberry_Engine/engine.py`, `EBGR_Distributed/Laptop_Backend/web/app.js`, `index.html` (+ mirror) | Check-in 3 foto diberi urutan panduan pose `depan -> samping kiri -> samping kanan`: `CHECKIN_POSES` + `_pose_ke()`, field `pose_foto`/`label_pose_foto`/`pose_berikutnya`/`label_pose_berikutnya` di respons, overlay stream `Foto: n/3 - <pose>`, UI Panduan Urutan di dashboard (label preview + tombol + reset saat inconsistent). Konsistensi 0,4 tidak diubah; pose hanya panduan UI (tidak menolak otomatis). | Bab III/IV: sebutkan urutan 3 foto check-in = depan, samping kiri, samping kanan (panduan UI/overlay). Angka Bab IV belum berubah (perlu uji ulang untuk data baru). | Ya — ulangi check-in agar 3 foto berpose sesuai urutan |
| 2026-12-21 15:22 | SESI-1 | `EBGR_Distributed/Laptop_Backend/Jalankan_Backend.bat`, `Laptop_Backend/web/index.html`, `Laptop_Backend/web/app.js` | Launcher membuka `http://127.0.0.1:5000` otomatis setelah 4 dtk; script MQTT CDN dibuat `async` + guard `typeof mqtt` dan retry saat `window.load` agar halaman tidak blank saat CDN lambat/offline | Tidak mengubah naskah | Tidak |
| 2026-12-21 15:15 | SESI-1 | `EBGR_Distributed/Laptop_Backend/config.py` | `SERVER_HOST` jadi `0.0.0.0` (env `EBGR_SERVER_HOST`); `ENGINE_URL` bisa lewat env `EBGR_ENGINE_URL`. Fix bind error `The requested address is not valid in its context` saat IP hotspot 192.168.137.1 tidak aktif. | Tidak mengubah naskah. Catatan Bab III/3.5.1 jika menyebut IP host server: kini server listen semua interface. | Tidak |
| 2026-12-21 15:10 | SESI-1 | `EBGR_Distributed/Laptop_Backend/Jalankan_Backend.bat`, `Laptop_Backend/venv/pyvenv.cfg` | Launcher klik-dua-kali untuk `server.py` (argumen `uji` → `server_uji.py`); perbaikan `pyvenv.cfg` venv lama yang menunjuk user `denze` → Python 3.14 di mesin ini | Tidak mengubah naskah; memudahkan menjalankan backend | Tidak |
| 2026-12-17 | SESI-1 | `Laptop_Backend/server_uji.py`, `kumpulkan_hasil_uji.py`, `PANDUAN_PENGUJIAN.md`, `sessions/SHARED_CONTRACTS.md` | `[KONTRAK]` Hapus input & kolom `lux`; kelas `cahaya` (terang/sedang/redup) kini otomatis dari `kecerahan` citra (redup <80, terang ≥160, else sedang; env `EBGR_CAHAYA_REDUP`/`EBGR_CAHAYA_TERANG`). Panel tidak lagi punya field Cahaya/Lux. | Bab III/Bab IV: definisi cahaya berbasis kecerahan citra, bukan lux; tidak ada lagi angka lux (88–110 lux) | Ya, ulangi pengujian bila ingin kolom `cahaya` terisi otomatis |
| 2026-12-17 | SESI-1 | `GEMINI.md`, `SESSION_TRACKER.md`, `sessions/SHARED_CONTRACTS.md`, `sessions/CHANGELOG.md` | Membuat sistem koordinasi multi-sesi (aturan wilayah, papan status, kontrak API/data, changelog) | Tidak mengubah naskah; jadi acuan sinkronisasi | Tidak |
| 2026-12-17 | SESI-1 | — (audit, belum ada perubahan kode) | Audit kode membuat daftar temuan: timestamp MQTT literal di `server.py`, sisa file Tkinter `app_checkin.py`/`app_checkout.py`, casing `Penulisan` vs `PENULISAN` | Belum berdampak; menunggu keputusan | Tidak |
| 2026-12-17 12:10 | SESI-3 | `sessions/cek_perubahan.ps1`, `sessions/baseline_sesi3.json`, `sessions/PETA_SESI3_PENULISAN.md`, `SESSION_TRACKER.md` | Menghubungkan SESI-3 ke sesi koding: fingerprint 45 file sumber (kode + data uji + naskah), skrip pendeteksi perubahan + dampak naskah, peta kerja SESI-3 (angka Bab IV terkunci, 28 komentar Word) | Tidak mengubah naskah; alat sinkronisasi | Tidak |

## Penanda tag

- `[KONTRAK]` — mengubah kontrak API/kolom CSV/definisi angka; sesi lain wajib menyesuaikan.
- `[KONTRAK-NASKAH]` — naskah menyesuaikan definisi/kontrak.
- `[DATA-UJI]` — perubahan pada data/hasil uji (DB uji, CSV, arsip).
- `[TEMUAN]` — temuan/ketidaksesuaian yang belum diperbaiki.

## Temuan penulisan (diisi SESI-3)

- **2026-12-17** · `hasil_uji/lembar_uji_checkout.csv` (bukan snapshot `untuk_bab4/`) kini
  74 baris / 27 matched; ada baris **no 74, 2026-12-01 12:45:58, S04, distance 0,5836,
  latency 1862 ms** yang belum ada di naskah (naskah: 73 scan, 26 matched). Naskah memakai
  snapshot `hasil_uji/untuk_bab4/` (26 Nov). Perlu keputusan: pakai snapshot atau regenerasi.
  `[TEMUAN]` `[DATA-UJI]`
- **2026-12-17** · Komentar Word (28, Farchan, 28 Nov 2026) diringkas per tema di
  `sessions/PETA_SESI3_PENULISAN.md` §4; belum ada yang diterapkan ke naskah. `[TEMUAN]`
- **2026-12-17** · 13 dari 30 referensi lebih tua dari 2021 (sebagian klasik seperti
  Dalal & Triggs 2005, Fielding 2000). Komentar 21/25/27/30 meminta referensi ≥5 tahun
  untuk ResNet/Dlib, Sistem Terdistribusi, RESTful API, MQTT. `[TEMUAN]`
- **2026-12-17** · Komentar 56 ("Euclidean belum didefinisi") tampak bertentangan dengan isi
  sekarang: Persamaan (6) ada di 2.6 dan dirujuk di 4.2 → perlu klarifikasi ke komentator. `[TEMUAN]`

## Temuan koding (diisi SESI-1/SESI-2)

- **2026-12-17** · `server.py` `_publish_mqtt_async`: payload `timestamp` masih string literal
  `'CURRENT_TIMESTAMP'`, bukan waktu sebenarnya → perlu diperbaiki. `[TEMUAN]`
- **2026-12-17** · `kumpulkan_hasil_uji.py`: mengakses `PENULISAN/analisis` (huruf besar),
  sedangkan folder di repo `Penulisan/` (huruf kecil). Di Windows aman, di Linux tidak.
  `analisis_pengujian.py` belum ada di workspace ini → `--salin` akan gagal. `[TEMUAN]`
- **2026-12-17** · `Raspberry_Engine/app_checkin.py` & `app_checkout.py`: sisa versi Tkinter,
  tidak dipakai engine v2 headless. Kandidat dihapus/arsip. `[TEMUAN]`
- **2026-12-17** · Hasil uji belum lengkap: `log_mqtt.csv` belum ada; I1,I2,I3,I8,I9 di
  `integrasi_manual.csv` belum diisi. `[DATA-UJI]`
