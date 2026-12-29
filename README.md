<p align="center">
  <img src="docs/assets/banner.svg" alt="SHURAI — local-first desktop intelligence" width="100%">
</p>

# SHURAI

**Local-first desktop AI for Windows.** Python · Tkinter · Ollama · SQLite · MIT.

[Latest release](https://github.com/mdaniyalnaved-lgtm/SHURAI/releases/latest) ·
[All releases](https://github.com/mdaniyalnaved-lgtm/SHURAI/releases) ·
[Installation](docs/INSTALLATION.md) · [Security model](docs/SECURITY.md)


SHURAI is a Windows-first desktop assistant that combines free on-device Ollama natural-language reasoning with a local, approval-gated tool engine. It can run without an API key or cloud usage fee. OpenAI remains an explicit optional provider. This is a working source release, not a finished implementation of all 56 specification sections.

## Update from v0.1.x
See [UPDATE.md](UPDATE.md). Existing virtual environments and saved data can be reused.

## Start here (Windows 11, x64)

**Recommended:** Download the standalone `SHURAI-v0.2.4-Windows-x64.exe` from the [v0.2.4 release](https://github.com/mdaniyalnaved-lgtm/SHURAI/releases/tag/v0.2.4) after its Windows verification job succeeds. No separate Python installation is needed. Ollama and a model are separate, optional installs.

### Source ZIP alternative

1. Extract the whole ZIP into a folder such as Documents\SHURAI.
2. Double-click **SHURAI.exe**. This is a small native Windows launcher, not the standalone frozen application. Keep the files together.
3. On first launch, approve the private environment setup if prompted. The launcher reuses an installed Python 3.12/3.13; if none is detected it offers the official Python 3.13 install through WinGet. Internet is needed on first setup. Subsequent launches reuse the environment.
4. Local commands work without a model. For natural language, install/open [Ollama](https://ollama.com/download/windows), then run **setup_local_ai.bat** and approve the model download. In SHURAI Settings, select ollama and qwen3-vl:4b-instruct, choose a folder you own, and save.
5. Try `system status`, then `test local AI`.

If Windows cannot launch the unsigned launcher, use **run_shurai.bat** from the extracted folder instead. Do not disable Windows security protections. The launcher was cross-compiled and inspected on Linux; actual Windows launch and first-run setup have not yet been verified.

### For distributing a single standalone file

On a Windows development PC, double-click **build.bat**. It installs the builder, runs the test suite, freezes the application, and checks the frozen app. The intended output is **dist\SHURAI.exe**, which includes the Python runtime and app dependencies. That is the file to share with users if you want no Python installation or source folder. A GitHub Actions workflow is also provided for Windows builds. Release assets are published only after the Windows regression suite and frozen-app smoke test pass.

The local model is a separate optional download (approximately 3.3 GB for the recommended model). There are no per-request API fees with local Ollama. See [LOCAL_AI.md](docs/LOCAL_AI.md). OpenAI remains optional, separately billed and never selected automatically.

## Architecture

![SHURAI desktop interface, reasoning, approval gate and tool engine architecture](docs/assets/architecture.svg)

SHURAI separates model reasoning from tool authority. Local file access and write operations are constrained by the selected workspace, tool registry, validation, and explicit approvals. The graphics above are original project branding and an architecture diagram, not screenshots of an executed Windows app.

## Releases

| Version | Highlights | Tests |
|---|---|---|
| [v0.2.4](https://github.com/mdaniyalnaved-lgtm/SHURAI/releases/tag/v0.2.4) | Exact-extension sorting, combined project grouping, safe legacy category migration | 132 Linux tests; Windows + live Ollama release gate |
| [v0.2.3](https://github.com/mdaniyalnaved-lgtm/SHURAI/releases/tag/v0.2.3) | Deep audit: verified cloud/local receipts, SHA-256 recovery, UI and workbook fixes | 124 Linux tests; Windows + live Ollama release gate |
| [v0.2.2](https://github.com/mdaniyalnaved-lgtm/SHURAI/releases/tag/v0.2.2) | Verified local tool decisions, project grouping, preview/undo | 99 automated (Linux); Windows release gate |
| [v0.2.1](https://github.com/mdaniyalnaved-lgtm/SHURAI/releases/tag/v0.2.1) | Windows launcher, standalone build recipe, Windows build workflow | 83 automated (Linux) |
| [v0.2.0](https://github.com/mdaniyalnaved-lgtm/SHURAI/releases/tag/v0.2.0) | Free local Ollama API, local text and vision, explicit provider selection | 81 automated (Linux) |
| [v0.1.1](https://github.com/mdaniyalnaved-lgtm/SHURAI/releases/tag/v0.1.1) | Downloads commands and PDF search; API diagnostics | 61 automated (Linux) |
| [v0.1.0](https://github.com/mdaniyalnaved-lgtm/SHURAI/releases/tag/v0.1.0) | First working scoped desktop assistant source release | 46 automated (Linux) |

The original ZIP packages are preserved as release archives. See [CHANGELOG.md](CHANGELOG.md) for changes and validation boundaries.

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
| `gime what is in my downloads folder` | Lists actual eligible entries in Windows Downloads after approval |
| `create a folder called Notes` | Creates one new folder in the selected scope; returns verified absolute path |
| `preview projects in downloads` | Preview matching projects and skipped items without moving anything |
| `group projects in downloads` | Select Downloads in Settings first; review exact approved moves; get undo ID |
| `preview downloads` | Preview type-by-type sorting and project grouping; no moves |
| `sort my downloads` | Sort into PDF, DOCX, PNG, MP4, ZIP, etc.; project versions together; one approved batch |
| `preview organization` | Preview the same format-specific plan in your selected folder |
| `sort them into folders` | Shows the exact move plan in your selected folder; approves once, records undo |
| `undo <journal ID>` | Restores unchanged moved files and project directories, if original paths are free |
| `open vs code` | Starts a known installed VS Code executable |
| `remind me in 10 minutes to revise` | Persistent local reminder |
| `remember I prefer Python` | Stores explicit non-sensitive preference |
| `analyze dataset marks.csv` | Numeric statistics, missing values and schema |
| `read document chapter.pdf` | Local supported text extraction |
| `Create a spreadsheet called assignments.xlsx with course, assignment and due date` | Cloud proposes a file; review exact content before saving |
| `Compare three budget laptops` + Research | Sends only this query to hosted research and returns cited URLs |

Use the **Screen** button to capture and review a screenshot or crop before uploading. Use **Mic** to dictate locally into the input box, then review and send. Use **Workflows** for a saved bounded set of steps. Use STOP or Ctrl+Esc while SHURAI has focus to cancel the current task. Already completed actions are not automatically undone.

## Sort Downloads by file extension (no model needed)

Select Downloads in Settings. Send `preview downloads` to see the proposed moves, or `sort my downloads` to preview and approve a single batch. For example:

```text
Downloads/
  PDF/report.pdf
  DOCX/assignment.docx
  XLSX/marks.xlsx
  PNG/screenshot.png
  MP4/recording.mp4
  ZIP/personal-archive.zip
  Projects/SHURAI/SHURAI-v0.2.1.zip
```

Each supported extension has its own uppercase directory (JPG and JPEG remain separate). Recognized versioned project archives and safe project trees go under Projects instead. Direct matching files in older Documents, Images, Media, Archives, Code and PDFs folders can be migrated; nested folders and already sorted folders stay intact. Ambiguous project-like legacy directories are not dismantled. Up to 40 moves per approved batch; repeat for remaining eligible files. Protected, linked, unknown, oversized and conflicting entries stay untouched. No deletion or overwrite; undo restores verified unchanged entries. Legacy broad categories remain available through `sort files into categories` and existing saved workflows.

## Project grouping and verification

Projects are identified conservatively using version suffixes plus recognizable markers for directories, and versioned archive filenames. Original project names and directory structures are retained, e.g. `Projects/FalconFitness/FalconFitness-v1.1.0`. An extracted wrapper one level deep is supported. Unrecognized, protected, linked, oversized or occupied entries are left unchanged. The scan checks at most 40 candidates, each directory at most 2,500 entries; new plans cap verification at 128 MiB per item and 256 MiB total. Preview is read-only; grouping requires approval of the exact plan. Undo refuses changed items or occupied original paths and leaves empty category folders in place. Existing scope and mode restrictions still apply; Downloads writes require Downloads selected in Settings.

Both Ollama and optional cloud tool turns use completed responses, not streamed promises. One mutation per model turn; read-only summaries may use a separate tool-disabled interpretation. Invalid schema proposals get at most one correction; rejected or failed operations are never retried automatically. Verified execution results are displayed directly. Unsupported action requests that produce no tool call are reported as unexecuted.

## v0.2.3 hardening

New move journals include SHA-256 content identity for files and directory trees. All moves are preflight-checked before mutation. Interrupted journals can recover verified, unambiguous completed moves on explicit undo only; legacy v0.2.2 file journals remain compatible with their original metadata-only fingerprints. Never overwrite or automatically resume interrupted tasks. Tool receipts do not enter subsequent model chat history; the last verified creation location stays in the current UI session. The Excel analyzer respects actual worksheet row count, and settings scroll at smaller window sizes.

## Test and build
`run_tests.bat` runs the unittest suite. `build.bat` is a Windows-only standalone PyInstaller builder. The included native launcher is not a frozen application. See [packaging](docs/PACKAGING.md). See [installation](docs/INSTALLATION.md), [architecture](docs/ARCHITECTURE.md), [security](docs/SECURITY.md), [troubleshooting](docs/TROUBLESHOOTING.md), [requirements matrix](REQUIREMENTS_MATRIX.md), and [actual test report](TEST_REPORT.md).

## Release boundaries
The source suite is verified on Linux. Windows release publication is gated on the Windows suite, full frozen-app GUI smoke test, and real default Qwen3-VL model probe on a Linux CPU runner. See the release Actions run for actual results. Physical microphone/audio, real user desktop capture, Windows GPU inference and live paid OpenAI requests still require user-environment testing. The application deliberately does not perform unrestricted computer control, shell execution, password extraction, account automation, arbitrary downloads, background surveillance, or security/parental-control bypass. This is a bounded productivity assistant, not an OS sandbox or production security guarantee.
