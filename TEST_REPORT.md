# v0.2.4 format sorting validation

- 132 source unit/regression tests passed locally on Linux (124 previous + 8 new).
- New coverage: exact format folders, case-preserving names, mixed project and format grouping, legacy migration, collisions, limits, no writes without approval or correct scope, mutation after approval, undo and the reported natural-language failures.
- The Windows release gate repeats the full suite, builds the portable executable, and runs its frozen GUI self-test including exact-extension preview, legacy migration, approved moves and undo.
- Live Ollama probe remains a release gate. Sorting itself is deterministic and does not require an Ollama connection.
- The actual GitHub Actions run records Windows and live-model evidence. No actual user Downloads content or private logs are included.

# v0.2.3 release audit

- 124 source unit/regression tests passed locally on Linux. Includes 25 additional adversarial tests and prior 99 tests. Windows skips the POSIX-only FIFO test.
- Windows build gate runs unittest, pip check, pinned PyInstaller build, and the frozen executable's GUI smoke test: all seven pages, actual approval/denial, Observe mode, folder creation, path follow-up, preview/group/undo, synthetic screen preview and STOP, Office/PDF/CSV read/write, workbook analysis, reminders and memory.
- Live model gate uses the official checksum-pinned Ollama Linux distribution and default qwen3-vl:4b-instruct on a CPU runner. Tests real connection, model-generated create_folder and list_folder calls, synthetic blue image, and zero API charges. No user data or paid credentials.
- See the GitHub Actions run for actual Windows and live-model results. These gates do not exercise the user's RTX GPU, microphone, physical audio output or actual personal files, live paid OpenAI API or every possible natural-language prompt.

## Prior release validation

# v0.2.2 validation

- Source unittest suite: 99 tests passed on Linux/Python 3.12.
- New coverage: text-only false claims, JSON-string arguments, bounded schema correction, real folder creation/listing, project preview/group/undo, wrong scope, denial, modes, protected/linked subtrees, collision and changed-content refusal.
- Windows publishing gate: repeat the full suite on Windows x64 / Python 3.13, freeze with pinned PyInstaller, run the frozen executable's `--self-test` (dependency imports, Tcl/Tk, real synthetic folder creation, preview, move and undo), then generate SHA-256 checksums and publish. See the GitHub Actions run attached to the release for actual result.
- No live Ollama model or GPU inference tested here; mocked native HTTP requests are used. No user directories or private transcript included in tests.

## Previous release report

# Actual test report — v0.2.1

Python 3.12.16, Linux, 2026-12-26. Windows GUI/installer, PyInstaller standalone, real Ollama and OpenAI have not been executed.

## Automated regression suite

Command: python -m unittest discover -s tests -v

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
test_close_ambiguous_pdf_query_not_routed (test_core.DownloadsAndApiRegressionTests.test_close_ambiguous_pdf_query_not_routed) ... ok
test_completed_failed_diagnostic (test_core.DownloadsAndApiRegressionTests.test_completed_failed_diagnostic) ... ok
test_deny_downloads_launch (test_core.DownloadsAndApiRegressionTests.test_deny_downloads_launch) ... ok
test_downloads_duplicates_with_empty_scope (test_core.DownloadsAndApiRegressionTests.test_downloads_duplicates_with_empty_scope) ... ok
test_http_error_model_not_found (test_core.DownloadsAndApiRegressionTests.test_http_error_model_not_found) ... ok
test_minimal_test_api (test_core.DownloadsAndApiRegressionTests.test_minimal_test_api) ... ok
test_nonstreaming_response (test_core.DownloadsAndApiRegressionTests.test_nonstreaming_response) ... ok
test_offline_greeting (test_core.DownloadsAndApiRegressionTests.test_offline_greeting) ... ok
test_open_downloads_no_cloud (test_core.DownloadsAndApiRegressionTests.test_open_downloads_no_cloud) ... ok
test_organize_wrong_scope_rejected (test_core.DownloadsAndApiRegressionTests.test_organize_wrong_scope_rejected) ... ok
test_pdf_excludes_sensitive_and_linked (test_core.DownloadsAndApiRegressionTests.test_pdf_excludes_sensitive_and_linked) ... ok
test_pdf_user_phrase_local_and_grouped (test_core.DownloadsAndApiRegressionTests.test_pdf_user_phrase_local_and_grouped) ... ok
test_previous_settings_upgrade (test_core.DownloadsAndApiRegressionTests.test_previous_settings_upgrade) ... ok
test_scan_approval_declined (test_core.DownloadsAndApiRegressionTests.test_scan_approval_declined) ... ok
test_stream_error_details_and_key_redaction (test_core.DownloadsAndApiRegressionTests.test_stream_error_details_and_key_redaction) ... ok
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
test_bad_tool_argument_fails_closed (test_ollama.LocalTests.test_bad_tool_argument_fails_closed) ... ok
test_cancel_before_request (test_ollama.LocalTests.test_cancel_before_request) ... ok
test_commands_provider_no_model (test_ollama.LocalTests.test_commands_provider_no_model) ... ok
test_conversation_cannot_call_tools (test_ollama.LocalTests.test_conversation_cannot_call_tools) ... ok
test_default_migrates_paid_to_local (test_ollama.LocalTests.test_default_migrates_paid_to_local) ... ok
test_denied_local_tool_cannot_write (test_ollama.LocalTests.test_denied_local_tool_cannot_write) ... ok
test_local_model_rejects_cloud_tag (test_ollama.LocalTests.test_local_model_rejects_cloud_tag) ... ok
test_local_test_connection (test_ollama.LocalTests.test_local_test_connection) ... ok
test_local_tools_and_exact_approval (test_ollama.LocalTests.test_local_tools_and_exact_approval) ... ok
test_missing_model_no_automatic_download_or_paid_fallback (test_ollama.LocalTests.test_missing_model_no_automatic_download_or_paid_fallback) ... ok
test_network_refusal (test_ollama.LocalTests.test_network_refusal) ... ok
test_nonstream_chat_no_key_no_cost (test_ollama.LocalTests.test_nonstream_chat_no_key_no_cost) ... ok
test_offline_with_local_reasoning (test_ollama.LocalTests.test_offline_with_local_reasoning) ... ok
test_research_does_not_call_paid_cloud (test_ollama.LocalTests.test_research_does_not_call_paid_cloud) ... ok
test_stream_incomplete_no_tool_execution (test_ollama.LocalTests.test_stream_incomplete_no_tool_execution) ... ok
test_streaming_accumulates_content_not_thinking (test_ollama.LocalTests.test_streaming_accumulates_content_not_thinking) ... ok
test_text_model_blocks_vision (test_ollama.LocalTests.test_text_model_blocks_vision) ... ok
test_token_limit_no_partial_tool (test_ollama.LocalTests.test_token_limit_no_partial_tool) ... ok
test_unknown_tool_rejected (test_ollama.LocalTests.test_unknown_tool_rejected) ... ok
test_vision_uses_local_image (test_ollama.LocalTests.test_vision_uses_local_image) ... ok
test_required_distribution_files (test_packaging.NativeLauncherTests.test_required_distribution_files) ... ok
test_windows_x64_gui_launcher (test_packaging.NativeLauncherTests.test_windows_x64_gui_launcher) ... ok

----------------------------------------------------------------------
Ran 83 tests in 1.123s

OK
```

## Packaging

Native launcher cross-compiled on Linux; PE32+ x64 GUI and Windows imports statically inspected. The supplied workflow and PyInstaller recipe require a Windows run.
