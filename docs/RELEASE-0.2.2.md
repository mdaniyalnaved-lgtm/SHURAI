## SHURAI v0.2.2 — Verified local tools

**Windows x64 standalone executable:** download SHURAI-v0.2.2-Windows-x64.exe and open it. No separate Python installation required. Ollama and the local model remain optional separate downloads; no paid API key required. Existing permissions and saved settings are preserved.

- Actual folder creation and listing, with exact Windows Downloads resolution.
- Project grouping under Projects/<project>/ with reviewable previews, unchanged-item undo and no overwrite.
- Ollama tool actions no longer rely on model-generated success claims. Bounded validation correction; no automatic retry of denied or failed operations.
- Existing scoped tools and approvals retained; protected/linked/oversized and unrecognized projects are skipped.

Verification: this release is published only after the Windows unittest suite and frozen executable smoke test pass. Smoke tests use synthetic files and mocked model responses in the source suite; real GPU inference and interactive Windows UI are not independently verified. See the Actions run for details. Unsigned executable; do not disable Windows protections.

The source ZIP is also included. SHA256SUMS.txt contains checksums for both assets.
