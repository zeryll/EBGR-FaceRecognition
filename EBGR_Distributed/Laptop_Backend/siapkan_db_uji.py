"""
Menyiapkan basis data KOSONG untuk pengujian Bab IV, tanpa menghapus data lama.

    venv\\Scripts\\python.exe siapkan_db_uji.py              # arsipkan data lama, mulai DB kosong
    venv\\Scripts\\python.exe siapkan_db_uji.py --ulang       # buang uji coba, mulai lagi dari nol
    venv\\Scripts\\python.exe siapkan_db_uji.py --kembalikan  # setelah pengujian: kembalikan data lama

Yang dilakukan (server.py / server_uji.py HARUS dimatikan dulu):
  - data/local_ebgr.db dan data/tamu/  -> dipindah ke data/_arsip_sebelum_uji_<waktu>/
    (isi dicek dengan SHA-256 sebelum & sesudah dipindah; tidak ada yang dihapus)
  - Saat server dijalankan lagi, basis data kosong dibuat otomatis dan ID tamu mulai dari T001.
  - --kembalikan: data hasil uji dipindah ke data/_hasil_uji_<waktu>/, lalu arsip terakhir
    dikembalikan ke tempat semula.
"""
import glob
import hashlib
import os
import shutil
import socket
import sys
from datetime import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data')
DB = os.path.join(DATA, 'local_ebgr.db')
TAMU = os.path.join(DATA, 'tamu')
sys.path.append(BASE)
from config import SERVER_HOST, SERVER_PORT  # noqa: E402


def server_menyala():
    for host in (SERVER_HOST, '127.0.0.1'):
        try:
            with socket.create_connection((host, SERVER_PORT), timeout=1):
                return True
        except OSError:
            pass
    return False


def sidik(paths_root):
    """{path relatif: sha256} untuk local_ebgr.db + semua file di tamu/ pada sebuah folder."""
    hasil = {}
    for p in [os.path.join(paths_root, 'local_ebgr.db')] + \
            glob.glob(os.path.join(paths_root, 'tamu', '**', '*'), recursive=True):
        if os.path.isfile(p):
            with open(p, 'rb') as fh:
                hasil[os.path.relpath(p, paths_root)] = hashlib.sha256(fh.read()).hexdigest()
    return hasil


def pindah(dari_root, ke_root):
    os.makedirs(ke_root, exist_ok=True)
    sebelum = sidik(dari_root)
    for nama in ('local_ebgr.db', 'tamu'):
        src = os.path.join(dari_root, nama)
        if os.path.exists(src):
            shutil.move(src, os.path.join(ke_root, nama))
    sesudah = sidik(ke_root)
    if sebelum != sesudah:
        print('[!] PERINGATAN: isi file berbeda setelah dipindah. Jangan lanjutkan, periksa:', ke_root)
        sys.exit(1)
    print(f'    {len(sesudah)} file dipindah ke {ke_root} (SHA-256 identik)')


def main():
    if server_menyala():
        print(f'[!] Server masih menyala di port {SERVER_PORT}. Tutup dulu jendela server.py, lalu ulangi.')
        sys.exit(1)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    arsip = sorted(glob.glob(os.path.join(DATA, '_arsip_sebelum_uji_*')))

    if '--ulang' in sys.argv:
        # Buang hasil uji coba: DB uji + foto + lembar CSV dipindah, arsip data asli tidak disentuh
        tujuan = os.path.join(DATA, f'_hasil_uji_{stamp}')
        print('[1/1] Memindahkan data uji coba (DB, foto, lembar CSV)...')
        pindah(DATA, tujuan)
        hasil_uji = os.path.join(BASE, 'hasil_uji')
        if os.path.isdir(hasil_uji):
            shutil.move(hasil_uji, os.path.join(tujuan, 'hasil_uji'))
            print(f'    hasil_uji/ dipindah ke {tujuan}')
        os.makedirs(TAMU, exist_ok=True)
        print('Selesai. Pengujian bisa dimulai lagi dari nol (ID mulai T001).')
        return

    if '--kembalikan' in sys.argv:
        if not arsip:
            print('[!] Tidak ada folder _arsip_sebelum_uji_* untuk dikembalikan.')
            sys.exit(1)
        asli = arsip[0]  # arsip paling awal = data asli sebelum pengujian
        print('[1/2] Menyimpan data hasil pengujian...')
        pindah(DATA, os.path.join(DATA, f'_hasil_uji_{stamp}'))
        print(f'[2/2] Mengembalikan data lama dari {os.path.basename(asli)}...')
        pindah(asli, DATA)
        os.rmdir(asli) if not os.listdir(asli) else None
        print('Selesai. Data lama sudah kembali.')
        return

    if arsip:
        print(f'[!] Data asli sudah diarsipkan di {os.path.basename(arsip[0])}.')
        print('    Untuk mengulang pengujian dari nol gunakan:  siapkan_db_uji.py --ulang')
        sys.exit(1)

    print('[1/1] Mengarsipkan data lama...')
    pindah(DATA, os.path.join(DATA, f'_arsip_sebelum_uji_{stamp}'))
    os.makedirs(TAMU, exist_ok=True)
    print('Selesai. Jalankan server_uji.py: basis data kosong dibuat otomatis (ID mulai T001).')


if __name__ == '__main__':
    main()
