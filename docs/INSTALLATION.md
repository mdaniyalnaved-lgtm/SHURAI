# Installation and first run
## Windows 11
- Install official CPython 3.12 or 3.13 (64-bit). Ensure Tcl/Tk and the py launcher are installed.
- Extract the source archive. Open the extracted SHURAI folder. Run setup.bat, then start.bat. Internet is required during package installation.
- Setup installs in .venv; no administrator privileges or system-wide Python packages.
- For manual use from a command prompt in the folder:
  ```bat
  py -3.12 -m venv .venv
  .venv\Scripts\python.exe -m pip install -r requirements.txt
  .venv\Scripts\python.exe -m shurai --doctor
  .venv\Scripts\python.exe -m shurai
  ```
- The setup script now tries Python 3.13 then 3.12 for a new environment; an existing environment is reused. Windows wheel and clean installation verification are pending. The full dependency suite was tested on Python 3.12; Python 3.13 source compilation only. Package pins reflect the Linux development environment; keyring dependency is Windows-specific. Do not blindly relax all pins.
- You can create a normal Windows shortcut to start.bat by right-clicking it > Show more options > Send to > Desktop (create shortcut). No automatic startup is configured.
- Optional: run build.bat to attempt a folder-based PyInstaller build. Launch dist\SHURAI\SHURAI.exe; retain accompanying files. This recipe has not been Windows-tested.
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
