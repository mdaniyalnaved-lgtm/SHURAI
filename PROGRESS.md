# Development log
- Started from supplied 56-section specification. Official Responses, function calling, model pricing and audio docs reviewed.
- Implemented typed registry, policy broker, scoped file tools, bounded SSE and local agent.
- Integrated native GUI, user review of screen region, fixed Windows speech adapters and allowlisted app launcher.
- Added dataset analysis, explicit JSON workflows, local reminders, settings, preference memory and audit records.
- Initial diagnostics test identified absence of battery sensor files on Linux; fixed graceful degradation.
- All 46 deterministic automated tests pass; no Windows display/device or live OpenAI validation available.
- Packaged source with Windows setup/start/test/build scripts. See REQUIREMENTS_MATRIX.md for outstanding backlog.

## v0.1.1
- Corrected local Downloads command routing, grouped PDF listing, exact named-folder access, API error diagnostics, and standalone non-streaming connection test.
- Setup accepts Python 3.13 or 3.12 and reuses the existing venv.
- All 61 regression/core tests passed on Linux; live OpenAI and real Windows folder launch still require target-side validation.

## v0.2.0
- Added local model adapter, default Ollama migration, vision and tool support, pricing isolation, install instructions.
- 81 tests pass on Linux (61 prior + 20 local regressions); live Ollama, GPU and Windows GUI verification pending.

## v0.2.1
- Built and statically inspected the native x64 Windows launcher with the available GNU toolchain on Linux, added first-run setup, and provided a self-contained Windows build workflow.
- 83 tests passed (81 existing plus 2 static packaging checks). No native Windows or Ollama environment available for execution; standalone executable has not been produced.

## v0.2.2
- 99 Linux automated tests pass; Windows verification and release publication gated on GitHub Actions.
- Local tool receipts and explicit folder/project actions replace unverified model claims.

## v0.2.3
- 124 Linux tests passed. Windows GUI and live default-model CPU probes gate release publication.
- Improved recovery, path identity, tool receipts, private history and spreadsheet handling.

## v0.2.4
- Format-specific sorting replaces broad categories for general organization, including mixed project requests and short follow-ups. Legacy category tools preserved.
- 132 Linux tests passed; Windows executable and live Ollama release gates retained.
