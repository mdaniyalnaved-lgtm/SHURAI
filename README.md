# SHURAI
### Personal desktop intelligence · v0.2.0

SHURAI is a Windows-first desktop assistant that combines free on-device Ollama natural-language reasoning with a local, approval-gated tool engine. It can run without an API key or cloud usage fee. OpenAI remains an explicit optional provider. This is a working source release, not a finished implementation of all 56 specification sections.

## Update from v0.1.x
See [UPDATE.md](UPDATE.md). Existing virtual environments and saved data can be reused.

## Start here (Windows 11)
1. Install 64-bit **Python 3.12 or 3.13** from https://www.python.org/downloads/ (include Tcl/Tk and the Python launcher).
2. Extract this entire ZIP to a normal folder, e.g. Documents\SHURAI. Do not start the app inside the ZIP.
3. Double-click **setup.bat** to create a virtual environment and install the dependencies. The environment check runs at the end.
4. Double-click **start.bat**.
5. Install/open [Ollama](https://ollama.com/download/windows), run `setup_local_ai.bat` or `ollama pull qwen3-vl:4b-instruct`, then choose provider ollama and that model in Settings. Choose a small test folder you own, and save.
6. Try `system status`, then `find files about recursion` or `preview organization`. Start with copies of files. Type `test local AI`, then send a normal question in Assist or Offline mode.

The app does not require administrator access. Local models have no per-request API fees; the one-time model download needs internet and inference uses your own hardware. See [LOCAL_AI.md](docs/LOCAL_AI.md). OpenAI remains optional, separately billed and never selected automatically.

## What works in the current source
- Native dark desktop interface with streamed assistant output, animated status orb, task journal, secure settings, telemetry, reminders, workflow editor and preference dashboard.
- Ollama native local API: no key, local text/vision models, streamed and non-streamed replies, approved tool calls and no paid fallback.
- Optional OpenAI Responses API: selected supported models, typed local functions, streaming SSE, request budgets, time limits, explicit cancellation, limited conversation context.
- Local commands: system status, top memory consumers, search, recent files, duplicate detection, organization preview/move/undo, app launching by safe aliases, reminders and saved preferences.
- Creates TXT, Markdown, JSON, CSV, DOCX, XLSX, PPTX, PDF and common source text files with approval, no overwrites; can read supported document formats and compute descriptive dataset statistics.
- Screenshot review/crop and optional on-device vision (or cloud only by explicit provider choice) on review and approval; local Windows dictation and speech synthesis, not continuous wake-word or cloud voice.
- Optional isolated web research (OpenAI hosted search, not logged-in browser automation), source URLs extracted from API citations.
- Local SQLite task state and action journal, preference add/edit/delete/export, workflow save/replay, reminders displayed while the app is open.

## Try these
| Request | What happens |
|---|---|
| `open downloads folder` | Opens the Windows Downloads directory after local approval; no API |
| `list PDFs in downloads` | Lists PDF filenames and containing folders after local approval |
| `find duplicates in downloads` | Locally detects duplicate files in that folder |
| `test API` | Minimal non-streaming test of the selected provider |
| `system status` | Local CPU, RAM, disk, battery and available NVIDIA stats |
| `find files about recursion` | Bounded filename/text scan of the chosen folder |
| `find duplicates` | SHA-256 groups, no deletion |
| `preview organization` | Shows eligible top-level moves |
| `organize folder` | Shows the exact move plan; approves once, records undo |
| `undo <journal ID>` | Restores unchanged moved files, if original paths are free |
| `open vs code` | Starts a known installed VS Code executable |
| `remind me in 10 minutes to revise` | Persistent local reminder |
| `remember I prefer Python` | Stores explicit non-sensitive preference |
| `analyze dataset marks.csv` | Numeric statistics, missing values and schema |
| `read document chapter.pdf` | Local supported text extraction |
| `Create a spreadsheet called assignments.xlsx with course, assignment and due date` | Cloud proposes a file; review exact content before saving |
| `Compare three budget laptops` + Research | Sends only this query to hosted research and returns cited URLs |

Use the **Screen** button to capture and review a screenshot or crop before uploading. Use **Mic** to dictate locally into the input box, then review and send. Use **Workflows** for a saved bounded set of steps. Use STOP or Ctrl+Esc while SHURAI has focus to cancel the current task. Already completed actions are not automatically undone.

## Test and build
`run_tests.bat` runs the unittest suite. `build.bat` is a Windows-only optional PyInstaller recipe, not a delivered executable or verified installer. See [installation](docs/INSTALLATION.md), [architecture](docs/ARCHITECTURE.md), [security](docs/SECURITY.md), [troubleshooting](docs/TROUBLESHOOTING.md), [requirements matrix](REQUIREMENTS_MATRIX.md), and [actual test report](TEST_REPORT.md).

## Release boundaries
All automated tests were run on Linux; Windows integrations and GUI behavior still need manual smoke testing. Ollama and OpenAI API calls were tested using mocked HTTP, not a live model or live key. The application deliberately does not perform unrestricted computer control, shell execution, password extraction, account automation, arbitrary downloads, background surveillance, or security/parental-control bypass. This is a bounded productivity assistant, not an OS sandbox or production security guarantee.
