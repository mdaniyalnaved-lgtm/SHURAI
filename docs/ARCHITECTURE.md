# Architecture
```
Native Tk desktop (main thread)
  ├─ explicit local approvals / STOP / scope and settings
  ├─ task worker -> Agent
  │    ├─ deterministic intent routing
  │    └─ HTTPS Responses API (bounded SSE stream)
  │         -> proposes structured local function calls
  │              -> Registry validates schema + mode
  │              -> ApprovalBroker checks exact preview
  │              -> scoped files / docs / diagnostics / local app launch
  │              -> verifies result and returns bounded data
  ├─ screen capture (local review/crop -> isolated vision request)
  ├─ local Windows speech (fixed speech commands, text only)
  └─ SQLite: tasks, journal, reminders, preferences, workflows, usage
```

## Modules
- config: settings, model price table, OS credential store.
- policy: scope canonicalization, link and secret exclusions, approvals, cancellation.
- provider: fixed official API origin, SSE parser, model and usage budget, isolated search/image calls.
- agent: deterministic local routing, bounded model conversation loop, result reporting.
- tools: explicit typed function registry; default deny.
- files/documents/analysis_tools: bounded file scans, read/generate supported artifacts, statistics, no-overwrite move journal.
- storage: SQLite transactions and interrupted-task marking.
- workflows: JSON step templates, no executable code or arbitrary tool names.
- media: on-demand screenshot and local Windows speech; no persistent captures.
- ui: Tk components, main thread, event queue, non-modal exact action review, one task worker.

## New tools
Add a named Tool to the registry with an exact argument schema, description, permission level and deterministic implementation. Use scoped paths, preview all affected targets, revalidate them before any execution, check cancellation around expensive work and verify all side effects. Add rejection, cancellation, collision and success tests. Do not add shell, arbitrary executable paths, credential access or unrestricted UI control. Do not introduce dynamic plugins that can change the broker.

## API sources reviewed (2026-12-20)
- https://developers.openai.com/api/docs/guides/function-calling
- https://developers.openai.com/api/docs/guides/conversation-state
- https://developers.openai.com/api/docs/models/gpt-6.1-terra
- https://developers.openai.com/api/docs/models/gpt-6.2-sol
- https://developers.openai.com/api/docs/models
- https://developers.openai.com/api/docs/guides/tools-web-search
- https://developers.openai.com/api/docs/guides/images-vision
- https://developers.openai.com/api/docs/pricing
- https://developers.openai.com/api/docs/guides/speech-to-text
- https://developers.openai.com/api/docs/guides/text-to-speech
Native Windows speech was selected over soon-to-be-retired legacy cloud audio models. No claim of realtime/wake-word support.

## v0.2.0 local adapter
ollama.py maps provider-neutral history/function calls to native Ollama chat messages at the fixed loopback address, including tool-name results, stream assembly and explicit on-disk model selection. Agent chooses selected provider; no automatic fallback. Settings migrate old installations to Ollama with old optional cloud model preserved. Both adapters share the same deterministic permission broker. Local tool output and context are bounded. No local billing reserve is created.
