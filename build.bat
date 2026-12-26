@echo off
setlocal DisableDelayedExpansion
cd /d "%~dp0"
echo SHURAI - build a portable standalone Windows executable
echo This is for the developer, not required for normal launcher use.
call "packaging\bootstrap.bat"
if errorlevel 2 exit /b 0
if errorlevel 1 goto fail
call "packaging\build_app.bat"
if errorlevel 1 goto fail
echo.
echo Standalone built: dist\SHURAI.exe
echo It includes Python and dependencies. Copy that EXE to other x64 Windows PCs.
echo Ollama and a model are still optional separate downloads.
pause
exit /b 0
:fail
echo Build or smoke test failed. Read the messages above.
pause
exit /b 1
