@echo off
setlocal

cd /d "%~dp0"

python --version >nul 2>&1
if errorlevel 1 (
    echo Python was not found. Install Python 3.10 or newer and try again.
    pause
    exit /b 1
)

echo Installing Python requirements...
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo Failed to install requirements.
    pause
    exit /b 1
)

echo Starting TinySysPanel PC Agent...
python main.py
if errorlevel 1 (
    echo TinySysPanel PC Agent exited with an error.
)

pause
