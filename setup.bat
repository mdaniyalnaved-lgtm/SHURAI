@echo off
setlocal
cd /d "%~dp0"
echo SHURAI setup - Python 3.12 or 3.13 (64-bit)
if exist ".venv\Scripts\python.exe" goto install
where py >nul 2>nul
if errorlevel 1 goto fallback
py -3.13 -c "import tkinter" >nul 2>nul
if not errorlevel 1 (
  py -3.13 -m venv ".venv"
  if errorlevel 1 goto fail
  goto install
)
py -3.12 -c "import tkinter" >nul 2>nul
if not errorlevel 1 (
  py -3.12 -m venv ".venv"
  if errorlevel 1 goto fail
  goto install
)
:fallback
where python >nul 2>nul
if errorlevel 1 goto runtime_missing
python -c "import sys, tkinter; sys.exit(0 if sys.version_info[:2] in [(3,12),(3,13)] else 1)" >nul 2>nul
if errorlevel 1 goto runtime_missing
python -m venv ".venv"
if errorlevel 1 goto fail
:install
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m shurai --doctor
if errorlevel 1 goto fail
echo.
echo Setup finished. Run start.bat.
pause
exit /b 0
:runtime_missing
echo Install Python 3.12 or 3.13 from python.org with Tcl/Tk.
pause
exit /b 1
:fail
echo Setup failed. Check the error above and docs\INSTALLATION.md.
pause
exit /b 1
