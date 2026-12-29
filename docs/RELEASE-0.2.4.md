# SHURAI v0.2.4 — Format-specific Downloads sorting

Sort each supported file extension into its own folder: PDF, DOCX, XLSX, PPTX, JPG, PNG, MP4, MP3, ZIP, TXT and more. Project versions stay grouped under Projects. The previous broad category tools remain available, but normal sorting and organization commands use the new combined planner.

**Get started:** Download the Windows x64 executable, open Settings, choose Downloads and save. Type `preview downloads` or `sort my downloads`. The latter shows the exact proposed moves for approval and supplies an undo ID after successful execution. Sorting does not require Python, Ollama or an API key. Your existing settings and journals are preserved.

Eligible files directly within previous general category folders may be migrated; arbitrary nested folders and ambiguous or protected project trees are untouched. Original names, no overwrites, no deletions. Each approved batch has limits (40 moves, 128 MiB/item, 256 MiB total); repeat as necessary. Changed files or occupied destinations are refused.

**Verification:** 132 source tests passed on Linux. The publishing job requires Windows regression tests, the PyInstaller frozen GUI smoke test (including exact-format preview/sort/undo), and a real local Ollama probe. Download the checksum file to verify the executable and source archive. These tests use synthetic data; the user's personal hardware and real Downloads contents are not accessed.
