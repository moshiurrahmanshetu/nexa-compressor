@echo off
REM Nexa Compressor diagnostic launcher — keeps console + logging visible.
setlocal
set "ROOT=%~dp0.."
set "PY=%ROOT%\.venv\Scripts\python.exe"
if not exist "%PY%" (
    echo ERROR: Python virtual environment not found at "%ROOT%\.venv"
    pause
    exit /b 1
)
cd /d "%ROOT%"
"%PY%" main.py
endlocal
