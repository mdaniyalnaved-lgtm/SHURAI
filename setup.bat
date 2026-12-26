@echo off
setlocal
cd /d "%~dp0"
echo SHURAI setup - Python 3.12 recommended (64-bit)
where py >nul 2>nul
if errorlevel 1 (
  echo Install Python 3.12 from python.org with the Python launcher and Tcl/Tk.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv ".venv"
  if errorlevel 1 goto fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m shurai --doctor
if errorlevel 1 goto fail
echo.
echo Setup finished. Run start.bat.
pause
exit /b 0
:fail
echo Setup failed. Check the error above and docs\INSTALLATION.md.
pause
exit /b 1
