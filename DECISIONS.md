# Architecture decisions
- Python 3.12 + Tkinter: Windows CPython includes Tk; avoids a heavyweight GUI dependency. Native desktop, single main thread, workers for long operations.
- HTTPS Responses API with httpx; no SDK dependency or custom endpoints. Stateless conversation context, bounded calls, output and budgets. Model IDs and pricing are configurable among verified models.
- SQLite for actions, usage, memory and reminders; no conversation persistence by default. Windows Credential Manager via keyring Windows backend; session memory elsewhere.
- A user-selected project folder is the only file scope. No model-controlled shell, executable paths, remote desktop, keystroke injection, credential stores, background capture, account actions or installation. App launches are fixed aliases. Research uses explicit hosted search; no authenticated browsing. No unrestricted plugin execution.
- Model requests are proposals, not authorization. Every file disclosure/mutation or app launch gets an exact, time-limited user approval. No auto-resume. Limits and conservative estimates are not provider billing guarantees.
- Separate screen/voice controls require direct interaction and a confirmation before sending data to OpenAI; screenshots are reviewed locally first.
- Output formats generated with established document libraries; no macros or active content.
