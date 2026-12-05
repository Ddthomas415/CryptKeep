# Stream B regression map: named test selections per task (Claude, 2026-11-16T08:1xZ; grep over `tests/*.py` imports)

Rule: verification runs the named selection below plus Claude's drafts; "the suite" is run once by Codex before
the review request (counts attached). A selection that is not green on the base before the change is noted as such.

| Task | Must stay green (existing files) | Claude's drafts |
|---|---|---|
| T1 refresh | test_refresh_paper_market_rules, test_market_rules_validation, test_market_rules_decimal_validation, test_coinbase_shared_precision, test_paper_cash_entry, test_paper_account_currency, test_paper_weekly_slot, test_place_order_fail_closed, test_group_a_systemd_policy, test_group_a_unit_composition, test_group_a_account_units, test_group_a_alert_runtime (new rules) | test_t1_*; test_blocker1_group_a_roster_has_a_market_rules_refresh_role |
| T2 stop ctl | test_group_a_systemd_policy, test_group_a_unit_composition, test_group_a_account_units, test_op_control_surface, test_op_disabled_high_risk_commands, test_op_smoke, test_dashboard_operator_run_op_allowlist, test_dashboard_operator_service, test_dashboard_operator_role_guard, test_group_a_alert_runtime (stop_failed finding) | test_t2_*; BA-58 draft; test_stop_controls_unit_graph_draft (5/5); test_a8 (per decision) |
| T3 publisher | test_group_a_quote_publisher, test_tick_publisher_runtime, test_paper_snapshot_quote, test_paper_bid_ask_inputs, test_paper_weekly_slot, test_group_a_systemd_policy (journald lines) | test_t3_*; BA-57 renamed draft |
| T4 strict profile | the 48 files importing config_editor/paper_engine/paper_runner/run_strategy_runner (full list by `grep -lE "config_editor|paper_engine\b|paper_runner|run_strategy_runner" tests/*.py`); minimum named: test_config_editor_audit, test_config_editor_compat, test_consumer_locking_and_paths, test_cooldown_runner_integration, test_paper_buy_lifecycle, test_paper_buy_fill_expiry, test_pending_paper_exit_integration, test_paper_runner_decide_order, test_paper_cash_entry, test_runner_multi_symbol_integration, test_paper_weekly_slot, test_ed002_collection_slot, test_op_smoke | test_t4_* |
| T5 journal | test_runner_decision_capture (submitted copy in r6r9 receipt), test_runner_recording_integration, test_paper_backtest_sequence_parity (if it reads layouts), R6 replay on `corrected_synthetic_hours` (366/366) | test_t5_* |
Pre-condition for every task: the selection is run on the base commit first and its counts recorded, so a failure
on the branch is attributable.

## Base-commit counts: RESULTS 2026-11-16T15:3xZ (`docs/review_artifacts/base_counts_a167d88c6/`): T1 357 passed; T2 122 passed; T3 134 passed; T4 862 passed / 2 failed (BA-73, stale MagicMock tests); drafts 14 failed / 6 passed / 1 skipped (as designed). The "limit" below was wrong (O-194): Claude's cloud workspace runs the pinned suite on Python 3.12.3.

## Base-commit counts: limit and commands (queue Q66; 2026-11-16T08:2xZ) — SUPERSEDED
Claude cannot produce pytest counts in this environment: the VM has no pytest and the repo's `.venv` is a macOS
interpreter (`.venv/bin/python3.12 → /Library/Frameworks/...`). The drafts were executed under a 60-line shim that
emulates `monkeypatch`, `tmp_path`, `capsys`, `parametrize`, `raises`, `fail`, `skip` — sufficient for pass/fail of
the drafts, not a substitute for the suite. Base counts must come from the Mac (owner or Codex), one command per
task, output saved to `docs/review_artifacts/base_counts_a167d88c6/<task>.xml`:
```
./.venv/bin/python -B -m pytest -q --junitxml=docs/review_artifacts/base_counts_a167d88c6/t1.xml \
  tests/test_refresh_paper_market_rules.py tests/test_market_rules_validation.py tests/test_market_rules_decimal_validation.py \
  tests/test_coinbase_shared_precision.py tests/test_paper_cash_entry.py tests/test_paper_account_currency.py \
  tests/test_paper_weekly_slot.py tests/test_place_order_fail_closed.py tests/test_group_a_systemd_policy.py \
  tests/test_group_a_unit_composition.py tests/test_group_a_account_units.py tests/test_group_a_alert_runtime.py
./.venv/bin/python -B -m pytest -q --junitxml=docs/review_artifacts/base_counts_a167d88c6/t2.xml \
  tests/test_group_a_systemd_policy.py tests/test_group_a_unit_composition.py tests/test_group_a_account_units.py \
  tests/test_op_control_surface.py tests/test_op_disabled_high_risk_commands.py tests/test_op_smoke.py \
  tests/test_dashboard_operator_run_op_allowlist.py tests/test_dashboard_operator_service.py tests/test_dashboard_operator_role_guard.py \
  tests/test_group_a_alert_runtime.py
./.venv/bin/python -B -m pytest -q --junitxml=docs/review_artifacts/base_counts_a167d88c6/t3.xml \
  tests/test_group_a_quote_publisher.py tests/test_tick_publisher_runtime.py tests/test_paper_snapshot_quote.py \
  tests/test_paper_bid_ask_inputs.py tests/test_paper_weekly_slot.py tests/test_group_a_systemd_policy.py
./.venv/bin/python -B -m pytest -q --junitxml=docs/review_artifacts/base_counts_a167d88c6/t4.xml \
  $(grep -lE "config_editor|paper_engine\b|paper_runner|run_strategy_runner" tests/*.py)
./.venv/bin/python -B -m pytest -q --junitxml=docs/review_artifacts/base_counts_a167d88c6/drafts.xml \
  docs/research/integration_test_drafts_20261115
```
These are read-only test runs (no market data, no credentials); they fall under the owner's standing "pytest"
approval item (Q12) — not run by Claude until that is granted or the owner runs them.
