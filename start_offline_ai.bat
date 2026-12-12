@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   Offline Regional Voice ^& Text AI - Launcher
echo ==================================================

REM Start Ollama in background if available
set "OLLAMA_EXE="
if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
    set "OLLAMA_EXE=%LOCALAPPDATA%\Programs\Ollama\ollama.exe"
) else (
    where ollama >nul 2>&1 && set "OLLAMA_EXE=ollama"
)

if defined OLLAMA_EXE (
    echo [1/3] Ensuring Ollama local AI engine is running...
    start "" /B "%OLLAMA_EXE%" serve >nul 2>&1
    timeout /t 2 /nobreak >nul
) else (
    echo [1/3] Ollama not found - running in Fast Saved-Card mode or install Ollama + gemma3:4b.
)

echo [2/3] Starting local app server on http://127.0.0.1:8000 ...
start "Offline Regional AI Server" cmd /k "cd /d "%~dp0backend" && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000"

timeout /t 3 /nobreak >nul
echo [3/3] Opening browser at http://127.0.0.1:8000 ...
start "" "http://127.0.0.1:8000"
echo Done! Keep the server window open while testing.
pause
