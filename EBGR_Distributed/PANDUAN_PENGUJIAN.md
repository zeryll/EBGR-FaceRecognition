# Panduan Pengujian Bab IV (Raspberry Pi + Laptop)

Tiga file baru khusus pengujian. Semuanya **hanya membungkus** `engine.py` dan `server.py`
yang asli. Kode sistem tidak diubah, jadi yang diuji tetap sistem yang sebenarnya.

| File | Lokasi | Fungsi |
| --- | --- | --- |
| `siapkan_db_uji.py` | Laptop_Backend | Memindahkan data lama ke arsip, lalu mulai dari basis data kosong |
| `server_uji.py` | Laptop_Backend | Pengganti `server.py` selama pengujian: mencatat setiap Ambil Foto / Scan Wajah ke CSV, dan menyediakan Panel Uji |
| `engine_uji.py` | Raspberry_Engine | Pengganti `engine.py` selama pengujian: mencatat waktu tiap tahap di RPi dan memantau CPU/RAM/suhu |
| `ringkas_uji_otomatis.py` | Laptop_Backend | Ringkasan otomatis (akurasi/keberhasilan tiap foto, jumlah gagal, alasan gagal, latency, akurasi/confusion matrix). Diperbarui otomatis setiap capture dan bisa diunduh di `/uji/ringkasan` |
| `kumpulkan_hasil_uji.py` | Laptop_Backend | Setelah pengujian: menggabungkan semua CSV laptop + RPi, memperbaiki label, lalu membuat tabel Bab IV |

> **Pencatatan otomatis tanpa Panel Uji:** Panel Uji kini **tidak wajib diisi**. Setiap tombol Ambil Foto / Scan Wajah tetap tercatat otomatis di `hasil_uji/lembar_uji_checkin.csv` dan `hasil_uji/lembar_uji_checkout.csv`, lengkap dengan:
> percobaan ke-berapa, ketajaman (`var_blur`), kecerahan, jumlah & ukuran wajah, hasil konsistensi 3 foto, `match_pct`, serta ringkasan langsung di `hasil_uji/ringkasan_uji.md` dan `hasil_uji/ringkasan_uji.json` (atau `GET /uji/ringkasan?format=md|json`).
> Jika Panel tidak diisi, kode subjek otomatis `S01` (bisa diubah lewat variabel lingkungan `EBGR_KODE_SUBJEK`), kondisi dianggap standar (`1,0 m · sedang · frontal · tanpa aksesoris`), dan `terdaftar`/`id_tamu_sebenarnya` disimpulkan otomatis (kode `N..` = tidak terdaftar; `S..` = terdaftar dengan ID check-in terakhir milik kode itu).
> Mengisi Panel masih disarankan bila menguji variasi jarak/cahaya/pose/aksesoris agar kolom per-faktor pada laporan terisi.

## 1 Persiapan (sekali)

1. **Salin `engine_uji.py` ke Raspberry Pi**, ke folder yang sama dengan `engine.py`
   (mis. `~/Downloads/Raspberry_Engine`). File lain di RPi tidak perlu diganti.
2. **Matikan `server.py` di laptop** (tutup jendelanya), lalu di folder `Laptop_Backend`:
   ```
   venv\Scripts\python.exe siapkan_db_uji.py
   ```
   Data lama (`local_ebgr.db` + `data/tamu/`) dipindah ke `data/_arsip_sebelum_uji_<waktu>/`.
   Tidak ada yang dihapus. Galeri tamu menjadi kosong, dan ID tamu mulai lagi dari T001.
3. Siapkan subjek (≥ 10 terdaftar, ≥ 10 tidak terdaftar, beri kode S01, S02, ...),
   dan meteran (jarak). Ambang pencocokan tetap 0,6. Nilai lux tidak lagi diukur manual:
   kelas cahaya (`terang`/`sedang`/`redup`) dihitung otomatis dari kecerahan rata-rata citra
   wajah di setiap pemindaian check-out (`redup` < 80, `terang` ≥ 160, selain itu `sedang`;
   ambang dapat disetel lewat variabel lingkungan `EBGR_CAHAYA_REDUP` dan `EBGR_CAHAYA_TERANG`).

## 2 Menjalankan mode pengujian

- **Raspberry Pi:** `venv/bin/python engine_uji.py` (sebagai pengganti `engine.py`)
- **Laptop:** `venv\Scripts\python.exe server_uji.py` (sebagai pengganti `server.py`)
- Buka dua tab di peramban laptop:
  - Dashboard: `http://<IP laptop>:5000` (login admin)
  - **Panel Uji:** `http://<IP laptop>:5000/uji`

## 3 Saat menguji

1. Di **Panel Uji**, isi kode subjek dan kondisi (terdaftar, skenario, jarak,
   pose, aksesoris), lalu tekan **Simpan kondisi**.
2. Di **Dashboard**, lakukan check-in / check-out seperti biasa.
3. Setiap tombol yang ditekan otomatis tercatat satu baris berisi status, alasan gagal,
   `distance`, ID yang dikenali, dan latency. Baris terbaru tampil di Panel Uji.
4. Ganti kondisi di Panel Uji **sebelum** scan berikutnya.

Catatan:
- Kolom **ID tamu sebenarnya** boleh dikosongkan. Jika subjek check-in saat kode subjeknya
  aktif di panel, ID-nya diingat dan otomatis dipakai saat check-out (subjek terdaftar = `ya`).
- Untuk subjek tidak terdaftar dan semua scan kecuali yang terakhir, tekan **Bukan Saya**
  (sesuai protokol) agar tamu tetap `checked-in`.
- Untuk Tabel 23, biarkan sistem menyala sekitar 1 menit di setiap kondisi: idle (tanpa
  sesi), sesi aktif (stream terbuka), dan saat capture.

## 4 Hasil dan langkah setelah pengujian (otomatis)

1. Salin **seluruh** isi folder `hasil_uji/` dari RPi ke `Raspberry_Engine/hasil_uji/` di laptop.
   Semua file boleh ikut; file uji coba di jam lain otomatis dilewati.
2. Isi `Laptop_Backend/hasil_uji/integrasi_manual.csv` (kolom `berhasil` = ya/tidak) untuk
   I1, I2, I3, I8, I9. Templatnya dibuat otomatis saat skrip pertama kali dijalankan.
3. Pratinjau dulu, baca bagian **Peringatan**:
   ```
   venv\Scripts\python.exe kumpulkan_hasil_uji.py
   ```
4. Jika sudah benar, salin ke penulisan dan buat tabel Bab IV:
   ```
   venv\Scripts\python.exe kumpulkan_hasil_uji.py --salin
   ```
   Lembar lama di `PENULISAN/analisis/` dicadangkan ke `_arsip_lembar_<waktu>/`, lembar baru
   disalin, lalu `analisis_pengujian.py` dijalankan. Hasil:
   `PENULISAN/analisis/hasil/analisis_pengujian.md`. Angkanya dipindahkan ke Bab IV oleh session penulisan.

Yang diisi otomatis oleh `kumpulkan_hasil_uji.py`:

| Lembar | Sumber |
| --- | --- |
| `lembar_uji_checkin.csv` | Laptop `hasil_uji/`, apa adanya |
| `lembar_uji_checkout.csv` | Laptop `hasil_uji/`, label diperbaiki: cahaya dari kecerahan citra, skenario dari faktor yang berbeda dari kondisi standar, dan (mode satu subjek) kode `S01` + ID tamu aktif saat scan |
| `lembar_uji_integrasi.csv` | I4/I5 dari basis data + folder foto, I6/I7 dari `hasil_uji/log_mqtt.csv`, sisanya dari `integrasi_manual.csv` |
| `lembar_uji_sumberdaya.csv` | Gabungan `lembar_uji_sumberdaya_*.csv` RPi yang bertepatan dengan waktu pengujian |
| `waktu_tahap_rpi.csv` | Gabungan `capture_*.csv` RPi (bahan pembahasan waktu tiap tahap) |

`log_mqtt.csv` dibuat oleh `server_uji.py`: setiap notifikasi yang dikirim server dan benar-benar
kembali dari broker dicatat beserta tundaannya. Jadi I6/I7 tidak perlu diamati satu per satu.

Mode satu subjek (bawaan) menganggap semua scan adalah wajah penguji. Jika nanti ada subjek lain,
jalankan dengan `--banyak-subjek` agar label dari Panel Uji dipakai apa adanya.
`pemetaan_orang.csv` tidak perlu dipindahkan. Skrip memperingatkan bila ada scan yang cocok ke ID lain.

**Penting:** selama pengujian, `data/local_ebgr.db` berisi data uji, bukan data 11 orang.
Jangan menjalankan `PENULISAN/analisis/analisis_dataset.py` sebelum `siapkan_db_uji.py --kembalikan`.

## 4a Urutan pengujian satu subjek

Kondisi standar: 1,0 m · sedang (kecerahan 80–160) · frontal · tanpa aksesoris. Ubah **satu faktor
saja** per kelompok scan. Skenario ditentukan otomatis. Jika lebih dari satu faktor berbeda,
faktor yang diuji = pose > aksesoris > jarak > cahaya, dan kondisi lainnya tampil di tabel
"Kondisi latar" pada `hasil_uji/untuk_bab4/laporan_kumpul.md` (wajib disebut di naskah).

1. **Idle** ±1 menit tanpa sesi, lalu buka kamera tanpa menekan tombol ±1 menit (Tabel 23).
2. **Check-in** sekali (kondisi standar).
3. **Check-out variasi**: jarak 0,5/1,0/1,5/2,0; cahaya terang/sedang/redup (cukup atur
   pencahayaan ruangan, kelasnya dihitung otomatis); 7 pose; 4 aksesoris, masing-masing 3×.
   Tekan **Bukan Saya** setiap kali. Scan terakhir: **Ya, Benar**.
4. **Ulangi 9×**: check-in → Scan Wajah → Ya, Benar (latency, I4–I7).
   Jangan check-in lagi sebelum ID sebelumnya check-out.
5. **I1, I2, I3, I8, I9** sekali masing-masing, catat di `integrasi_manual.csv`.

**Definisi latency:** `latency_ms` diukur di server laptop, dari permintaan
`POST /api/engine/capture` diterima sampai respons dikirim (termasuk perjalanan ke RPi).
Peramban berjalan di laptop yang sama, jadi selisihnya dengan kolom Time di F12 hanya
beberapa milidetik. Sebutkan cara ini di Bab III.

Membuang data uji coba dan mulai lagi dari nol (DB, foto, dan `hasil_uji/` dipindah ke
`data/_hasil_uji_<waktu>/`; arsip data asli tidak disentuh). Matikan server dulu:
```
venv\Scripts\python.exe siapkan_db_uji.py --ulang
```

Kembali ke data lama setelah pengujian (matikan server dulu):
```
venv\Scripts\python.exe siapkan_db_uji.py --kembalikan
```

## 4b Pengujian dua subjek (S01 = penguji terdaftar, N01 = orang kedua tidak terdaftar)

Mulai dari nol: `siapkan_db_uji.py --ulang` (data 23-11 sudah tersimpan di arsip dan di
`PENULISAN/analisis/_arsip_lembar_*`). Kumpulkan hasil dengan:
```
venv\Scripts\python.exe kumpulkan_hasil_uji.py --banyak-subjek --salin
```
Pada mode ini kode `S..` otomatis = terdaftar dan `N..` = tidak terdaftar (pilihan "Terdaftar?"
di panel diabaikan), dan ID tamu sebenarnya diambil dari check-in terakhir milik kode itu.
Yang wajib benar di Panel Uji hanya **kode subjek** dan **kondisi**, diisi sebelum menekan tombol.

1. S01 check-in sekali (kondisi standar).
2. S01 check-out variasi satu faktor per kelompok, masing-masing 3×, tekan **Bukan Saya**.
3. N01 di depan kamera (S01 tetap checked-in): kondisi standar 20× + beberapa variasi,
   setiap kali tekan **Bukan Saya**.
4. Opsional: N01 check-in sebagai `S02`, lalu S01 dan S02 masing-masing scan 10× di kondisi
   standar (uji salah orang). Setelah itu S01 dan S02 check-out dengan **Ya, Benar**.
5. Siklus latency/integrasi: check-in → Scan → Ya, Benar, total 10× (boleh bergantian S01/S02).

