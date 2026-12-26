@echo off
rem Runs only after a compatible venv has been selected.
"%SHURAI_VENV%\Scripts\python.exe" -m pip install -r requirements-build.txt
if errorlevel 1 exit /b 1
"%SHURAI_VENV%\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 exit /b 1
"%SHURAI_VENV%\Scripts\python.exe" -m PyInstaller --noconfirm --clean --onefile --windowed --noupx --name SHURAI --collect-submodules keyring --collect-all docx --collect-all pptx --collect-all openpyxl --collect-all reportlab --collect-all pypdf launch_shurai.py
if errorlevel 1 exit /b 1
start "" /wait "dist\SHURAI.exe" --self-test
if errorlevel 1 (
  echo Frozen-app self-test failed.
  exit /b 1
)
exit /b 0
