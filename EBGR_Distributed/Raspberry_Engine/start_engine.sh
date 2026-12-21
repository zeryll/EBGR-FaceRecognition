#!/bin/bash
# ============================================================
#   E-BGR ENGINE -- Raspberry Pi
#   Menjalankan engine.py (atau engine_uji.py bila diberi argumen).
#   Bisa dijalankan dengan klik dua kali lewat Jalankan_Engine.desktop
#   atau dari terminal: bash start_engine.sh [engine.py|engine_uji.py]
# ============================================================
set -u
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR" || exit 1

TARGET="${1:-engine.py}"
if [ ! -f "$SCRIPT_DIR/$TARGET" ]; then
    echo "[!] File $TARGET tidak ditemukan di $SCRIPT_DIR"
    exit 1
fi

# --- Cari Python dari venv ---
PY=""
for kandidat in "$SCRIPT_DIR/venv/bin/python" "$SCRIPT_DIR/venv/bin/python3"; do
    if [ -x "$kandidat" ]; then
        PY="$kandidat"
        break
    fi
done
if [ -z "$PY" ]; then
    echo "============================================================"
    echo "  [!] Folder venv belum ada / rusak."
    echo "  Jalankan sekali di terminal: bash install_raspberry.sh"
    echo "============================================================"
    exit 1
fi

# --- Tentukan URL laptop (sama seperti engine_config._pilih_laptop_url) ---
URL="${EBGR_LAPTOP_URL:-}"
if [ -z "$URL" ] && [ -f "$SCRIPT_DIR/laptop_ip.txt" ]; then
    IP="$(tr -d ' \r\n' < "$SCRIPT_DIR/laptop_ip.txt")"
    if [ -n "$IP" ]; then
        case "$IP" in
            http*) URL="$IP" ;;
            *)     URL="http://$IP:5000" ;;
        esac
    fi
fi
if [ -z "$URL" ]; then
    URL="http://192.168.137.1:5000"
fi

# --- Cek apakah server laptop bisa dihubungi; kalau tidak, tanya lewat dialog ---
SERVER_OK=0
if command -v curl >/dev/null 2>&1; then
    kode="$(curl -s -m 2 -o /dev/null -w '%{http_code}' "$URL/" 2>/dev/null)"
    if [ -n "$kode" ] && [ "$kode" != "000" ]; then SERVER_OK=1; fi
fi

if [ "$SERVER_OK" -eq 0 ] && command -v zenity >/dev/null 2>&1 && [ -n "${DISPLAY:-}" ]; then
    IP_DEFAULT="$(echo "$URL" | sed -E 's#^https?://##; s#/.*$##; s#:.*$##')"
    IP_BARU="$(zenity --entry \
        --title="E-BGR Engine — IP Laptop" \
        --text="Server laptop ($URL) belum bisa dihubungi.\nMasukkan IP laptop (kosongkan untuk tetap memakai $IP_DEFAULT):" \
        --entry-text="$IP_DEFAULT" 2>/dev/null)" || true
    IP_BARU="$(echo "$IP_BARU" | tr -d ' \r\n')"
    if [ -n "$IP_BARU" ]; then
        echo "$IP_BARU" > "$SCRIPT_DIR/laptop_ip.txt"
        case "$IP_BARU" in
            http*) URL="$IP_BARU" ;;
            *)     URL="http://$IP_BARU:5000" ;;
        esac
        export EBGR_LAPTOP_URL="$URL"
    fi
fi

echo "============================================================"
echo "  E-BGR RASPBERRY PI ENGINE"
echo "  Program   : $TARGET"
echo "  Port      : 5001"
echo "  Laptop URL: $URL  $([ "$SERVER_OK" -eq 1 ] && echo '(terhubung)' || echo '(BELUM terhubung — cek server/ip)')"
echo "  Tekan Ctrl+C untuk menghentikan"
echo "============================================================"

export DISPLAY="${DISPLAY:-:0}"
exec "$PY" "$SCRIPT_DIR/$TARGET"
