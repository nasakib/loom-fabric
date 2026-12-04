@echo off
setlocal
rem Canonical one-click launcher. Pass PowerShell switches through, e.g.
rem   start.bat -Restart -NoBrowser
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0scripts\windows\Start-ClothOS-System.ps1" %*
exit /b %ERRORLEVEL%
