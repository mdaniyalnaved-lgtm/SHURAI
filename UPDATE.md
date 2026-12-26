# Update from v0.1.0
1. Close SHURAI.
2. Extract v0.1.1 to a temporary folder.
3. Copy the contents of the extracted SHURAI folder over your existing SHURAI project folder, selecting Replace when Windows prompts. Do not delete your existing .venv or application data.
4. Run start.bat (run setup.bat only if this is a fresh install or missing dependencies).
5. If you used a session-only API key, re-enter it in Settings. A key saved to Windows Credential Manager remains there. No settings/database migration is needed.
6. In Assist or Offline mode try: open downloads folder; list PDFs in downloads; find duplicates in downloads. Review the exact local approval. No OpenAI key needed.
7. In Assist mode type test API, or select Settings > Test saved API. It's a small, billable, non-streaming request without tool calls or history. If it succeeds but ordinary cloud replies still fail, uncheck Stream replies in Settings, save, and try again.
8. If cloud calls still fail, share only the displayed error code/message, not your API key. Model access and API credits depend on your API project; no live credentials were available in development.
