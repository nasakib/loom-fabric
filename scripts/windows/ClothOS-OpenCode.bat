@echo off
setlocal

set "LOOM_DIR=C:\Users\natsa\Documents\loom-fabric"
set "PYTHONHOME="
set "PYTHONPATH="
set "VIRTUAL_ENV="
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"

cd /d "%LOOM_DIR%"

if exist "%LOOM_DIR%\.venv\Scripts\python.exe" (
    "%LOOM_DIR%\.venv\Scripts\python.exe" -m loom.clothos.opencode_bridge %*
) else (
    python -m loom.clothos.opencode_bridge %*
)

exit /b %ERRORLEVEL%
