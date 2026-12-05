# Integration test drafts for the Group A simulation gaps (queue Q9, 2026-11-15)

Scope: audit rows BA-54, BA-57, BA-58 and readiness blocker #1 (market-rules cache has no refresh role). Drafts
live here, not under `tests/`, because each one is expected to fail on the current code; they are the fail-before
half of the AGENTS.md self-check matrix for the change that will close each row. Excluded: BA-56 (runner stage check,
covered by Codex's own unit tests), the quote guard (its own draft under `eng_quote_guard_spec_20261115/`), anything
needing the server.

## 1. Result on HEAD a167d88c6 (`run_output_20261115.txt`)
| Test | Covers | Result | Meaning |
|---|---|---|---|
| test_blocker1_group_a_roster_has_a_market_rules_refresh_role | blocker #1 / pack test F11 (O-190: earlier cited as F9) | FAIL | neither `render_group_a_policy` nor `render_group_a_account_units` names a unit, timer or argv that runs `refresh_market_rules.py`; `_cached_rules` (paper_cash_entry.py 76-102) refuses once `now - updated_ts > DEFAULT_TTL_S` (6 h, markets/rules.py 10) |
| test_ba57_publisher_loop_survives_one_publish_io_error (renamed, O-191) | BA-57 (LOW after correction: I/O class only) | FAIL | `run_group_a_quote_publisher.main` returned 1 after one `OSError` from `fetch_status`; `publish_once` (group_a_quote_publisher.py 54-66) calls `fetch()` with no handler and the loop (run_group_a_quote_publisher.py 39-43) has none either |
| test_ba58_operator_stop_everything_names_the_group_a_target | BA-58 | FAIL | `_stop_everything` (scripts/op.py 245-284) has no Group A step |
| test_ba54_group_b_rotation_end_to_end | BA-54 | SKIP | design only, section 3 |

Runner: the VM has no pytest and the repo's `.venv` is a macOS interpreter, so the drafts ran under a 30-line shim
(outside the repo) that provides `monkeypatch`, `tmp_path` and `mark.skip`; the assertions are plain pytest. Codex
should re-run under `./.venv/bin/python -B -m pytest docs/research/integration_test_drafts_20261115 -q` on the Mac
before relying on them. The BA-57 draft redirects `/srv/cryptkeep` to `tmp_path` by replacing `Path` inside the
entry module; that hard-coded root is itself a testability note for Codex.

## 2. Pass-after conditions (what each change must make true)
1. Blocker #1: the roster gains `<prefix>-rules-refresh.service` + `.timer` (or the paper runner refreshes in-process
   with an explicit cadence < 6 h) and the account units' argv or the policy names it; the pack's F9 then runs
   end-to-end (cache aged past TTL, next loop sizes a BUY).
2. BA-57: `publish_once` failures are counted and logged, the loop continues, and a `max_consecutive_failures`
   exit remains so R2's `Restart=on-failure` still has a job; watcher gets the same treatment (session 18).
3. BA-58: `_stop_everything` adds a step that stops `cbp-group-a-<release>.target` (through the reviewed service_ctl
   path, not raw systemctl) and reports it in `precedence`.

## 3. BA-54 end-to-end driver (design, not code) — superseded by `ba54_group_b_end_to_end_design.md` (full 8-stage design, 6-row failure matrix)
One test, one process, real pieces: seed two Group B accounts with a fee-free fixture; run `resolve_slot` on a
rotation signal; let the real exit accounting settle the SELL through `paper_engine`; run the consumer's selection
fence against a fresh artifact whose `producer_code` equals `producer_identity()` (BA-51 record-only fix applied);
assert the new-coin BUY intent exists with the rotated cash. Stubs allowed: the quote snapshot file and the clock.
Prerequisite: Codex's minimal driver (`group_b_slots_20261113` README 116-121) extended with the accounting hook.

## 4. T1-T5 verification drafts (Stream B, 2026-11-16T00:1xZ; `test_t1_t5_verification_draft.py`, `run_output_t1_t5_20261116.txt`)
Seven tests, all FAIL on HEAD a167d88c6 as expected (shim run; Codex re-runs under pytest): T1 keep-valid-on-transport-
failure and product-inactive-still-written; T2 ctl script argv == `stop_argv`; T3 no stdout per poll (274 bytes printed
today with a stubbed exchange) and a bounded ccxt timeout ≤ 1.5 s; T4 corrupt profile → `ConfigLoadError` with no
ledger; T5 prefix-reference records replay 100% and ≤ 2,900 B. Interface names in the tests (`keep_valid_on_failure`,
`scripts/run_group_a_ctl.py`, `CBP_GROUP_A_QUIET`, `timeout` kwarg to `make_exchange`) are proposals; Codex may rename,
and the test is then adjusted by Claude before verification, never by the implementer.

## 5. Stop-control drafts (2026-11-16)
`test_stop_controls_unit_graph_draft.py` (5: 3 PASS / 2 FAIL → BA-70, BA-71) and `test_stop_semantics_and_group_b_draft.py` (A8 parametrised over the BA-65 decision: whole_target PASS, exempt FAIL today; A9 Group B renderer FAIL, BA-66). Outputs: `run_output_stop_controls_20261116.txt`, `run_output_a8_a9_20261116.txt`. Draft inventory now 22 tests in five files.
