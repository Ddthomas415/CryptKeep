# Milestone: first complete, controlled, reproducible, independently verified simulation (owner 2026-11-16; Claude)

Definition: one release string, one Group A account (breakout-default-btc) plus publisher, runner, paper runner,
refresh service and watcher, on the server, ≥ 24 h, public GETs only, no credentials except the alert webhook and the
heartbeat URL, R10 backups not required. Reproducible = every input hashed (source, profile, presets, evaluation
rules) and the run re-creatable from the manifest; independently verified = Claude checks the evidence template
files (`smoke_run_evidence_template_20261116.md`) and records pass/fail per demonstration below.

| # | Demonstration (owner list) | What proves it | Depends on | Today |
|---|---|---|---|---|
| 1 | Profile loading and validation (offline provisioning half VALIDATED 2026-11-16: `profile_validation_20261116/`, 9/9; test_profiles.py re-run on current source outstanding) | T4 strict load; provisioning parse (`refresh_market_rules.py --paper-state-dir`) refuses a mutated profile (existing test); profile hash in the manifest | T4, digest 5 | SPEC |
| 2 | Market-rules cache provisioning and refresh (provisioning approved 2026-11-16; cannot run from Claude's shell: no ccxt in the VM and Coinbase returns 403 through the proxy — runs on the Mac/server by Codex or the owner: `./.venv/bin/python -B scripts/refresh_market_rules.py --paper-state-dir <abs state dir> --venue coinbase --symbols BTC-USD`) | F11 steps 1-8; `rules_refresh.json` series; `market_rules.age_s` in every sized record | T1, digest 3 | SPEC |
| 3 | Market-data collection | fetch-health file streak 0 over 24 h; R6 records' `completed_prefix` advancing hourly; candle CAS objects present | release layout | NOT RUN |
| 4 | Publisher operation | snapshot mtime series (age ≤ 5 s distribution); F5b I/O fault restart; HTTP block → no exit; journald volume (BA-67) | T3 | SPEC |
| 5 | Runner and paper execution | ≥ 1 BUY and ≥ 1 exit; fills carry quote identity and fee 50 bps; sizing evidence; ledger reconciles to the cent | 1-4 | NOT RUN |
| 6 | Decision and order lifecycle recording | `replay_runner_decisions.py` 100%; intent → order → fill rows linked by client order id; refusals by reason (queries: `smoke_run_verification_queries_20261116.md`) | 5 | NOT RUN |
| 7 | Stop propagation | stop-acceptance rows A1-A7, A10-A12 offline; B1, B3, B4 on the server | T2, digest 14 | A: 3 PASS / 4 FAIL; B: NOT RUN |
| 8 | Restart and recovery | F1 (kill a process holding a position), F3 (reboot; reboot-after-stop = 0 units) | T2 (BA-71) | NOT RUN |
| 9 | Storage and replay integrity | `capacity.json` bytes/record and `df` delta; replay 100% after a restart; 26-week projection recomputed and compared with BA-59 options | T5 route (digest 6) | NOT RUN |
Exit criteria: rows 1-9 PASS with receipts in `docs/review_artifacts/smoke_run_<release>_<date>/`; Claude's
independent review record; owner sign-off. This milestone is pack step 1b; it precedes the version freeze and the
72 h commissioning (step 2), and it is the first time anything in the simulation executes.
Critical path from today: digest rows 3, 5, 6, 14 → Codex T1-T4 (≈ four cards) → Claude verification → server layout
(Codex, server) → the run (24 h) → verification. No step on this path is Claude-only except verification.

## Row 1 detail: profile validation — what existing tests already prove (queue Q67; 2026-11-16T08:2xZ; read, not run)
| Mutation class | Refused by | Test (existing) |
|---|---|---|
| live keys on (`execution.live_enabled`, `live_execution.armed`) | `_paper_target` → `_paper_only` | `tests/test_refresh_paper_market_rules.py::test_nonpaper_or_incompatible_layout_refuses_before_fetch` and `paper_profile_candidate_20261114/test_profiles.py::test_policy_mutation_refuses_provisioning_before_fetch` |
| paper policy weakened (`enabled: false`, `quote_currency: USDT`, `require_fresh_snapshot_quotes: false`, `use_ccxt_fallback: true`) | same | same (parametrised rows) |
| sizing/layout changed (`paper_entry_sizing: fixed`, `auto_select_best_venue`, two symbols) | same | same |
| path/link attacks (relative state dir, missing dirs, symlinked data/db/sidecars/config, hard-linked db) | `_existing_path` checks | `test_refresh_paper_market_rules.py` `bad` parametrisation (7 cases) |
| symbol scope (`""`, USDT pair, symbol outside the account, duplicates, trailing comma) | `_paper_target` symbol checks | `test_refresh_paper_market_rules.py` `symbols` parametrisation (6 cases) |
| corrupt / non-mapping YAML at the engine | **not refused today** (BA-60) | `test_t4_*` draft (FAIL on HEAD) |
| wrong profile hash vs manifest | nothing in code; procedure only | smoke-run evidence file 1 (hash list) |
So milestone row 1 is already covered for policy, path and scope mutations by provisioning-time tests; T4 closes the
engine-side gap; the hash comparison is procedural evidence.
