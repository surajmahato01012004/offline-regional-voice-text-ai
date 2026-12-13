@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   Offline Regional Voice ^& Text AI - Phone Demo Tunnel
echo ============================================================

if not exist "tools\cloudflared.exe" (
    echo [ERROR] tools\cloudflared.exe not found.
    pause
    exit /b 1
)

REM Ensure Ollama & local server are running
set "OLLAMA_EXE="
if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
    set "OLLAMA_EXE=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
) else (
    where ollama >nul 2>&1 && set "OLLAMA_EXE=ollama"
)
if defined OLLAMA_EXE start "" /B "%OLLAMA_EXE%" serve >nul 2>&1

start "Offline Regional AI Server" cmd /k "cd /d "%~dp0backend" && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
timeout /t 3 /nobreak >nul

echo.
echo Creating live HTTPS demo link (copy the https://...trycloudflare.com URL below and send on WhatsApp):
echo Keep BOTH windows open while your friends are testing!
echo.
"%~dp0tools\cloudflared.exe" tunnel --protocol http2 --url http://127.0.0.1:8000
pause
