#!/bin/bash
# ============================================================
#   Atur IP laptop untuk E-BGR Raspberry Engine
#   Menyimpan IP ke laptop_ip.txt (dibaca otomatis oleh engine_config.py
#   dan start_engine.sh). Jalankan lewat Atur_IP_Laptop.desktop atau:
#       bash atur_ip_laptop.sh
# ============================================================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET="$SCRIPT_DIR/laptop_ip.txt"

LAMA=""
if [ -f "$TARGET" ]; then
    LAMA="$(tr -d ' \r\n' < "$TARGET")"
fi
if [ -z "$LAMA" ]; then
    LAMA="192.168.137.1"
fi

if command -v zenity >/dev/null 2>&1 && [ -n "${DISPLAY:-}" ]; then
    IP="$(zenity --entry --title="E-BGR — IP Laptop" \
        --text="Masukkan IP laptop (server Flask port 5000):\nContoh: 192.168.137.1" \
        --entry-text="$LAMA" 2>/dev/null)" || exit 0
else
    read -r -p "Masukkan IP laptop (mis. 192.168.137.1): " IP
fi

IP="$(echo "$IP" | tr -d ' \r\n')"
if [ -z "$IP" ]; then
    echo "[!] Dibatalkan / kosong."
    exit 1
fi

# Buang awalan http:// dan :port bila user mengetik URL lengkap
IP="${IP#http://}"
IP="${IP#https://}"
IP="${IP%%/*}"
IP="${IP%%:*}"

if ! echo "$IP" | grep -Eq '^[0-9]{1,3}(\.[0-9]{1,3}){3}$'; then
    MSG="Format IP tidak valid: $IP"
    echo "[!] $MSG"
    if command -v zenity >/dev/null 2>&1 && [ -n "${DISPLAY:-}" ]; then
        zenity --error --title="E-BGR" --text="$MSG" 2>/dev/null
    fi
    exit 1
fi

echo "$IP" > "$TARGET"
echo "[OK] IP laptop disimpan: $IP -> $TARGET"
if command -v zenity >/dev/null 2>&1 && [ -n "${DISPLAY:-}" ]; then
    zenity --info --title="E-BGR" \
        --text="IP laptop disimpan: $IP\nSekarang klik dua kali Jalankan_Engine" 2>/dev/null
fi
