# Task cards T1-T4 for Codex (Claude, 2026-11-16T07:5xZ). Each card: scope, out of scope, failure matrix, tests, evidence.
Common: branch from a167d88c6 (or the owner-approved later base); no live-path, server, Docker, credential or `.env`
change; no new dependency; `SOURCE_SHA256SUMS` + before/after copies; self-check record per AGENTS.md before review
request; nothing merged or deployed. Verification by Claude per `stream_b_review_checklist_20261116.md`.

## T1 — market-rules automatic refresh (blocker #1; HIGH; pack F11)
Spec: `docs/research/market_rules_refresh_spec_20261115/README.md` + `no_overwrite_on_failure_lines.md`.
Scope: (1) `rules.fetch_and_cache(..., keep_valid_on_failure=False)`: on a **transport exception** with the flag true,
do not upsert; record to new table `market_rules_refresh_status` via `cache_sqlite.record_refresh_attempt`; returned
inactive records still upsert. (2) `scripts/refresh_market_rules.py --paper-state-dir`: pass the flag; emit
`consecutive_failures`, `last_success_ts`. (3) New `scripts/run_group_a_rules_refresh.py <release>`: iterate account
state dirs, flock on `support/rules_refresh.flock` (inode kept), write `<state>/runtime/status/rules_refresh.json`
per account, one `load_markets` per cycle, ccxt `timeout` set and `close()` called. (4) Unit fragments
`<prefix>-rules-refresh.service/.timer` (`OnBootSec=2min`, `OnUnitActiveSec=2h`, `RandomizedDelaySec=5min`,
`Persistent=true`) added to `render_group_a_policy` roster and `group_a_unit_composition`; decide one timer vs
per-account instances (spec section 4) and state why. (5) Watcher rules `rules_refresh_stale` (> 4 h) and
`rules_refresh_failing` (≥ 2) in `_ACCOUNT_RULES`. (6) Runner evidence field `market_rules.age_s` on sized decisions.
Out of scope: TTL value; `_cached_rules`; live `get_rules`/`validate`; Group B symbol writer (note only).
Failure matrix: spec section 5 rows 1-7. Tests: spec section 2 (a)-(g) + Claude's `test_t1_*` and
`test_blocker1_group_a_roster_has_a_market_rules_refresh_role`. Evidence: pytest XML fail-before/pass-after, unit text.

## T2 — stop-control entrypoint and failure notification (BA-58, BA-70, BA-71; MEDIUM; F10/F3)
Spec: `r2_stop_roster_check_20261115.md` ("What BA-58's fix needs"; "Two stop planes"), unit-graph draft tests.
Scope: (1) `scripts/run_group_a_ctl.py stop|status <release>`: validates the release string, executes exactly
`render_group_a_policy(release).stop_argv` via subprocess, reports per-unit `ActiveState` after the stop, exit non-zero
if any unit is not `inactive`, and writes a `stop_failed` finding into the alert cursor path (so the watcher/alerter
sends it) — or, if the watcher is itself stopped, prints the failure JSON and exits 2. (2) `op.py _stop_everything`:
new step calling the ctl script for each release found under `/srv/cryptkeep/state/` (or `CBP_GROUP_A_RELEASES`);
`precedence` updated; allowlist test updated. (3) BA-71: remove `[Install]` from the target text (operator starts the
target explicitly) **or** make the ctl `stop` also `systemctl disable` the target — pick one, record why. (4) BA-70:
make `JobTimeoutSec + TimeoutStopSec ≤ 60` (e.g. 40 s + 15 s) and document the per-unit stop budget. (5) BA-65 per
the owner's digest row 14 decision: if "exempt", support units' `OnFailure` points to a non-propagating failure
instance; if "whole-target", no change — leave a TODO comment referencing the decision.
Out of scope: Group B roster (T8); polkit rule itself (owner/server; document the exact rule text).
Failure matrix: unit refuses to stop; ctl run without privilege; invalid release; watcher down during a failed stop;
two ctl runs concurrently. Tests: `test_t2_*`, `test_stop_controls_unit_graph_draft.py` (5/5 must pass), BA-58 draft,
allowlist test. Evidence: pytest XML; rendered unit text diff.

## T3 — publisher hardening and logging (BA-57 corrected, BA-67, BA-68; LOW/MEDIUM; F4b/F5b)
Spec: `publisher_freshness_and_fault_check_20261115.md`.
Scope: (1) `system_status_publisher.fetch_status`: build the exchange once per process (module-level, rebuilt on
error), pass `timeout` ≤ 1,500 ms, use one `fetch_tickers(symbols)` call with per-symbol fallback, `close()` on
shutdown; stamp `ts_ms` per tick (already) and set snapshot `ts_ms` to the **earliest** tick fetch time so the 5 s
reader budget is conservative. (2) No `print` under the Group A entrypoint: logger at DEBUG behind an explicit
quiet flag (`CBP_GROUP_A_QUIET=1` set by the unit env, or a function argument from `run_group_a_quote_publisher`).
(3) `run_group_a_quote_publisher` loop: catch `OSError` from `publish_once`, count consecutive failures, log one
line, continue; exit 1 after 5 consecutive (so R2 still restarts); same pattern for the watcher's cursor I/O if a
≤ 20-line change suffices, else note. (4) Journald drop-in lines `LogRateLimitIntervalSec=30s LogRateLimitBurst=50`
for publisher/watcher in `render_group_a_policy`.
Out of scope: `assess_paper_quote` and `MAX_AGE_MS`; sample-mode paths; Group B 25-market list (T8 notes the batch
call is a prerequisite).
Failure matrix: one slow ticker; all tickers slow; exchange constructor fails; snapshot dir read-only (I/O class);
rate-limit 429 burst. Tests: `test_t3_*`, renamed BA-57 draft; new: 6 s stub delay → bounded; stdout empty; 5
consecutive I/O errors → exit 1, 4 → continue. Evidence: pytest XML; a 10-minute local run log size before/after.

## T4 — strict profile validation (BA-60, BA-56; LOW)
Spec: `config_load_fail_closed_inventory_20261115.md`.
Scope: `paper_engine._cfg` and `paper_runner.run_forever` call `load_user_yaml(strict=True)`; `ConfigLoadError`
propagates (unit exits non-zero; no `initialize_account`). `run_strategy_runner._kernel_pre_check`: on exception
return `(False, "kernel_check_failed:<type>")` (fail closed) **or** keep fail-open and document in the card that the
stage machine is advisory for Group A — choose, record. Provisioning note in the pack row stays.
Out of scope: dashboard/companion loaders; `config/trading.yaml`; legacy `.cbp_state` dev path behaviour beyond
the two call sites.
Failure matrix: corrupt yaml; non-mapping yaml; missing file (AssertPathExists covers; engine should still raise);
valid yaml. Tests: `test_t4_*`; existing engine/runner suites green. Evidence: pytest XML.
