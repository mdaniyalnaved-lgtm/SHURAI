# Update to v0.2.1
Close SHURAI, extract the new ZIP and copy the files into the existing app folder if desired. Retain any compatible .venv and your application data. Double-click SHURAI.exe (or run_shurai.bat). The first run uses your existing environment when possible. The default reasoning provider remains free local Ollama; the model is not bundled. For a standalone build see docs/PACKAGING.md.

# Update from v0.1.x to v0.2.0
1. Close SHURAI.
2. Extract the new ZIP and copy the contents of its SHURAI folder over the existing project folder. Replace source files, but retain the existing .venv and application data.
3. Install Ollama for Windows from https://ollama.com/download/windows (or use your existing installation; update it if necessary). Open Ollama.
4. Run setup_local_ai.bat and approve the approximately 3.3 GB model download, or run `ollama pull qwen3-vl:4b-instruct` in PowerShell.
5. Run start.bat. No new Python packages are needed; setup.bat is only needed for a fresh installation or missing dependencies.
6. In Settings, select provider ollama and model qwen3-vl:4b-instruct, save, then type `test local AI`.
7. Existing pre-0.2 settings migrate to Ollama by default; your folder scope, reminders and memory remain intact. Stored OpenAI keys are not used when Ollama is selected. The optional Forget API key button removes the saved key.
8. Try natural language questions or approved desktop tools. Screen analysis works through the local vision model after explicit screenshot review. Live web research is unavailable in local mode; no automatic paid fallback exists.
