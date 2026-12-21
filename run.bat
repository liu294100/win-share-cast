@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

rem ---- Python check ----
where python >nul 2>nul || (
    echo [ERROR] Python 3.10+ not found. Install from https://www.python.org/
    pause & exit /b 1
)

rem ---- venv ----
if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating virtual environment...
    python -m venv .venv || (pause & exit /b 1)
)
set "PY=.venv\Scripts\python.exe"

rem ---- dependencies (reinstall only when requirements.txt changes) ----
fc /b requirements.txt .venv\.req >nul 2>nul
if errorlevel 1 (
    echo [2/3] Installing dependencies...
    "%PY%" -m pip install -q --upgrade pip
    "%PY%" -m pip install -q -r requirements.txt || (pause & exit /b 1)
    copy /y requirements.txt .venv\.req >nul
)

rem ---- ffmpeg ----
if not exist "vendor\ffmpeg\ffmpeg.exe" (
    where ffmpeg >nul 2>nul || (
        echo [3/3] Downloading ffmpeg...
        powershell -NoProfile -ExecutionPolicy Bypass -File "scripts\windows\fetch-ffmpeg.ps1"
    )
)

rem ---- launch: no args = GUI, otherwise CLI (e.g. run.bat scan) ----
if "%~1"=="" (
    start "" ".venv\Scripts\pythonw.exe" -m winsharecast
) else (
    "%PY%" -m winsharecast %*
)
endlocal
