# Market-rules cache refresh: implementation specification for Codex (owner priority, 2026-11-15)

Status: PROPOSED spec; nothing built. Priority: HIGH simulation task; closes readiness-audit blocker #1 and
commissioning-pack test F11 (added 2026-11-15; the pack's F9 is the dashboard test, O-190); must be in the first end-to-end readiness checklist (`simulation_readiness_20261115`, step 1).
Author: Claude (Cowork). Checked HEAD a167d88c6.

## 1. Problem, as shown in code
- `paper_cash_entry._cached_rules` (76-102) refuses when `now - updated_ts > DEFAULT_TTL_S` (6 h, `markets/rules.py` 10)
  or when the row is not `active`. It never refreshes ("Read only this account's existing public metadata; never
  refresh it"). The runner's sized BUY therefore refuses from hour seven after the last refresh; protective exits are
  unaffected (`test_sizing_refusal_does_not_block_a_protective_exit`).
- The only refresh path is the operator command `scripts/refresh_market_rules.py --paper-state-dir <state> --venue coinbase
  --symbols <SYM-USD>` (Codex, 2026-11-13, accepted with risk; validates state, config policy and symbol scope before
  any fetch; writes only that account's `data/execution.sqlite`).
- Nothing schedules it: `render_group_a_policy` names publisher/watcher/backup only; `render_group_a_account_units`
  composes strategy/paper roles only (draft test `integration_test_drafts_20261115` fails on this).
- Failure semantics today: `fetch_and_cache` (`rules.py` 12-47) upserts an **inactive** row on any fetch exception,
  overwriting a still-fresh valid row. A transient Coinbase error at refresh time therefore disables sizing at once,
  not at TTL expiry; the next successful refresh repairs it. Codex's README calls this "legacy failure-to-inactive
  caching, preserved".

## 2. Requirements (owner, 2026-11-15) → design
| Req | Design |
|---|---|
| Automatic refresh before expiry | One systemd **timer+service pair per release**, `<prefix>-rules-refresh.timer` / `.service`, `OnBootSec=2min`, `OnUnitActiveSec=2h`, `RandomizedDelaySec=5min`, `Persistent=true`. 2 h cadence gives three attempts inside the 6 h TTL. The service runs a new `scripts/run_group_a_rules_refresh.py <release>` that iterates the nine Group A account state dirs (and Group B's when enabled) and calls the existing `_refresh_paper` per account with that account's symbol(s): Group A fixed `<ASSET>-USD`; Group B the selected plus still-held coins from the account's `group_b_selection` state. |
| Fail-closed if refresh fails | Keep the sizer's refusal unchanged (stale or inactive → no BUY). **Change `fetch_and_cache` paper path only**: on fetch failure do **not** upsert the inactive row when a valid row exists; instead write a failure record to a new `market_rules_refresh_status` table (`venue, symbol, attempted_ts, ok, reason_code, consecutive_failures`). The valid row then ages out at TTL as designed; the system is fail-closed on time, not on the first transient error. The legacy live path keeps today's behaviour (out of scope). |
| No stale cache silently treated as valid | Already enforced by `_cached_rules` (`0 <= epoch - stamp <= TTL`, `active is True`, identity and mode checks). Add: the refresh service refuses to report success unless `_cached_rules` re-reads the persisted row (already in `_refresh_paper`: `persisted_rules_mismatch`). Add a runner-side evidence field `market_rules.age_s` to every sized decision record so replay can prove freshness. |
| Monitoring and alerting | The service writes `<state>/runtime/status/rules_refresh.json` per account (`last_success_ts, last_attempt_ts, consecutive_failures, symbols`). The Group A watcher (`run_group_a_watcher`) adds one check: alert `RULES_REFRESH_STALE` when `now - last_success_ts > 4 h` (two missed cycles) and `RULES_REFRESH_FAILING` when `consecutive_failures >= 2`; both routed through the existing alert path; `OnFailure=<prefix>-failed@%n.service` on the refresh service as for other units. |
| Tests for refresh failures and recovery | (a) unit: fetch failure with a valid row leaves the row untouched and records the failure; (b) unit: fetch failure with no row still writes nothing usable (sizer refuses `market_rules_missing_or_ambiguous`); (c) unit: status file written on success and on failure; (d) integration (draft exists): roster contains the refresh unit and timer; (e) integration: age a cache past 6 h, run the refresh service against a tmp state dir with a stubbed fetch, assert the next runner loop sizes a BUY (pack test F11); (f) watcher alert fires at 4 h and clears after a success; (g) recovery: two failures then a success resets `consecutive_failures` to 0. Each row of the failure matrix is tested fail-before / pass-after per AGENTS.md "Self-check before review". |
| No duplicate refresh processes | Timer semantics (one instance per unit); the service takes `flock` on `<release-state>/support/rules_refresh.flock` (same pattern as `publisher_lock`, keeping the inode); the operator command gains the same lock so a manual run cannot overlap the timer; a second instance exits 0 with `reason=already_running` (not a failure alert). |

## 3. Explicit non-goals
No change to `_cached_rules` or `size_paper_entry` semantics; no credential, quote or balance calls (the Coinbase products
endpoint is public); no live path change; no change to the 6 h TTL (shortening it is a separate decision).

## 4. Unit fragments (review metadata, not startable)
```
[Unit] Description=CryptKeep Group A market-rules refresh   [Timer] OnBootSec=2min OnUnitActiveSec=2h
[Service] Type=oneshot User=cbp-ga-support                 RandomizedDelaySec=5min Persistent=true
ExecStart=/usr/bin/env -i PATH=/usr/bin:/bin CBP_RELEASE=%i <source>/.venv/bin/python -B <source>/scripts/run_group_a_rules_refresh.py <release>
ReadWritePaths=/srv/cryptkeep/state/<release>   ProtectSystem=strict ProtectHome=yes NoNewPrivileges=yes
```
The service user needs write access to each account's `data/execution.sqlite` (today each account unit runs as its own
`cbp-ga-*` user; the refresh user must be in a shared group with mode 0660 on the DB and its sidecars, or the refresh
runs as a per-account instance `<prefix>-rules-refresh@<account>.service`). Codex to decide; per-account instances
avoid the shared-group change and keep the state-isolation argument intact.

## 5. Failure matrix for the task card (AGENTS.md rule 2)
| # | Failure | Expected | Test |
|---|---|---|---|
| 1 | Coinbase products endpoint unreachable at refresh | valid row kept; status failure; alert at 2nd failure | (a), (c), (g) |
| 2 | Endpoint returns a product with `trading_disabled` | inactive row written (real state), sizer refuses `identity_or_mode` | existing + (a) |
| 3 | Timer missed (host asleep/restart) | `Persistent=true` runs on boot; age alert covers the gap | (f) |
| 4 | Two refreshes overlap | second exits `already_running` | lock test |
| 5 | Refresh writes to the wrong account DB | `_paper_target` scope checks (existing) refuse | existing tests |
| 6 | Clock skew makes `updated_ts` future | sizer refuses `stale_or_future` (existing) | existing |
| 7 | Group B rotation changes the symbol between refreshes | refresh reads the account's selection state each run | new unit test |

## 6. Acceptance for the readiness checklist
The smoke run (readiness route step 3) must show, in the account's journals: one refresh success per ≤2 h, a decision
record with `market_rules.age_s < 21600` at hour 7+, and the watcher status with `RULES_REFRESH_*` clear.
