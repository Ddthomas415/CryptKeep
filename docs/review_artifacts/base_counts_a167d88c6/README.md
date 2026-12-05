# Base-commit test counts at a167d88c6 (the T1-T4 branch point). Claude, 2026-11-16T15:3xZ

Environment: Claude's cloud workspace, Python 3.12.3 (same minor/patch as the 2026-11-14 server preflight), fresh
venv from `requirements-pinned.txt` + pytest (`environment_pip_freeze.txt`); source = `git archive a167d88c6`
(attic/ and dist/ excluded); drafts from the working tree. No network used by tests; no account state.

| Selection (regression map) | Result | Notes |
|---|---|---|
| T1 (12 files) | 357 passed | green base |
| T2 (10 files) | 122 passed | green base |
| T3 (6 files) | 134 passed | green base |
| T4 (48 files importing config_editor/paper_engine/paper_runner/run_strategy_runner) | 862 passed, **2 failed** | `test_paper_runner_decide_order::test_allowed_reaches_submit`, `test_paper_strategy_journal_flow::test_queued_strategy_intent_becomes_journaled_paper_fill` — both pass a `MagicMock` engine; R8 buy recovery (`recover_paper_buys`) records `paper_buy_order_identity_mismatch` and leaves the intent `submitting` (fail-closed). Stale tests, not a product defect (BA-73). Failing on base → excluded from T4 pass/fail attribution, listed in its review. |
| profile candidate `test_profiles.py` | 18 passed, **1 failed** | `test_fresh_account_is_immediately_readable_by_cash_sizing` is `xfail(strict)` for "fresh account omits quote_currency"; the later currency repair fixed that, so it XPASSes → strict failure. Stale marker; the profiles are fine. |
| Claude's drafts (5 files) | 14 failed, 6 passed, 1 skipped | identical to the shim results: every fail-before draft fails, the three unit-graph PASS rows and both BA-65 alternatives pass, BA-54 skipped (design) |
| Full `tests/` | see `full.log` (added when complete) | |
