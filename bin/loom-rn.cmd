@echo off
for %%I in ("%~dp0..") do set "REPO=%%~fI"
call "%REPO%\scripts\windows\Launch-React-Native.bat"
