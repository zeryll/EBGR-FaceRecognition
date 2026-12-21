@echo off
REM ============================================================
REM   Instalasi lingkungan Python untuk E-BGR mode simulasi.
REM   Butuh "uv" (https://docs.astral.sh/uv/). Dijalankan sekali saja.
REM   dlib dipasang dari paket siap pakai "dlib-bin" (tanpa kompilasi).
REM ============================================================
cd /d "%~dp0"
uv venv --python 3.11 venv || goto :err
uv pip install --python venv\Scripts\python.exe -r requirements_simulasi.txt || goto :err
uv pip install --python venv\Scripts\python.exe --no-deps face_recognition==1.3.0 || goto :err
echo.
echo Instalasi selesai. Jalankan: Jalankan_Simulasi.bat
pause
exit /b 0
:err
echo [!] Instalasi gagal. Periksa pesan di atas.
pause
exit /b 1
