# Smoke run (pack step 1b) evidence template — what Codex attaches so Claude can verify offline (Stream C, Q52; 2026-11-16T00:5xZ)

Folder: `docs/review_artifacts/smoke_run_<release>_<date>/`. Every file is a copy taken after the run from a stopped
unit (quiescent), hashed in `SHA256SUMS`. No credential, no `.env`, no `user.yaml` with secrets (the profile has none).

| # | File | Produced by | Claude verifies |
|---|---|---|---|
| 1 | `RUN.md`: release string, unit list, start/stop UTC, host `uname -a`, Python/SQLite/ccxt versions, `df -h` before/after, `systemctl list-units 'cbp-group-a-*'` at start and end | operator | versions match the preflight; 21 (or 1-account subset) units; stop was clean |
| 2 | `status/strategy_runner.status.json` samples every 5 min (`ts`, loop counter) and `status/paper_engine.status.json` | cron `cp` during the run | 15 s cadence; gaps listed with reasons (R1 skipped turns) |
| 3 | `runner_decisions/<account>/<session>.jsonl` + `signal_inputs/` (CAS) for the whole run | R6 capture | `scripts/replay_runner_decisions.py` → 100% match; `market_rules.age_s` < 21,600 at every record; decision count ≈ 5,760/day |
| 4 | `data/paper_trading.sqlite`, `data/intent_queue.sqlite`, `data/execution.sqlite`, `data/strategy_state.sqlite` (read-only copies) | engine/runner | fills reconcile to the cent (`net_of_fees`); every fill carries quote identity; sizing evidence on every BUY intent; refusals grouped by reason |
| 5 | `support/publisher/runtime/snapshots/system_status.latest.json` samples every 5 min + mtime series (`stat -c %Y` every 2 s for 10 min at three points) | cron | snapshot age ≤ 5 s distribution; BA-68 worst case observed |
| 6 | `support/rules_refresh.json` + refresh service journal (`journalctl -u … -o json`) | T1 | one success ≤ 2 h apart; `consecutive_failures` trace |
| 7 | `watcher/cursor` image copy + `journalctl -u …-watcher` | R3 | findings raised/cleared with times; any `unconfirmed` sends |
| 8 | `journalctl -u 'cbp-group-a-*' --output=short-iso` whole run + `journalctl --disk-usage` before/after | operator | restarts (should be 0), BA-67 volume |
| 9 | `capacity.json`: per account — records, journal bytes, CAS bytes, ledger bytes, journald bytes, R1 sleep-skip count, loop count | T5 measurement script or shell | recompute the 26-week projection; compare with `ba59_alternatives` |
| 10 | `tests.xml`: the targeted suites run on the release checkout before start | Codex | counts match the receipts |
Pass for the smoke run (not commissioning): 3 replays 100%, 4 reconciles, 6 shows refresh working, 8 zero restarts,
9 produces a number. Anything else is recorded, not judged.
