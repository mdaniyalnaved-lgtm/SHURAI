# Troubleshooting
- No Python launcher: install official Python 3.12 or 3.13 including Tcl/Tk; start with setup.bat. 
- Package installation fails: read the first pip error and ensure network access and 64-bit CPython. Use the dependency manifest to identify the exact version; Windows pins need validation.
- API says invalid or unauthorized: check the key and project access. Don't paste keys into messages. If a selected model is unavailable, select one available to your API project. HTTP 429 means rate or quota limit; don't retry repeatedly.
- Budget reached: app estimates include reservations for failed requests. Check actual provider usage and budget independently. Never delete the database to bypass a budget.
- No microphone/speech: Windows Settings > Privacy & security > Microphone; check access and speech language packs. Use the normal system settings; do not bypass restrictions. Dictation uses Windows System.Speech, not wake-word detection.
- No GPU stats: needs usable NVIDIA driver and nvidia-smi in an expected path. CPU and RAM still work.
- File rejected: select a narrower folder, use relative paths, avoid hidden/protected/linked paths. No force-override is provided.
- Partial folder organization: review Mission control and the local journal; verify what actually exists. Use Undo for a ready journal and unchanged files. For an interrupted journal, recover manually from copies; don't delete anything in doubt.
- UI does not start: run `python -m tkinter` in the virtual environment. On Linux this also requires a display. Windows-specific features are not supported on Linux.

## New in v0.1.1: Downloads and API diagnostics
- Explicit Downloads commands resolve the Windows known folder, require an approval for that folder/action, and execute locally even without a configured folder or API key. A configured workspace is still used for general file tools.
- `test API` uses a non-streaming request and no local tools or private history. If successful, but normal messages fail, uncheck **Stream replies** in Settings and save before retrying. Do not repeatedly retry quota/billing failures.
- Error responses now display a sanitized provider error code, parameter, message and optional request ID. A reported `model_not_found` is a model access issue; a quota or credit balance code points to API project billing/usage. Choose an available model or correct the relevant project configuration. Never share your key.
- Official API reference: https://developers.openai.com/api/reference/resources/responses/streaming-events and https://developers.openai.com/api/docs/guides/error-codes.
- The live underlying error from v0.1.0 is unknown because that release did not display the provider code.

## v0.2.0 local provider
If Ollama is not detected, install/open the Windows app. A missing model error includes the exact pull command. Use `test local AI`; select the 4B vision model for screen use. No paid fallback is performed. See LOCAL_AI.md.
