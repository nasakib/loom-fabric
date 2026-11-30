@echo off
REM Canonical ClothOS launcher for Windows.
REM
REM Equivalent to `python -m loom.cli.main`. Use this from the Start menu or as
REM the entry-point for any external scheduler. Named exactly "clothos.bat" so
REM the canonical entry-point lives at scripts/entry_points/clothos.bat; the
REM 27+ legacy .bat files at the repository root are being deprecated in
REM favor of this single canonical launcher.

setlocal
set "LOOM_DIR=%~dp0..\..\"
set "PYTHONHOME="
set "PYTHONPATH=%LOOM_DIR%"
set "VIRTUAL_ENV="
set "PYTHONIOENCODING=utf-8"
set "PYTHONUTF8=1"
cd /d "%LOOM_DIR%"

if exist "%LOOM_DIR%\.venv\Scripts\python.exe" (
    "%LOOM_DIR%\.venv\Scripts\python.exe" -m loom.cli.main %*
) else (
    python -m loom.cli.main %*
)

exit /b %ERRORLEVEL%
