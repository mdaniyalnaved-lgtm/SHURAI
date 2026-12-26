@echo off
rem Called from SHURAI root. Reuse valid environments; never delete existing ones.
set "SHURAI_VENV=.venv"
call :check
if not errorlevel 1 exit /b 0
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import sys,struct,tkinter;sys.exit(0 if sys.version_info[:2] in ((3,12),(3,13)) and struct.calcsize('P')==8 else 1)" >nul 2>nul
  if errorlevel 1 set "SHURAI_VENV=.venv-shurai"
)
call :check
if not errorlevel 1 exit /b 0
echo.
echo SHURAI needs a one-time setup. It uses a private Python environment in this folder.
echo Package installation needs internet; there are no API charges.
choice /C YN /N /M "Set up SHURAI now? [Y/N] "
if errorlevel 2 exit /b 2
if exist "%SHURAI_VENV%\Scripts\python.exe" (
  "%SHURAI_VENV%\Scripts\python.exe" -c "import sys,struct,tkinter;sys.exit(0 if sys.version_info[:2] in ((3,12),(3,13)) and struct.calcsize('P')==8 else 1)" >nul 2>nul
  if not errorlevel 1 goto packages
  echo Existing %SHURAI_VENV% is not compatible. Rename it before retrying.
  exit /b 1
)
call :findpython
if defined SHURAI_PYTHON goto create
echo.
echo Python 3.12 or 3.13 x64 with Tcl/Tk was not found.
where winget >nul 2>nul
if errorlevel 1 goto missing
echo Windows Package Manager can install the official Python 3.13 package for your account.
choice /C YN /N /M "Install Python 3.13 using WinGet? [Y/N] "
if errorlevel 2 exit /b 2
winget install --id Python.Python.3.13 --exact --source winget --scope user --architecture x64
if errorlevel 1 goto missing
call :findpython
if not defined SHURAI_PYTHON goto missing
:create
%SHURAI_PYTHON% -m venv "%SHURAI_VENV%"
if errorlevel 1 exit /b 1
:packages
"%SHURAI_VENV%\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 exit /b 1
"%SHURAI_VENV%\Scripts\python.exe" -m pip check
if errorlevel 1 exit /b 1
"%SHURAI_VENV%\Scripts\python.exe" -m shurai --doctor
if errorlevel 1 exit /b 1
call :check
exit /b %errorlevel%
:check
if not exist "%SHURAI_VENV%\Scripts\pythonw.exe" exit /b 1
"%SHURAI_VENV%\Scripts\python.exe" -c "import sys,struct,tkinter,httpx,psutil,PIL,docx,pptx,openpyxl,pypdf,reportlab;sys.exit(0 if sys.version_info[:2] in ((3,12),(3,13)) and struct.calcsize('P')==8 else 1)" >nul 2>nul
if errorlevel 1 exit /b 1
exit /b 0
:findpython
set "SHURAI_PYTHON="
if exist "%LOCALAPPDATA%\Programs\Python\Python313\python.exe" call :candidate "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
if defined SHURAI_PYTHON exit /b 0
if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" call :candidate "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
if defined SHURAI_PYTHON exit /b 0
if exist "%ProgramFiles%\Python313\python.exe" call :candidate "%ProgramFiles%\Python313\python.exe"
if defined SHURAI_PYTHON exit /b 0
if exist "%ProgramFiles%\Python312\python.exe" call :candidate "%ProgramFiles%\Python312\python.exe"
if defined SHURAI_PYTHON exit /b 0
where py >nul 2>nul
if errorlevel 1 goto pathpython
py -3.13 -c "import struct,tkinter;assert struct.calcsize('P')==8" >nul 2>nul
if not errorlevel 1 (
  set "SHURAI_PYTHON=py -3.13"
  exit /b 0
)
py -3.12 -c "import struct,tkinter;assert struct.calcsize('P')==8" >nul 2>nul
if not errorlevel 1 (
  set "SHURAI_PYTHON=py -3.12"
  exit /b 0
)
:pathpython
where python.exe >nul 2>nul
if errorlevel 1 exit /b 1
for /f "delims=" %%P in ('where python.exe 2^>nul ^| findstr /vi /c:"\\WindowsApps\\"') do if not defined SHURAI_PYTHON call :candidate "%%P"
if defined SHURAI_PYTHON exit /b 0
exit /b 1
:candidate
"%~1" -c "import sys,struct,tkinter;sys.exit(0 if sys.version_info[:2] in ((3,12),(3,13)) and struct.calcsize('P')==8 else 1)" >nul 2>nul
if not errorlevel 1 set SHURAI_PYTHON="%~1"
exit /b 0
:missing
echo Install official Python 3.13 x64 with Tcl/Tk from https://www.python.org/downloads/windows/ then reopen SHURAI.
echo If WinGet installed Python successfully, close and reopen this launcher.
exit /b 1
