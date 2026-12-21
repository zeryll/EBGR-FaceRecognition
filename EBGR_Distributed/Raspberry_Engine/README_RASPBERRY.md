# Cara Menjalankan Engine di Raspberry Pi (Klik Ganda)

Semua langkah dilakukan di Raspberry Pi. Kode inti (`engine.py`) tidak diubah; file ini hanya menambahkan launcher agar bisa dijalankan tanpa mengetik perintah.

## 1. Sekali saja: instalasi (jika belum)

Buka terminal di folder `Raspberry_Engine`, lalu jalankan:

```
bash install_raspberry.sh
```

Skrip ini memasang dependensi (termasuk `zenity` dan `curl` untuk dialog IP) dan membuat folder `venv`.

## 2. Sekali saja: atur IP laptop

**Cara termudah (klik ganda):** klik dua kali `Atur_IP_Laptop.desktop`, masukkan IP laptop (mis. `192.168.137.1`), klik OK.

IP disimpan ke file `laptop_ip.txt` dan otomatis dipakai engine. Di laptop, cek IP dengan `ipconfig` (Windows) — cari *IPv4 Address* pada adapter yang sama dengan Raspberry Pi.

**Cara lain (tanpa dialog):** buat file bernama `laptop_ip.txt` di folder ini berisi IP laptop saja, mis.:

```
192.168.137.1
```

Atau ubah nilai bawaan `_DEFAULT_LAPTOP_URL` di `engine_config.py`.

## 3. Jalankan engine (klik ganda)

- **Pemakaian normal:** klik dua kali `Jalankan_Engine.desktop`
- **Mode pengujian (merekam data Bab IV):** klik dua kali `Jalankan_Engine_Uji.desktop`

Jendela terminal akan terbuka dan menampilkan:

```
E-BGR RASPBERRY PI ENGINE
Program   : engine.py
Port      : 5001
Laptop URL: http://192.168.137.1:5000  (terhubung)
Tekan Ctrl+C untuk menghentikan
```

Jika statusnya `(BELUM terhubung — cek server/ip)`, pastikan `server.py`/`server_uji.py` di laptop sudah menyala dan IP benar. Bila belum benar, `start_engine.sh` akan menampilkan dialog untuk memasukkan IP laptop.

Biarkan jendela terminal tetap terbuka selama engine dipakai. Untuk berhenti: tekan `Ctrl+C` atau tutup jendelanya.

## 4. Jika klik dua kali hanya membuka file di teks editor

Linux (Raspberry Pi OS) meminta izin eksekusi untuk file `.desktop`/`.sh`. Buka terminal di folder ini lalu jalankan sekali:

```
chmod +x start_engine.sh atur_ip_laptop.sh Jalankan_Engine.desktop Jalankan_Engine_Uji.desktop Atur_IP_Laptop.desktop
```

Setelah itu klik dua kali lagi. Bila muncul pertanyaan "Trust and Launch" / "Execute", pilih **Execute** / **Trust**.

## 5. Cek cepat tanpa dashboard

Dari laptop/peramban, buka: `http://<IP_RASPBERRY>:5001/engine/status`

Engine sehat bila muncul JSON dengan `"status": "ok"`. (Ganti `<IP_RASPBERRY>` dengan IP Raspberry Pi, cek di RPi dengan `hostname -I`.)
