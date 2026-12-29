# Changelog
## 0.2.4
- Default general sorting now uses individual extension folders and conservatively groups recognized projects in one exact approved plan.
- Migrate eligible direct files from old broad categories, preserve nested trees and report skipped files.
- Fix long mixed organization requests and short follow-ups routing to the project-only tool or model. Keep legacy categories available.
- Add 8 sorting regressions and a frozen GUI format-specific move/undo smoke check.

## 0.2.3
- Deep release audit: SHA-256 file move verification, all-move preflight and interrupted-journal reconciliation; preserve legacy journals and no-overwrite safeguards.
- Harden canonical paths, invalid filesystem entries, scope identity after approval, named Downloads boundaries and bounded scans.
- Unified authoritative local/cloud tool receipts, full batch prevalidation, one mutation per model turn, bounded corrections, no receipt reuse as chat history, session-only verified path follow-up.
- Fix Excel used-row count and malformed CSV handling, scrollable settings, STOP during screen capture delay.
- Add 25 adversarial regressions; frozen executable initializes all seven GUI pages and tests approval/denial, modes, grouping/undo, generated documents, spreadsheet analysis, reminders and memory. Real default Qwen3-VL CPU probe is a release gate.

## 0.2.2
- Verified folder creation, top-level listing, File Explorer alias, Downloads resolution, and logged natural-language commands without requiring a model.
- Ollama tool decisions are buffered and non-streaming; exact-schema correction is bounded, denials are terminal, and actual tool results replace unverified model success claims.
- Preview and group recognized project folders/archives by versioned base name under Projects; never split directories, overwrite or move protected subtrees; journal unchanged moves for undo.
- Regression tests cover false claims, path handling, modes, collisions, approval, modified projects and undo. Windows frozen-app smoke test also runs real synthetic folder operations.

## 0.2.1
- Add a native Windows x64 launcher for one-click setup and launch. First-run setup is consent-based, supports Python 3.12/3.13, and offers official Python through WinGet if required.
- Add single-file PyInstaller build and a Windows GitHub Actions workflow with tests and a frozen Tkinter smoke check.
- Native launcher PE format/imports validated on Linux; Windows runtime, standalone build, and model download still require Windows verification. All 83 automated tests pass (81 existing plus 2 packaging checks).

## 0.2.0 — free local AI
- Default to Ollama with fixed local model choices, including multimodal Qwen3-VL. No API key, no cloud quota and no paid fallback.
- Local native chat adapter handles streaming, tool calling, tool result history and vision; existing approvals and limits retained.
- Explicit provider choices, local connection test and model pull script. Existing v0.1.x settings migrate to the local provider.
- 81 automated tests pass; real Ollama GPU/model and Windows UI verification pending.

## 0.1.1
- Resolve explicit Downloads folder commands locally; find PDFs grouped by containing folders, open Explorer, and scan duplicates with exact approvals.
- Add detailed redacted HTTP/streaming/failed-response diagnostics, standalone connection test, and non-streaming setting.
- Add Downloads button to settings; setup reuses existing environment or tries Python 3.13/3.12.
- 61 automated tests pass (15 new regressions). Windows launch/known-folder API and real API verification pending.

## 0.1.0
Initial scoped desktop assistant source release: Tk interface, approval broker, offline local tools, OpenAI streaming and function calling, documents, dataset inspection, local workflows and reminders, memory and task journal, screenshot consent and Windows speech adapters. Linux automated coverage; Windows and live API verification pending.
