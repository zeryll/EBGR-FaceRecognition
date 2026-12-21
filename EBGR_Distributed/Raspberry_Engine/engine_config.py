# ============================================================
#   KONFIGURASI ENGINE — Raspberry Pi
#   IP laptop dapat diatur lewat salah satu cara (urutan prioritas):
#     1. Variabel lingkungan EBGR_LAPTOP_URL
#     2. File laptop_ip.txt di folder ini (cukup isi IP-nya, mis. 192.168.137.1)
#     3. Nilai bawaan di bawah
# ============================================================
import os as _os

_BASE = _os.path.dirname(_os.path.abspath(__file__))
_DEFAULT_LAPTOP_URL = "http://192.168.137.1:5000"


def _pilih_laptop_url():
    env = _os.environ.get("EBGR_LAPTOP_URL", "").strip()
    if env:
        return env if env.startswith("http") else f"http://{env}:5000"
    jalur = _os.path.join(_BASE, "laptop_ip.txt")
    if _os.path.exists(jalur):
        try:
            isi = open(jalur, encoding="utf-8").read().strip()
        except OSError:
            isi = ""
        if isi:
            return isi if isi.startswith("http") else f"http://{isi}:5000"
    return _DEFAULT_LAPTOP_URL


# IP Laptop yang menjalankan server Flask (port 5000)
LAPTOP_URL = _pilih_laptop_url()

# Port engine Raspberry Pi
ENGINE_HOST = "0.0.0.0"
ENGINE_PORT = 5001

# ============================================================
#   SUMBER KAMERA (CAMERA_SOURCE)
#   - Gunakan angka 0 untuk USB Webcam biasa:
#       CAMERA_SOURCE = 0
#   - Gunakan URL streaming jika menggunakan kamera HP (IP Webcam):
#       CAMERA_SOURCE = "http://192.168.x.hp:8080/video"
# ============================================================
CAMERA_SOURCE = 0


# ============================================================
#   AMBANG BLUR (Variance of Laplacian)
#   Foto ditolak "buram" jika nilai var < BLUR_THRESHOLD.
#   Nilai ini bergantung pada webcam: 100 cocok untuk Xiaovv,
#   webcam lain perlu dikalibrasi dengan: python3 kalibrasi_blur.py
# ============================================================
BLUR_THRESHOLD = 100.0
