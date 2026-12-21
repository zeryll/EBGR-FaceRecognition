# E-BGR Mode Simulasi (tanpa Raspberry Pi)

Salinan sistem `EBGR_Distributed` yang berjalan sepenuhnya di laptop. Engine (pengganti Raspberry Pi)
dan server laptop berjalan di komputer yang sama, dan kamera memakai webcam laptop.
Folder asli `EBGR_Distributed` **tidak diubah**.

## Cara menjalankan
1. (Sekali saja, sudah dilakukan) `Install_Simulasi.bat` → membuat `venv` Python 3.11.
2. Klik dua kali `Jalankan_Simulasi.bat`. Dua jendela hitam terbuka (engine dan server), lalu
   peramban membuka http://127.0.0.1:5000.
3. Login: admin `admin` / `ebgr2025`, user `denzel` / `ta2025`.
4. Untuk berhenti, tutup kedua jendela hitam.

## Perbedaan dengan sistem asli
| Bagian | Asli | Simulasi |
| --- | --- | --- |
| Engine | Raspberry Pi 4B, port 5001 | Laptop, `127.0.0.1:5001` |
| Server | Laptop, port 5000 | Laptop, `127.0.0.1:5000` |
| Kamera | Webcam USB Xiaomi Xiaovv (V4L2) | Webcam laptop (`CAMERA_SOURCE = 0`; coba `1` untuk webcam USB) |
| Basis data | `EBGR_Distributed/Laptop_Backend/data` | `EBGR_Simulasi_Laptop/Laptop_Backend/data` (terpisah, mulai kosong) |
| Python | 3.14 (laptop) / Python RPi | 3.11, dlib dari paket `dlib-bin` 20.0.1 |

Kode program **sama persis** dengan aslinya; yang diubah hanya `Laptop_Backend/config.py` dan
`Raspberry_Engine/engine_config.py`. Vektor wajah hasil engine di laptop sudah dibandingkan dengan
vektor hasil Raspberry Pi di basis data asli: selisihnya 0,02–0,10 (akibat kompresi JPEG foto
tersimpan), jauh di bawah ambang 0,6, sehingga hasil pengenalan setara.

## Catatan untuk penulisan
- **Akurasi dan integrasi** dapat diuji dengan simulasi ini karena algoritmanya sama.
- **Latency dan sumber daya** hasil simulasi adalah kinerja *laptop* (Ryzen 7), bukan Raspberry Pi,
  sehingga akan jauh lebih cepat. Jika dipakai di Bab IV, tulis jelas bahwa pengujian dilakukan pada
  mode simulasi, atau ulangi pengukuran latency di Raspberry Pi ketika alat sudah bisa dipakai.
- Webcam laptop berbeda dari webcam Xiaomi Xiaovv, sehingga kualitas citra (dan hasil `blur`) bisa berbeda.
- Notifikasi MQTT tetap memakai `broker.emqx.io` sehingga butuh internet.
