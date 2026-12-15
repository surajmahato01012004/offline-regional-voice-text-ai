@echo off
setlocal
cd /d "%~dp0"

echo ============================================================
echo   Offline Regional Voice ^& Text AI - Phone Demo Tunnel
echo ============================================================

set "CF_BIN="
if exist "tools\cloudflared.exe" (
    set "CF_BIN=%~dp0tools\cloudflared.exe"
) else (
    where cloudflared >nul 2>&1 && for /f "delims=" %%I in ('where cloudflared') do set "CF_BIN=%%I"
)

if not defined CF_BIN (
    echo [0/2] cloudflared.exe not found locally — downloading once (~38 MB)...
    if not exist "tools" mkdir "tools"
    curl.exe -L --progress-bar "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe" -o "tools\cloudflared.exe"
    if exist "tools\cloudflared.exe" set "CF_BIN=%~dp0tools\cloudflared.exe"
)

if not defined CF_BIN (
    echo [ERROR] Could not find or download cloudflared.exe. Check your internet connection once and retry.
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
echo NOTE: Highlight the link with your mouse and press Enter to copy (do NOT press Ctrl+C).
echo.
"%CF_BIN%" tunnel --protocol http2 --url http://127.0.0.1:8000
pause