# Actual test report

Date: 2026-12-20. Execution host: Linux, Python 3.12.16; no desktop display, Windows machine, microphone, or authorized OpenAI key available.

## Automated tests
Command: `python -m unittest discover -s tests -v`

```text
test_analysis_csv (test_core.AdvancedTests.test_analysis_csv) ... ok
test_recent (test_core.AdvancedTests.test_recent) ... ok
test_workflow (test_core.AdvancedTests.test_workflow) ... ok
test_workflow_no_shell (test_core.AdvancedTests.test_workflow_no_shell) ... ok
test_cloud_tool_flow (test_core.AgentTests.test_cloud_tool_flow) ... ok
test_document_injection_no_authority (test_core.AgentTests.test_document_injection_no_authority) ... ok
test_no_cloud_fallback (test_core.AgentTests.test_no_cloud_fallback) ... ok
test_offline_end_to_end (test_core.AgentTests.test_offline_end_to_end) ... ok
test_prompt_injection_unknown_tool (test_core.AgentTests.test_prompt_injection_unknown_tool) ... ok
test_stop (test_core.AgentTests.test_stop) ... ok
test_config_recovery (test_core.ConfigTests.test_config_recovery) ... ok
test_invalid_budget (test_core.ConfigTests.test_invalid_budget) ... ok
test_invalid_mode (test_core.ConfigTests.test_invalid_mode) ... ok
test_secrets_session (test_core.ConfigTests.test_secrets_session) ... ok
test_changed_since_approval (test_core.FileTests.test_changed_since_approval) ... ok
test_collision (test_core.FileTests.test_collision) ... ok
test_document_formats (test_core.FileTests.test_document_formats) ... ok
test_formula_rejected (test_core.FileTests.test_formula_rejected) ... ok
test_move_undo (test_core.FileTests.test_move_undo) ... ok
test_no_overwrite (test_core.FileTests.test_no_overwrite) ... ok
test_read_change (test_core.FileTests.test_read_change) ... ok
test_search_and_duplicates (test_core.FileTests.test_search_and_duplicates) ... ok
test_undo_changed (test_core.FileTests.test_undo_changed) ... ok
test_approval_denied (test_core.PolicyTests.test_approval_denied) ... ok
test_cancel_after_approval (test_core.PolicyTests.test_cancel_after_approval) ... ok
test_expiry (test_core.PolicyTests.test_expiry) ... ok
test_hardlink (test_core.PolicyTests.test_hardlink) ... ok
test_invalid_args (test_core.PolicyTests.test_invalid_args) ... ok
test_modes (test_core.PolicyTests.test_modes) ... ok
test_path_escape (test_core.PolicyTests.test_path_escape) ... ok
test_read_scope_disclosure (test_core.PolicyTests.test_read_scope_disclosure) ... ok
test_secret_redaction (test_core.PolicyTests.test_secret_redaction) ... ok
test_symlink (test_core.PolicyTests.test_symlink) ... ok
test_unknown_tool (test_core.PolicyTests.test_unknown_tool) ... ok
test_bad_key_and_rate_limit (test_core.ProviderTests.test_bad_key_and_rate_limit) ... ok
test_budget_prevents_request (test_core.ProviderTests.test_budget_prevents_request) ... ok
test_network (test_core.ProviderTests.test_network) ... ok
test_screen_encoding (test_core.ProviderTests.test_screen_encoding) ... ok
test_search_citations (test_core.ProviderTests.test_search_citations) ... ok
test_sse_success_and_cost (test_core.ProviderTests.test_sse_success_and_cost) ... ok
test_stream_cancel (test_core.ProviderTests.test_stream_cancel) ... ok
test_budget (test_core.StorageTests.test_budget) ... ok
test_cancelled_reminder (test_core.StorageTests.test_cancelled_reminder) ... ok
test_memory_restart (test_core.StorageTests.test_memory_restart) ... ok
test_reminders (test_core.StorageTests.test_reminders) ... ok
test_task_recovery (test_core.StorageTests.test_task_recovery) ... ok

----------------------------------------------------------------------
Ran 46 tests in 3.954s

OK
```

Compile check: `python -m compileall -q shurai tests` succeeded.

## Environment check
Command: `python -m shurai --doctor`

```text
SHURAI environment check
Linux-6.18.64-x86_64-with-glibc2.41
3.12.16 (main, Dec  8 2026, 22:30:23) [Clang 23.1.3 ]
OK  tkinter
OK  httpx
OK  psutil
OK  PIL
OK  docx
OK  pptx
OK  openpyxl
OK  pypdf
OK  reportlab
{
  "os": "Linux-6.18.64-x86_64-with-glibc2.41",
  "cpu_percent": 0.7,
  "cpu_threads": 9,
  "ram_percent": 6.4,
  "ram_used_gb": 0.63,
  "ram_total_gb": 9.73,
  "disk_percent": 0.0,
  "disk_free_gb": 4.87,
  "battery_percent": null,
  "plugged_in": null,
  "network_sent_mb": 0.0,
  "network_received_mb": 0.0,
  "gpu": "Unavailable (NVIDIA driver or nvidia-smi missing)"
}
Windows desktop, speech and Credential Manager checks require Windows.
```

Observed remediation: initial diagnostics test failed on a Linux host without /sys/class/power_supply. Battery/network sensing now gracefully degrades; full suite rerun successfully.

## Verification boundaries
- Local automated tests exercise configuration, scopes and link escapes, strict arguments, denied/expired approvals, cancellation, offline flows, file collisions, document read/write, reversible organization, workflow and dataset operations, memory/reminders, billing estimates, and mocked API SSE/error flows.
- Actual document output was reopened by the relevant libraries; no visual inspection of generated PDF/slides was conducted.
- No live API call, Windows clean installation, Windows app launch, microphone/speaker test, screen capture, GUI render or packaging test was claimed. No real API spend occurred.
- The doctor output measures the development host only, not the target RTX 4060 laptop.

## Manual Windows smoke-test checklist
1. Setup from extracted ZIP in a folder with spaces and non-ASCII names; run doctor and tests.
2. Launch GUI and verify navigation, resizing, keyboard focus, approval and stop controls.
3. Choose a test folder; create, search, preview/move and undo a batch of sample documents.
4. Check credential manager save/remove, valid and invalid API key handling and a low-cost request.
5. Check speech missing-device handling, local dictation, synthesis/stop, and screen screenshot crop.
6. Check app launching, NVIDIA telemetry and optional PyInstaller build on Windows.
