@echo off
setlocal
echo SHURAI - Free local AI
echo Install Ollama from https://ollama.com/download/windows first, then open the app.
where ollama >nul 2>nul
if errorlevel 1 (
  echo Ollama is not available in this terminal. Install it, open it, then reopen this script.
  pause
  exit /b 1
)
echo This will download the local Qwen3-VL 4B model, approximately 3.3 GB.
echo No API key or paid cloud subscription is required.
choice /C YN /M "Download the recommended model now"
if errorlevel 2 exit /b 0
ollama pull qwen3-vl:4b-instruct
if errorlevel 1 (
  echo Could not download the model. Ensure Ollama is running and your internet connection is available.
  pause
  exit /b 1
)
echo Ready. Open SHURAI, select ollama and qwen3-vl:4b-instruct in Settings, save, then type test local AI.
pause
