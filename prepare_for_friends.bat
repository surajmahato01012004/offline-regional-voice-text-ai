@echo off
setlocal
cd /d "%~dp0"

echo Cleaning personal test history and temporary voice clips before sharing...
if exist "backend\data\assistant.db" del /F /Q "backend\data\assistant.db"
if exist "backend\data\audio\*.wav" del /F /Q "backend\data\audio\*.wav"

echo Clean reset complete! You can now zip this folder and send it to your friends.
echo Tip: Keep "backend\models" if sharing offline on USB/Drive (~2.4 GB), or exclude it if friends will download models online.
pause
