# E-BGR — Sistem Verifikasi Identitas Tamu Terdistribusi

Repo: https://github.com/zeryll/EBGR-FaceRecognition

Struktur terbaru ada di folder `EBGR_Distributed/`:

- `EBGR_Distributed/Raspberry_Engine/` — engine kamera + pengenalan wajah (Flask, port 5001)
- `EBGR_Distributed/Laptop_Backend/` — server Flask (port 5000), dashboard web, SQLite
- `EBGR_Distributed/PANDUAN_PENGUJIAN.md` — panduan pengujian Bab IV

Folder lama (`FaceRecognition_EBGR/`, `Web_Dashboard_EBGR/`, `Face recognition/`,
`Raspberry_Engine/` di root) tetap ada sebagai arsip versi sebelumnya.

## Mengunduh kode ke Raspberry Pi

```bash
cd ~
git clone https://github.com/zeryll/EBGR-FaceRecognition.git EBGR
cd EBGR/EBGR_Distributed/Raspberry_Engine
```

Jika `git` belum ada di Raspberry Pi: `sudo apt-get update && sudo apt-get install -y git`.

Kemudian ikuti `README_RASPBERRY.md`:

```bash
bash install_raspberry.sh          # sekali saja (memasang dependensi + venv)
bash start_engine.sh engine.py     # atau engine_uji.py untuk mode pengujian
```

Kamera & IP laptop diatur di `engine_config.py` / `laptop_ip.txt`
(lihat `README_RASPBERRY.md`).

## Mengunduh di Laptop (Windows)

- Unduh ZIP dari GitHub (**Code → Download ZIP**) lalu ekstrak; atau
  `git clone https://github.com/zeryll/EBGR-FaceRecognition.git`
- Jalankan backend: klik dua kali `Jalankan_Backend.bat` (normal) atau
  `Jalankan_Backend.bat uji` lewat cmd (mode pengujian).
- Ambil tabel Bab IV: klik dua kali `Ambil_Data_Skripsi.bat`.

Data uji, foto wajah, venv, dan file zip tidak ikut ke GitHub (lihat `.gitignore`).
