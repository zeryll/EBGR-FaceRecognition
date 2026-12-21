# SESSION_TRACKER.md — Papan Status Sesi

Diperbarui oleh setiap sesi saat mulai/selesai bekerja. Satu baris per sesi.

## Status saat ini

| Sesi | Status | Sedang dikerjakan | Terakhir diperbarui |
| --- | --- | --- | --- |
| SESI-1 Backend (Laptop) | siap / idle | Backup+reset data uji, generator tabel Bab IV | 2026-12-21 |
| SESI-2 Raspberry Engine | siap / idle | — | 2026-12-21 |
| SESI-3 Penulisan | siap / idle | Peta kerja & detector perubahan siap | 2026-12-21 |

Keterangan status: `idle` = tidak mengerjakan apa-apa, `aktif` = sedang mengubah file (tulis file yang disentuh), `menunggu` = menunggu sesi lain.

## Handoff / catatan untuk sesi lain

- **2026-12-17 · Sistem koordinasi dibuat** (SESI-1): `GEMINI.md`, `SESSION_TRACKER.md`,
  `sessions/SHARED_CONTRACTS.md`, `sessions/CHANGELOG.md` sudah tersedia. Semua sesi wajib
  membaca keempatnya sebelum bekerja dan mencatat perubahan di `sessions/CHANGELOG.md`.
- Data uji saat ini ada di `Laptop_Backend/data/local_ebgr.db` (data uji, bukan data 11 orang).
  Sesi penulisan jangan menjalankan `analisis_dataset.py` sebelum `siapkan_db_uji.py --kembalikan`.
- Folder hasil uji belum lengkap: `log_mqtt.csv` belum ada; I1, I2, I3, I8, I9 di
  `hasil_uji/integrasi_manual.csv` belum diisi. Lihat `hasil_uji/untuk_bab4/laporan_kumpul.md`.
- **2026-12-17 · SESI-3 Penulisan**: baca `sessions/PETA_SESI3_PENULISAN.md` (peta kerja,
  angka Bab IV terkunci, sisa 28 komentar Word). Jalankan `sessions\cek_perubahan.ps1`
  untuk tahu file kode/data yang berubah sejak baseline dan bagian naskah yang terdampak.
- **Temuan SESI-3 (data)**: `hasil_uji/lembar_uji_checkout.csv` kini 74 baris (27 matched);
  ada baris no 74 (1 Des 2026, jarak 0,5836) di luar snapshot naskah (73/26, snapshot
  `untuk_bab4/`). Perlu keputusan sebelum angka Bab IV dihitung ulang.
- **2026-12-17 · SESI-1**: `[KONTRAK]` `lux` dihapus dari Panel Uji & skema CSV; kolom `cahaya`
  kini diturunkan otomatis dari `kecerahan` citra (redup <80, terang ≥160, else sedang; env
  `EBGR_CAHAYA_REDUP`/`EBGR_CAHAYA_TERANG`). SESI-3: sesuaikan kalimat "88–110 lux"/"100–300 lux"
  di naskah dan jalankan `cek_perubahan.ps1` (lalu `-Rebuild` bila sudah sesuai).
- **2026-12-21 · SESI-1 · DATA UJI DIKOSONGKAN**: semua data uji lama (DB, foto, CSV,
  `untuk_bab4`, 22 file) diarsipkan ke `Laptop_Backend/data/_hasil_uji_20261221_153453/`;
  CSV RPi lama ke `Raspberry_Engine/hasil_uji_lama_20261221_153453/`. DB aktif sekarang
  KOSONG (tamu 0, log 0). Pengujian baru akan menghasilkan data baru mulai ID T001.
  SESI-3: angka Bab IV di naskah masih dari snapshot lama (73 scan/26 matched) — jangan
  ditimpa sampai data baru selesai diuji dan disepakati.
- **2026-12-21 · SESI-1 · OTOMATISASI**: `buat_tabel_bab4.py` (Tabel 13-19 → `tabel_bab4.md`)
  dan launcher `Ambil_Data_Skripsi.bat` tersedia. Kolom `pose_foto` (Depan / Samping kiri /
  Samping kanan) ditambahkan ke `lembar_uji_checkin.csv`. Panduan pengujian: `PANDUAN_PENGUJIAN.md`.

## Cara memperbarui papan ini

1. Ubah baris sesi Anda (kolom Status, Sedang dikerjakan, Terakhir diperbarui).
2. Tambahkan poin di "Handoff / catatan" jika ada info yang perlu diketahui sesi lain.
3. Jangan menghapus baris sesi lain.
