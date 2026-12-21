@echo off
REM ============================================================
REM   E-BGR -- PUSH KE GITHUB (satu tombol klik)
REM   Commit semua perubahan kode/dokumen lalu push ke repo:
REM   https://github.com/zeryll/EBGR-FaceRecognition
REM   Catatan: data uji, foto wajah, venv, zip TIDAK ikut (lihat .gitignore).
REM ============================================================
cd /d "%~dp0"
set GIT="%USERPROFILE%\minigit\cmd\git.exe"
if not exist %GIT% set GIT=git

%GIT% add -A
%GIT% commit -m "Update dari laptop" 
%GIT% push origin main
echo.
echo Selesai. Cek: https://github.com/zeryll/EBGR-FaceRecognition
pause
