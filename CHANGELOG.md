# Changelog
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
