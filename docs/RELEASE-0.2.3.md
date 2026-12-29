## SHURAI v0.2.3 — Deep verification update

Download the standalone Windows x64 EXE. No separate Python installation. Ollama and its model remain separately installed and unchanged; local commands require neither. Existing settings and undo journals are preserved.

**Improvements**
- Hash-verified moves and explicit safe interrupted-journal recovery, preflight checks, bounded scans and no overwrite.
- Real verified execution receipts for both model providers, one mutation per model turn, precise Downloads scope, bounded retries and session-only verified path follow-up.
- Correct spreadsheet row counts, scrollable Settings, screen-capture cancellation and better long-running task behavior.

**Verification gates:** Linux source tests; Windows regression suite, PyInstaller freeze and all-page frozen GUI workflow smoke test; actual default Qwen3-VL CPU model tool and vision probe. SHA-256 checksums included. The Actions run is the source of actual test results. Existing metadata-only legacy file journals remain supported. Physical microphone/audio, user's RTX GPU, private Windows desktop and live paid OpenAI account were not tested. The executable is unsigned; do not disable Windows security protections.
