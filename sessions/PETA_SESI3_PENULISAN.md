# PETA KERJA SESI-3 (PENULISAN) — E-BGR TA

Dibuat: 2026-12-17 · Pemilik: SESI-3 Penulisan
Tujuan: memastikan SESI-3 hanya menyentuh wilayahnya, dan tahu **file mana** yang harus
diperiksa ulang kalau SESI-1/SESI-2 mengubah kode atau data.

> Baca dulu: `GEMINI.md` → `SESSION_TRACKER.md` → `sessions/CHANGELOG.md` →
> `sessions/SHARED_CONTRACTS.md` → file ini.

---

## 1. Wilayah SESI-3 (boleh diubah)

- `Penulisan/` (naskah aktif `Penulisan/Draf_Skripsi_Bab1_sd_Bab5_IPB_v4.docx`)
- `Draf_Skripsi_Bab1_sd_Bab5_IPB_v4.docx` di root (duplikat identik — jangan diedit terpisah)
- `sessions/` baris/section milik SESI-3 (lihat aturan: jangan hapus isi sesi lain)

**Dilarang diubah SESI-3:** semua `*.py`, `*.js`, `*.html`, `*.css`, `*.sh`,
`EBGR_Distributed/**`, `EBGR_Simulasi_Laptop/**`.

## 2. Cara deteksi perubahan dari sesi koding

```powershell
powershell -ExecutionPolicy Bypass -File sessions\cek_perubahan.ps1
```

- Skrip membandingkan 45 file pemantau terhadap `sessions/baseline_sesi3.json`.
- Output `[BERUBAH]` / `[HILANG]` / `[BARU]` + kolom **Dampak naskah** menunjuk bagian mana
  naskah yang terdampak.
- Setelah selesai mengedit naskah (atau bila perubahan disengaja), kunci kondisi baru:
  ```powershell
  powershell -ExecutionPolicy Bypass -File sessions\cek_perubahan.ps1 -Rebuild
  ```
- Semua perubahan yang terdeteksi **wajib** dicatat di `sessions/CHANGELOG.md`.

## 3. Angka Bab IV yang terkunci (snapshot 26 Nov 2026, `untuk_bab4/`)

| Angka | Nilai | Sumber |
| --- | --- | --- |
| Pemindaian check-out | 73 | `untuk_bab4/lembar_uji_checkout.csv` |
| Wajah terdeteksi (matched) | 26 (35,6%) | idem |
| Gagal validasi (no_face) | 47 | idem |
| TP/FN @0,6 | 26 / 0 (recall 100%) | idem |
| Jarak min–maks / rata-rata | 0,1679–0,4434 / 0,3163 | idem (Σ 8,2235) |
| Latency check-out matched | 1.583 ms (1.220–1.972, sd 127) | idem (Σ 41.149) |
| Latency check-out semua scan | 1.392 ms (n=73) | idem |
| Ambang 0,40 → TP/FN → recall/FRR | 23/3 → 88,5% / 11,5% | idem |
| Check-in: permintaan Ambil Foto | 70 = 26 diterima (20 captured + 6 complete), 44 fail (40 no_face, 4 inconsistent) | `untuk_bab4/lembar_uji_checkin.csv` |
| Waktu check-in 3 foto | 4,753 s (4,536–5,086, sd 215) | idem (T001–T006) |
| Waktu tahap RPi (checkout) | HOG 1.305,6 ms (85,5%), vektor 158,4 ms, blur 15,6, ambil data 31,3, cocok 0,7, total 1.527,5 | `untuk_bab4/laporan_kumpul.md` |
| Sumber daya RPi | idle 2,1% / stream 15,4% / capture 31,0% CPU; RAM ≤ 590 MB; suhu ≤ 47,9 °C | `untuk_bab4/lembar_uji_sumberdaya.csv` |
| Tabel 9–12 (analisis 54 vektor, 11 orang) | 18 ID, 54 vektor, 1.179 pasangan beda orang | arsip `data/_arsip_sebelum_uji_20261123_123918/local_ebgr.db` |

Definisi baku (jangan ubah tanpa `[KONTRAK]` di `SHARED_CONTRACTS.md`):
ambang blur **100.0** · konsistensi 3 foto **0.4** · matching **0.6**.

### ⚠ Temuan data terbaru (perlu keputusan)
`hasil_uji/lembar_uji_checkout.csv` (bukan snapshot `untuk_bab4/`) sekarang berisi **74 baris**
(27 matched). Ada baris **no 74, 2026-12-01 12:45:58, S04, jarak 0,5836, latency 1862** yang
**belum masuk naskah** (naskah masih 73/26). Angka di naskah berasal dari snapshot `untuk_bab4/`
(26 Nov). Jangan hitung ulang angka naskah sebelum keputusan dibuat:
- pakai snapshot `untuk_bab4/` (selaras dengan naskah sekarang), atau
- regenerasi `kumpulkan_hasil_uji.py --salin` dan perbarui Bab 4 + abstrak + Bab 5.

## 4. Status revisi naskah (28 komentar Word, Farchan Putra Indrianto, 28 Nov 2026)

Semua komentar di `Penulisan/Draf_Skripsi_Bab1_sd_Bab5_IPB_v4.docx`. Kelompok:

| Tema | Komentar | Tindakan |
| --- | --- | --- |
| A. Penomoran persamaan Bab 2 tidak perlu bernomor (kecuali dipakai Bab 3+) | 15, 18, 22, 23 | Cek per persamaan: (1)–(4), (5) hapus nomor; **(6) Euclidean dipakai di 4.2 → tetap** |
| B. Rujuk "Persamaan N" secara eksplisit di paragraf rumus | 43, 44, 45, 47, 55, 57 | Ubah kalimat jadi "...dihitung dengan Persamaan 7, Recall dengan Persamaan 9..." |
| C. Bab 4 tidak definisi ulang; panggil nomor Persamaan Bab 3 | 73, 74, 79, 81, 84, 88, 89, 91 | Hapus penomoran ulang (20)–(33) di Bab 4 → rujuk nomor Bab 3. **Menyentuh penomoran global** |
| D. Referensi lebih recent (5 tahun) | 21, 25, 27, 30 | Cari sumber ≥ 2021 untuk ResNet/Dlib, Sistem Terdistribusi, RESTful API, MQTT |
| E. Tambahan konten | 16 (persen CNN lebih lambat), 32 (gambar RPi), 61 (flow MQTT), 64 (fitur website/log), 83 (dasar kriteria 90%) | Tambah data/gambar/justifikasi |
| F. Klarifikasi | 56 ("Euclidean belum didefinisi di Bab 2/3/4") | Cek ulang: Persamaan (6) sudah ada di 2.6 dan dirujuk di 4.2 → konfirmasi ke komentator |

## 5. Peta keterkaitan naskah ↔ kode ↔ data (kalau koding berubah, cek bagian ini)

| Bagian naskah | Sumber yang harus cocok |
| --- | --- |
| 2.4 OpenCV & blur; 3.5.2; 4.1 | `vision.py` (`threshold=100.0`), `engine_config.BLUR_THRESHOLD` |
| 2.6 ResNet Dlib; 3.7; 4.2; 4.3 | `face_engine.py` (`find_match` 0.6, `is_consistent` 0.4, `detect_faces` HOG, `get_embeddings` 128-D) |
| 3.5.1 arsitektur; 3.8.1 Tabel 7; 4.5 | `server.py`, `engine.py`, `laptop_api.py`, `laptop_api` endpoint /api/* & /engine/* |
| 3.5.2 flowchart; 3.6; 3.7 | `engine.py` (validasi, sequence capture, confirm-checkout), `engine_config.py` (kamera MJPG, auto-probe 0,2,4,1) |
| 3.8.2 Tabel 8 skema DB | `modules/database.py` (tabel `tamu`, `log_verifikasi`), kolom cadangan `nik`, `periode_akses`, `duration_visit` |
| 3.8.3 dashboard/admin/user; 4.1 Gambar 6–13 | `web/app.js`, `web/index.html`, `web/login.html`, `web/style.css`; interval status RPi 15.000 ms |
| 3.8.4 & 2.10 MQTT | `server._publish_mqtt_async` (broker.emqx.io:1883, topik `ebgr/tamu/checkin`/`checkout`), `web/app.js` (wss://broker.emqx.io:8084/mqtt) |
| 3.4.1 metrik & 4.3.2 Tabel 14–15 | `ringkas_uji_otomatis.py`, `server_uji.py` (definisi TP/FP/FN/TN, latency_ms) |
| 3.4.2 latency; 4.4 Tabel 17–19 | `engine_uji.py` (`capture_*.csv`, `lembar_uji_sumberdaya_*.csv`), `untuk_bab4/waktu_tahap_rpi.csv`, `laporan_kumpul.md` |
| 4.5 Tabel integrasi (I1–I9) | `hasil_uji/integrasi_manual.csv` (saat ini **kosong**), `laporan_kumpul.md` |
| 4.2 Tabel 9–12 | arsip DB asli `data/_arsip_sebelum_uji_20261123_123918/local_ebgr.db` |
| 1.1, Bab 5 saran | mengikuti hasil Bab 4 dan keterbatasan |

## 6. Catatan terbuka untuk sesi koding (jangan diperbaiki SESI-3)

- `server.py` `_publish_mqtt_async`: payload `timestamp` masih literal `'CURRENT_TIMESTAMP'`.
- `kumpulkan_hasil_uji.py` menulis ke `PENULISAN/analisis` (huruf besar) sedangkan folder
  di repo `Penulisan/` (huruf kecil) — aman di Windows, gagal di Linux. `analisis_pengujian.py`
  tidak ada di workspace sehingga `--salin` akan gagal.
- `Raspberry_Engine/app_checkin.py` & `app_checkout.py`: sisa versi Tkinter.
- `EBGR_Simulasi_Laptop/.../engine.py` beda tipis dari asli (tidak membaca `BLUR_THRESHOLD` dari config).
- Hasil uji belum lengkap: `log_mqtt.csv` belum ada; `integrasi_manual.csv` (I1, I2, I3, I8, I9) kosong.

## 7. Aturan penulisan angka (anti-melenceng)

1. Angka Bab IV hanya dari snapshot `hasil_uji/untuk_bab4/` (atau hasil `kumpulkan_hasil_uji.py`
   yang disalin resmi). Jangan mengarang.
2. Setiap angka yang berubah → catat di `sessions/CHANGELOG.md` dengan tag `[KONTRAK-NASKAH]`
   atau `[DATA-UJI]`.
3. Definisi yang tidak boleh berubah tanpa `[KONTRAK]`: blur 100.0, konsistensi 0.4, matching 0.6,
   definisi latency (server laptop, `POST /api/engine/capture`), kondisi standar
   (1,0 m · sedang (kecerahan citra 80–160) · frontal · tanpa aksesoris), kode subjek `S..`/`N..`.
   **Catatan 17 Des 2026:** input/kolom `lux` DIHAPUS; kelas `cahaya` (terang/sedang/redup) kini
   otomatis dari `kecerahan` citra (redup <80, terang ≥160, else sedang) — naskah yang menyebut
   "88–110 lux" / "100–300 lux" perlu disesuaikan (lihat `sessions/CHANGELOG.md`).
4. Simulasi laptop bukan sumber angka latency/RAM/suhu Raspberry Pi (lihat `BACA_SAYA.md`).
