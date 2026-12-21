# Multi-Session & Agent Protocol

Untuk panduan instruksi kerja per-session dan aturan workspace, silakan merujuk langsung ke:
- [GEMINI.md](./GEMINI.md)
- [SESSION_TRACKER.md](./SESSION_TRACKER.md)
- [sessions/SHARED_CONTRACTS.md](./sessions/SHARED_CONTRACTS.md)
- [sessions/CHANGELOG.md](./sessions/CHANGELOG.md)

Alur wajib tiap sesi:
1. Baca `SESSION_TRACKER.md` (status & catatan sesi lain).
2. Baca `sessions/CHANGELOG.md` (perubahan terbaru dari sesi lain).
3. Patuhi `sessions/SHARED_CONTRACTS.md` (API, kolom CSV, definisi angka Bab IV).
4. Kerjakan hanya di wilayah sesi sendiri.
5. Selesai bekerja: tambah baris di `sessions/CHANGELOG.md` dan perbarui `SESSION_TRACKER.md`.

Setiap sesi AI dan developer wajib mengidentifikasi ID Sesi (SESI-1 Backend, SESI-2 Raspberry, SESI-3 Penulisan) dan mematuhi batasan direktori serta kontrak API bersama.

## Sinkronisasi SESI-3 Penulisan ↔ sesi koding

- Peta kerja & angka terkunci: `sessions/PETA_SESI3_PENULISAN.md`
- Deteksi perubahan kode/data: `powershell -ExecutionPolicy Bypass -File sessions\cek_perubahan.ps1`
  (baseline: `sessions/baseline_sesi3.json`; kunci ulang setelah selesai dengan `-Rebuild`)
