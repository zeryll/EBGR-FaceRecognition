@echo off
REM ============================================================
REM   E-BGR -- AMBIL DATA UNTUK SKRIPSI (satu tombol klik)
REM   Menjalankan kumpulkan_hasil_uji.py lalu buat_tabel_bab4.py.
REM   Hasil: hasil_uji\untuk_bab4\tabel_bab4.md
REM ============================================================
cd /d "%~dp0"
set PYTHONIOENCODING=utf-8
set PYTHONWARNINGS=ignore

set PY=venv\Scripts\python.exe
if not exist "%PY%" (
    echo [!] venv tidak ditemukan. Jalankan dulu Jalankan_Backend.bat / perbaiki venv.
    pause
    exit /b 1
)

echo Mengumpulkan hasil uji dan membuat tabel Bab IV...
"%PY%" buat_tabel_bab4.py
if errorlevel 1 (
    echo.
    echo [!] Gagal. Periksa pesan di atas.
    pause
    exit /b 1
)

echo.
echo Selesai. Buka file: hasil_uji\untuk_bab4\tabel_bab4.md
pause
