# ============================================================
#   KONFIGURASI LAPTOP BACKEND
#   Sesuaikan ENGINE_URL dengan IP Raspberry Pi Anda
#   Cek IP RPi: hostname -I  (di terminal Raspberry Pi)
# ============================================================

import os as _os

# IP + Port engine Raspberry Pi
ENGINE_URL = _os.environ.get("EBGR_ENGINE_URL", "http://192.168.137.17:5001")   # <- GANTI dengan IP Raspberry Pi Anda

# Port server laptop
# 0.0.0.0 = terima koneksi dari semua interface (hotspot 192.168.137.x maupun LAN biasa)
# atau set env EBGR_SERVER_HOST ke IP laptop tertentu bila mau membatasi.
SERVER_HOST = _os.environ.get("EBGR_SERVER_HOST", "0.0.0.0")
SERVER_PORT = 5000
