@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   Offline Regional Voice ^& Text AI - 1-Click Update
echo ==================================================

where git >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Git is not installed. Please install Git from https://git-scm.com/downloads
    pause
    exit /b 1
)

echo [1/3] Pulling latest updates from GitHub...
git pull --ff-only
if errorlevel 1 (
    echo [ERROR] Could not pull automatically. Close any running server window or check your internet connection.
    pause
    exit /b 1
)

echo [2/3] Checking Python dependencies...
python -m pip install -q -r backend\requirements.txt

echo [3/3] Update complete! Starting app...
call "%~dp0start_offline_ai.bat"
