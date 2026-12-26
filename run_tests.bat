@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
call "packaging\bootstrap.bat"
if errorlevel 2 exit /b 0
if errorlevel 1 goto fail
"%SHURAI_VENV%\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 goto fail
pause
exit /b 0
:fail
echo Tests or setup failed.
pause
exit /b 1
