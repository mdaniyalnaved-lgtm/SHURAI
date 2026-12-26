@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
title SHURAI - starting
if not exist "shurai\ui.py" goto missing
call "packaging\bootstrap.bat"
if errorlevel 2 exit /b 0
if errorlevel 1 goto fail
start "" "%SHURAI_VENV%\Scripts\pythonw.exe" "%~dp0launch_shurai.py"
if errorlevel 1 goto fail
exit /b 0
:missing
echo Extract the complete SHURAI ZIP before starting.
goto fail
:fail
echo.
echo SHURAI could not start. Check the messages above and docs\INSTALLATION.md.
pause
exit /b 1
