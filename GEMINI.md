# GEMINI.md — Panduan Kerja Multi-Session E-BGR

Dokumen ini adalah **aturan main tunggal** untuk semua sesi AI & developer pada proyek TA E-BGR.
Wajib dibaca sebelum menyentuh file apa pun.

## Peran sesi

| ID | Nama | Wilayah kerja (boleh diubah) | Dilarang diubah |
| --- | --- | --- | --- |
| SESI-1 | Backend (Laptop) | `EBGR_Distributed/Laptop_Backend/` (kecuali `venv/`), `EBGR_Simulasi_Laptop/Laptop_Backend/` | `Raspberry_Engine/`, `Penulisan/`, `*.docx` |
| SESI-2 | Raspberry Engine | `EBGR_Distributed/Raspberry_Engine/`, `EBGR_Simulasi_Laptop/Raspberry_Engine/` | `Laptop_Backend/`, `Penulisan/`, `*.docx` |
| SESI-3 | Penulisan | `Penulisan/`, `Draf_Skripsi_*.docx`, `sessions/hasil/` | Semua kode `*.py`, `*.js`, `*.html`, `*.sh` |
| Semua | Koordinasi | `sessions/` (`CHANGELOG.md`, `SHARED_CONTRACTS.md`), `SESSION_TRACKER.md` | — (hanya menambah/memperbarui bagian sesi sendiri) |

Aturan keras:
- Sesi koding **tidak boleh** mengedit isi naskah/skripsi (`.docx`, `Penulisan/`).
- Sesi penulisan **tidak boleh** mengubah kode. Jika menemukan ketidaksesuaian kode ↔ naskah, catat di `sessions/CHANGELOG.md` bagian "Temuan penulisan" dan minta SESI-1/SESI-2 memperbaiki.
- Kode `EBGR_Distributed/` adalah **sumber asli**; `EBGR_Simulasi_Laptop/` adalah cermin untuk simulasi. Perubahan logika harus diterapkan ke keduanya, kecuali `config.py` dan `engine_config.py` (memang sengaja berbeda).

## Alur kerja wajib tiap sesi (sinkronisasi)

1. Baca `SESSION_TRACKER.md` → lihat status & catatan sesi lain.
2. Baca bagian `sessions/CHANGELOG.md` terbaru → pahami perubahan yang terjadi sejak terakhir.
3. Baca `sessions/SHARED_CONTRACTS.md` → patuhi kontrak API/data/nama.
4. Kerjakan tugas hanya di wilayah sendiri.
5. Selesai bekerja: **wajib** menambah baris di `sessions/CHANGELOG.md` dan memperbarui `SESSION_TRACKER.md`.

Format baris changelog:
`| YYYY-MM-DD HH:MM | SESI-x | path/file | apa yang berubah | dampak ke naskah | perlu ulang uji? |`

## "Jangan melenceng" — sumber kebenaran angka Bab IV

Semua angka Bab IV berasal dari **satu jalur** saja:

```
uji di RPi/Laptop
  → EBGR_Distributed/*/hasil_uji/*.csv
  → Laptop_Backend/kumpulkan_hasil_uji.py --salin
  → PENULISAN/analisis/hasil/analisis_pengujian.md
  → naskah Bab IV
```

- Sesi penulisan hanya mengutip angka dari `analisis_pengujian.md` (atau `hasil_uji/ringkasan_uji.md` jika belum disalin).
- Jika ada angka di naskah yang tidak cocok dengan sumber di atas, laporkan lewat changelog — jangan dikarang.
- Definisi yang tidak boleh berubah tanpa dicatat di `SHARED_CONTRACTS.md`: ambang blur `100.0`, ambang konsistensi `0.4`, ambang pencocokan `0.6`.

## Peringatan data penting

- `EBGR_Distributed/Laptop_Backend/data/local_ebgr.db` saat ini berisi **data uji**, bukan data 11 orang asli.
  Jangan jalankan `analisis_dataset.py` sebelum menjalankan `siapkan_db_uji.py --kembalikan`.
- Data asli ada di `data/_arsip_sebelum_uji_*`; hasil uji ada di `data/_hasil_uji_*`.

## Status & catatan

Lihat `SESSION_TRACKER.md` dan `sessions/SHARED_CONTRACTS.md`.
