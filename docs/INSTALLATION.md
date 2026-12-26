# Installation and first run
## Windows 11 (x64)
- Extract the complete ZIP. Double-click SHURAI.exe. It launches the included setup/start script using the Windows shell.
- The first launch uses an existing compatible Python environment if possible. Otherwise, it asks permission to set up dependencies. If Python 3.12 or 3.13 x64 is absent, it explicitly offers to install official Python 3.13 through WinGet; you can decline. WinGet may ask for additional confirmation.
- Install packages into the local .venv folder (or .venv-shurai when an older environment is incompatible). A working environment is reused. The launcher does not delete an old environment, modify application data, activate an API key, or automatically download any AI model.
- For manual setup, run setup.bat, then run_shurai.bat. No admin access is requested by SHURAI. If Python installation is blocked on your device, use the normal supported installation process rather than circumventing device restrictions.
- The native launcher is unsigned and has not been run on Windows here. If Windows blocks the executable, keep its protections enabled; use the readable run_shurai.bat alternative or build the app from source on Windows.
- To make a single portable executable, run build.bat **on Windows**. The intended artifact is dist\SHURAI.exe. The top-level SHURAI.exe is only the setup/start launcher and is not the portable frozen application. See [PACKAGING.md](PACKAGING.md).
## Recommended free local AI setup
See [LOCAL_AI.md](LOCAL_AI.md). Install and open Ollama, run `ollama pull qwen3-vl:4b-instruct`, select ollama in Settings, save and type `test local AI`. No OpenAI API key is needed.

## Optional paid cloud setup
- Open Settings, choose a model, monthly estimate limit and specific folder. Use a folder containing copies for the initial test.
- Enter a valid API key from your authorized OpenAI API project. The app does not require a key for offline tools. Do not share API keys or insert them in chat/history.
- Select "Save to Windows Credential Manager" only if desired. Otherwise key remains in memory until you exit. An externally set OPENAI_API_KEY is read at startup; remove it externally if you do not want it reused.
- Send a harmless test question (e.g. "What is a Python list?") to validate connectivity; this is a billed API request.
- Try System telemetry, a preview, and then an approved move on sample files; verify undo. Try Mic and Test speaker; local Windows speech engine must be installed.
## Modes
Assist: ordinary approved tools and cloud reasoning. Conversation: no tools. Observe: read-only approved tools. Plan: previews/read-only, no writes. Offline: local Ollama reasoning if selected, or deterministic commands; cloud reasoning is blocked. Web research requires explicit OpenAI selection and connectivity; screen analysis supports local vision or an explicitly chosen cloud model, with review.
## Data, backup, uninstall
Data directory: %LOCALAPPDATA%\SHURAI (Linux fallback ~/.local/share/SHURAI). Close SHURAI before copying settings.json and shurai.sqlite3 for a local backup; no automatic restore. The database contains preferences, reminders, workflow data, task metadata and move journals. Export preferences from Memory.
To uninstall: forget the saved API key via Settings, close the app, then remove the extracted folder and optionally %LOCALAPPDATA%\SHURAI. Removing the latter destroys undo journals and saved data. Generated files elsewhere are not removed. Remove any desktop shortcut separately.
