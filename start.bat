@echo off
setlocal
cd /d "%~dp0"
call run_shurai.bat
exit /b %errorlevel%
