@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   Push Latest Changes to GitHub
echo ==================================================

if exist "frontend\node_modules" (
    echo [1/3] Building frontend bundle...
    pushd frontend
    call npm run build
    popd
)

echo [2/3] Staging and committing changes...
git add -A
git diff --cached --quiet
if errorlevel 1 (
    set /p COMMIT_MSG="Enter short update note (default: Update app): "
    if "%COMMIT_MSG%"=="" set "COMMIT_MSG=Update app"
    git commit -m "%COMMIT_MSG%"
) else (
    echo No new code changes to commit.
)

echo [3/3] Pushing to GitHub...
git push -u origin main
if errorlevel 1 (
    echo [TIP] If this is your first push, create a repo on GitHub and run:
    echo       git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
)
pause
