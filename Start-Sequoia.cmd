@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
    python -m venv .venv || goto fail
)
if not exist .venv\sequoia-ready (
    .venv\Scripts\python.exe -m pip install -r backend\requirements.txt || goto fail
    echo ready>.venv\sequoia-ready
)
if not exist frontend\dist\index.html (
    pushd frontend
    call npm ci || goto fail
    call npm run build || goto fail
    popd
)
echo Open http://127.0.0.1:8765 after application startup completes.
.venv\Scripts\python.exe scripts\start.py || goto fail
exit /b 0
:fail
echo Setup or startup failed. Check the error above and README.md.
pause
exit /b 1
