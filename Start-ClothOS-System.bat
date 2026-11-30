@echo off
rem Compatibility wrapper: the canonical entry point is start.bat.
call "%~dp0start.bat" %*
exit /b %ERRORLEVEL%
