@echo off
REM ============================================================
REM   E-BGR LAPTOP BACKEND -- satu tombol klik
REM   Klik dua kali untuk mode NORMAL (server.py)
REM   Untuk mode UJI (merekam data Bab IV), jalankan lewat cmd:
REM       Jalankan_Backend.bat uji
REM ============================================================
cd /d "%~dp0"
set PYTHONWARNINGS=ignore
set PYTHONIOENCODING=utf-8

set TARGET=server.py
if /i "%~1"=="uji" set TARGET=server_uji.py

set PY=
if exist "venv\Scripts\python.exe" (
    "venv\Scripts\python.exe" --version >nul 2>nul
    if not errorlevel 1 set PY=venv\Scripts\python.exe
)

if not defined PY (
    where py >nul 2>nul
    if not errorlevel 1 set PY=py
)
if not defined PY (
    where python >nul 2>nul
    if not errorlevel 1 set PY=python
)

if not defined PY (
    echo [!] Python tidak ditemukan - venv rusak atau belum ada, dan Python sistem tidak ada.
    echo     Perbaiki dengan membuat ulang venv di folder ini:
    echo       python -m venv venv
    echo       venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)

echo ============================================================
echo   E-BGR LAPTOP BACKEND  (%TARGET%)
echo   Tekan Ctrl+C untuk menghentikan
echo ============================================================
start "" /b cmd /c "timeout /t 4 /nobreak >nul & start "" http://127.0.0.1:5000"
%PY% %TARGET%
if errorlevel 1 (
    echo.
    echo [!] Proses berhenti dengan kode kesalahan. Periksa pesan di atas.
    pause
)
