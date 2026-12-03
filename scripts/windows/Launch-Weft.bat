@echo off
setlocal
chcp 65001 >nul
set "PYTHONIOENCODING=utf-8"
title Weft · Loom Fabric Harness
set "PROJECT_ROOT=%~dp0"
cd /d "%PROJECT_ROOT%"

where weft >nul 2>nul
if errorlevel 1 (
    echo.
    echo   Weft is not on PATH.
    echo   Launch it directly with:  "%PROJECT_ROOT%bin\weft.cmd"
    echo.
    pause
    exit /b 1
)

echo.
echo   Weft 1.0.0 - Loom Fabric Harness
echo   workspace: %CD%
echo   /help for commands, /exit to leave.
echo.
weft %*
set "RC=%ERRORLEVEL%"
if not "%RC%"=="0" pause
exit /b %RC%
