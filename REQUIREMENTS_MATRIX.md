# Specification coverage — v0.2.0
**V** = implemented, deterministic automated tests verified on Linux; **W** = implemented, Windows/live service or GUI verification pending; **P** = partial implementation with the remaining requirements deferred; **D** = deferred; **U** = intentionally unavailable. Broad specification sections may contain several independent requirements, so P indicates incomplete coverage rather than a passed acceptance test.

| Spec section | Status | Source, coverage, limitations |
|---|---|---|
| 1 Role/mission | P | Real application, not full production build |
| 2 Target environment | W | Python/Tk for Windows 11; CPU/RAM/GPU diagnostics; no adaptive workload tuning |
| 3 Core vision | P | Text, bounded tools, file/doc, research, voice/vision adapters; no full unrestricted desktop control |
| 4 Intelligence | P | provider.py, agent.py: SSE/non-streaming, diagnostic test, functions, models, cost, retry, vision; local adapter tested using mocked API; live API pending; explicit local Ollama or optional cloud; real model verification pending |
| 5 Agent | V/P | agent.py, tests: bounded calls, approvals, effects, progress; single worker, no complex planner |
| 6 Computer control | W/P | system.py fixed app and validated folder launching; no generic arbitrary input, window manipulation or setting changes |
| 7 Screen awareness | W/P | media.py, ui.py: desktop capture/crop/vision; active-window/OCR/redaction automation deferred |
| 8 Voice | W/P | media.py: local one-shot Windows dictation/synthesis, stop; no wake word, hands-free/realtime or device selectors |
| 9 Files | V/P | files.py: search, PDF listing and grouping, named Downloads, text read, recent, duplicates, preview/move/undo; no deletion/extraction/semantic indexing |
| 10 Browser | W/P | optional hosted web search/URLs, isolated research; no interactive or authenticated browser automation |
| 11 Development | P | source/readme text generation and file read, safe VS Code launch; no arbitrary shell/install/test execution |
| 12 Productivity | V | documents.py: generated formats tested for valid output; basic PDF Unicode and presentation design limitations |
| 13 Gaming | P | system telemetry; no game manipulation or specific game adapters |
| 14 Diagnostics | V/P | CPU/RAM/storage/battery/network/process; NVIDIA query Windows pending; no driver changes |
| 15 Memory | V/P | explicit SQLite CRUD/recall/export; conversation session only; no semantic embeddings |
| 16 Routines | V/P | reminders and manually invoked workflows; no passive watchers or background services |
| 17 Personality | W | system prompt/personality; live conversation quality pending |
| 18 UI | W/P | assistant/tasks/system/memory/workflows/reminders/settings; no tray/global hotkey |
| 19 Permissions | V/P | policy, registry, approvals, exact move checks; no OS sandbox, no level 3 high-impact actions |
| 20 Performance | P | one worker, bounded requests, compressed images, lazy document imports; benchmark only environment check |
| 21 Offline | V/P | deterministic local tools, reminders/workflows; voice launch pending Windows, local Ollama integration implemented with mocked tests |
| 22 Architecture | V/P | modular typed registry/validation, ext docs; no dynamic plugins |
| 23 Install | W/P | setup/start/test/build batch scripts; not a verified installer; Settings-based setup |
| 24 Development phases | P | core, adapters, GUI, tests implemented; full spec backlog remains |
| 25 Tests | V/P | automated suite, API fixtures, temp files, injection rejection; Windows/live API/GUI tests pending |
| 26 Documentation | V/P | bundled guides, setup, actual tests; no fabricated screenshot |
| 27 Deliverables | P | source ZIP, docs, test report and build recipe; no Windows executable |
| 28 Non-negotiables | P | honest status; no unverifiable success simulation, no claim of production readiness |
| 29 Success definition | P | usable scoped version subject to Windows smoke test; not full Jarvis |
| 30 Begin development | V | source, plan, decisions, progress and tests |
| 31 Mission control | P | stored task IDs/status/activity, one-at-a-time, cancel, interrupted marking; no concurrent/priority/dependency/resume |
| 32 Specialists | D | single deterministic agent/tool coordinator only |
| 33 Skill/workflow | P | typed editable JSON step list, manual bounded replay and approval; no recording or teach-by-demonstration |
| 34 Context companion | P | explicit screen crop; no global overlay/selected text/global hotkey |
| 35 Research lab | P | hosted search citations, isolated request; no persistent project/source manifest or dedicated lab |
| 36 Knowledge base | P | bounded filename/content scans and document extraction; no incremental/semantic index |
| 37 Study | P | reminders, search notes, prompt-generated quizzes/documents; no dedicated workspace or grade tracking |
| 38 Career | P | document drafting and source text generation; no official connector/application tracker |
| 39 Communication | D/U | no messaging/calendar OAuth or account actions |
| 40 Data studio | V/P | CSV/JSON/XLSX descriptive stats, missing values, validation; no chart/large chunk/reproducible script studio |
| 41 Creative | P | basic doc/presentation formats and screenshot crop; no creative media studio |
| 42 App adapters | W/P | fixed Notepad/Calculator/Explorer/Paint/VS Code paths; no generic interaction |
| 43 Workspaces | P | manually saved routines and app aliases; no layout restoration |
| 44 Clipboard/drag-drop | D | no silent clipboard or file injection |
| 45 Daily dashboard | P | task/reminder journal, no daily integration or quiet hours |
| 46 Proactive | P | local user-registered reminders only; no process/download watchers |
| 47 Accessibility | P | keyboard input/Tab, local speech; no high contrast/reduced motion/device picker yet |
| 48 Companion | U | no remote server |
| 49 Backup | P | preference export and documented manual local backup/uninstall; no migration/restore wizard |
| 50 Safety | V/P | default deny, schema/mode, approvals, path checks, bounded calls, no hidden persistence; not an OS sandbox |
| 51 Modes | V/P | Assist/Observe/Conversation/Plan/Offline; no distinct unattended Execute |
| 52 Cost/latency | P | model rate estimates, limits, request context, bounded loop; provider billing not guaranteed; no latency telemetry |
| 53 Stack | P | Tkinter, HTTPX, SQLite, psutil, Pillow, document packages, keyring, unittest, PyInstaller recipe; direct/tested deps pinned |
| 54 Release | P | actual test report, policy tests, mock API; clean Windows install, display/audio/scaling pending |
| 55 Scenarios | P | A recent search + launch; B scan/read; C research then XLSX; D verified preview/move/undo; E capture pending; F batch read/create via model; G manual reminders only; H stop; I editable workflow not recorded; J verified offline commands |
| 56 Delivery | V/P | reproducible source ZIP, docs/scripts, tests; Windows binary and extended backlog pending |

## Next checkpoints
1. Windows clean install; test credential vault, focus/resize, screenshot/crop, local dictation, speaker, app launches, and packaged app.
2. Validate real Responses calls with an authorized API key and check actual billing/usage.
3. Add OS-specific accessibility APIs scoped to user-selected applications, richer local indexing, structured journaling, workflow visual editor, timer expiry and data migration.
4. Expand document quality, research traceability, local GPU options and diagnostics; independently review security.
