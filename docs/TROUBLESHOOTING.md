# Troubleshooting
- No Python launcher: install official Python 3.12 including Tcl/Tk; start with setup.bat. 
- Package installation fails: read the first pip error and ensure network access and 64-bit CPython. Use the dependency manifest to identify the exact version; Windows pins need validation.
- API says invalid or unauthorized: check the key and project access. Don't paste keys into messages. If a selected model is unavailable, select one available to your API project. HTTP 429 means rate or quota limit; don't retry repeatedly.
- Budget reached: app estimates include reservations for failed requests. Check actual provider usage and budget independently. Never delete the database to bypass a budget.
- No microphone/speech: Windows Settings > Privacy & security > Microphone; check access and speech language packs. Use the normal system settings; do not bypass restrictions. Dictation uses Windows System.Speech, not wake-word detection.
- No GPU stats: needs usable NVIDIA driver and nvidia-smi in an expected path. CPU and RAM still work.
- File rejected: select a narrower folder, use relative paths, avoid hidden/protected/linked paths. No force-override is provided.
- Partial folder organization: review Mission control and the local journal; verify what actually exists. Use Undo for a ready journal and unchanged files. For an interrupted journal, recover manually from copies; don't delete anything in doubt.
- UI does not start: run `python -m tkinter` in the virtual environment. On Linux this also requires a display. Windows-specific features are not supported on Linux.
