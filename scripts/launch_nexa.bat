@echo off
REM Nexa Compressor launcher — opens the app without a console window.
setlocal
set "ROOT=%~dp0.."
set "PYW=%ROOT%\.venv\Scripts\pythonw.exe"
if not exist "%PYW%" (
    echo ERROR: Python virtual environment not found at "%ROOT%\.venv"
    echo Run: python -m venv .venv  then  .venv\Scripts\pip install -r requirements.txt
    pause
    exit /b 1
)
start "" "%PYW%" "%ROOT%\main.py"
endlocal
