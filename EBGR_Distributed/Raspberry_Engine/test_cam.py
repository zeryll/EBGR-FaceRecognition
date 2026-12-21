#!/usr/bin/env python3
"""
Script Diagnostik Kamera USB untuk Raspberry Pi
Jalankan di terminal Raspberry Pi:
    python3 test_cam.py
"""
import cv2
import os
import glob
import subprocess

print("=" * 60)
print("  DIAGNOSTIK WEBCAM RASPBERRY PI — E-BGR")
print("=" * 60)

# 1. Cek Device Video di Linux
print("\n[1] Memeriksa daftar perangkat video di /dev/video* :")
video_devices = sorted(glob.glob('/dev/video*'))
if video_devices:
    print(f"    Ditemukan: {', '.join(video_devices)}")
else:
    print("    [!] TIDAK DITEMUKAN perangkat /dev/video sama sekali!")

# 2. Cek lsusb
print("\n[2] Memeriksa perangkat USB (lsusb) :")
try:
    lsusb_out = subprocess.check_output(['lsusb'], text=True).strip()
    for line in lsusb_out.splitlines():
        if any(keyword in line.lower() for keyword in ['camera', 'webcam', 'video', 'uvc']):
            print(f"    -> [KAMERA TERDETEKSI] {line}")
        else:
            print(f"       {line}")
except Exception as e:
    print(f"    Gagal menjalankan lsusb: {e}")

# 3. Cek apakah ada under-voltage (daya drop) di kernel log
print("\n[3] Memeriksa status daya (Under-Voltage) :")
try:
    dmesg_out = subprocess.check_output(['dmesg'], text=True)
    volt_issues = [line for line in dmesg_out.splitlines() if 'under-voltage' in line.lower()]
    if volt_issues:
        print("    [PERINGATAN KERAS] Terdeteksi masalah daya (UNDER-VOLTAGE)!:")
        for line in volt_issues[-3:]:
            print(f"    ! {line}")
        print("    -> Daya adaptor Anda tidak cukup! Port USB RPi dimatikan otomatis.")
    else:
        print("    [OK] Tidak ada log under-voltage yang terdeteksi.")
except Exception as e:
    print(f"    Tidak bisa membaca dmesg (butuh sudo?): {e}")

# 4. Tes Buka Kamera dengan OpenCV di setiap index
print("\n[4] Menguji pembukaan kamera via OpenCV di setiap index (0-4) :")
working_index = None

for idx in [0, 1, 2, 4]:
    print(f"    Mencoba index {idx} (dengan V4L2 + MJPG)...", end=" ")
    cap = cv2.VideoCapture(idx, cv2.CAP_V4L2)
    if not cap.isOpened():
        # Coba fallback standar
        cap = cv2.VideoCapture(idx)

    if cap.isOpened():
        cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        ret, frame = cap.read()
        cap.release()
        if ret and frame is not None:
            print(f"BERHASIL! (Resolusi: {frame.shape[1]}x{frame.shape[0]})")
            working_index = idx
            break
        else:
            print("Gagal membaca frame.")
    else:
        print("Tidak bisa dibuka.")

print("\n" + "=" * 60)
if working_index is not None:
    print(f"  KESIMPULAN: Kamera berfungsi di index {working_index}!")
    print(f"  Gunakan index {working_index} pada konfigurasi kamera.")
else:
    print("  KESIMPULAN: Tidak ada index kamera yang berhasil membaca gambar.")
    print("  Kemungkinan terbesar: Daya adaptor tidak kuat, atau kabel/webcam longgar.")
print("=" * 60)
