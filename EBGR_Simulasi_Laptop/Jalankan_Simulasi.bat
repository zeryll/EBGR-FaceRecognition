@echo off
REM ============================================================
REM   E-BGR MODE SIMULASI — semua berjalan di laptop (tanpa Raspberry Pi)
REM   1. Engine (pengganti RPi) : http://127.0.0.1:5001  (webcam laptop)
REM   2. Server laptop + web    : http://127.0.0.1:5000
REM ============================================================
cd /d "%~dp0"
set PYTHONWARNINGS=ignore
set PYTHONIOENCODING=utf-8

if not exist "venv\Scripts\python.exe" (
    echo [!] Folder venv belum ada. Jalankan dulu: Install_Simulasi.bat
    pause
    exit /b 1
)

start "E-BGR Engine (Simulasi RPi)" cmd /k "cd /d "%~dp0Raspberry_Engine" && "%~dp0venv\Scripts\python.exe" engine.py"
start "E-BGR Server Laptop" cmd /k "cd /d "%~dp0Laptop_Backend" && "%~dp0venv\Scripts\python.exe" server.py"

echo Menunggu server siap...
timeout /t 6 /nobreak >nul
start "" http://127.0.0.1:5000
echo.
echo Dashboard dibuka di peramban: http://127.0.0.1:5000
echo Login admin: admin / ebgr2025     Login user: denzel / ta2025
echo Tutup kedua jendela hitam untuk menghentikan simulasi.
