@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run setup.bat first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m pip install pyinstaller==6.12.0
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onedir --windowed --name SHURAI --collect-submodules keyring --collect-all docx --collect-all pptx --collect-all openpyxl --collect-all reportlab --collect-all pypdf launch_shurai.py
if errorlevel 1 goto fail
echo Build created at dist\SHURAI\SHURAI.exe. Keep the whole directory. Test it on Windows.
pause
exit /b 0
:fail
echo Packaging failed. Use start.bat or inspect the error above.
pause
exit /b 1
