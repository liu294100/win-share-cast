@echo off
setlocal
for %%I in ("%~dp0..\..") do set "ROOT=%%~fI"
cd /d "%ROOT%"
python -m pip install -r requirements-dev.txt || exit /b 1
if not exist assets\app.ico python scripts\make_icon.py || exit /b 1
python -m PyInstaller --noconfirm --clean WinShareCast.spec || exit /b 1
exit /b 0
