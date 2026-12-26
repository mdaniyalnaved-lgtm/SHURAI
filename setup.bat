@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
call "packaging\bootstrap.bat"
if errorlevel 2 exit /b 0
if errorlevel 1 goto fail
echo Setup finished. Double-click SHURAI.exe to launch.
pause
exit /b 0
:fail
echo Setup failed. Check the error above and docs\INSTALLATION.md.
pause
exit /b 1
