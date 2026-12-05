# Legacy "Active Backlog" (REMAINING_TASKS.md items 1-30) reconciled against the current queues, 2026-11-15

Claude (Cowork), owner: "check the backlog for other possible tasks". Codex's 2026-11-15 handoff indexed these headings
without re-auditing their status; this does the status, item by item, from the current code and queues. Labels:
DONE (code or receipt SHOWN), SUPERSEDED (a current queue item or spec covers it), OPEN-UNOWNED (still true, no
current item), OBSOLETE (its premise no longer holds), MAINTENANCE (standing rule). Evidence is cited where checked
today; "not re-checked" means the label rests on the backlog text and the queues only. Nothing here starts work.

| # | Item (short) | Status 2026-11-15 | Evidence / where it lives now |
|---|---|---|---|
| 1 | ES paper evidence until the slow_daily gate | OPEN-UNOWNED | ES signal evidence stopped 2026-10-29; whether ES should run at all is not recorded (bot audit session 7 note). Owner decision. |
| 2 | manual ES performance decision after the gate | OPEN-UNOWNED | depends on 1 |
| 3 | shadow would-be-fill recorder | DONE (appears) | `_executor_submit.py` 112-253 `_record_shadow_would_be_fill(s)`; not re-tested |
| 4 | private lifecycle proof on a sandbox venue | OPEN-UNOWNED (live path) | `docs/EXCHANGE_SANDBOX_SMOKE.md` exists; no receipt found today; live-money substrate |
| 5 | launch evidence packet (restart, kill switch, reconcile, rollback) | SUPERSEDED for paper by the commissioning pack (R2-R12); OPEN for live | `commissioning_pack_20261114.md` |
| 6 | remaining PR #43 rebuild candidates | OBSOLETE/UNKNOWN | July-era; no current item references it; not re-checked |
| 7 | pullback_recovery Stage 0 proof | OBSOLETE | pullback variants FAIL before and after costs (`leader_pullback_study_20261012`, brief section 4) |
| 8 | keep composite/hybrid blocked | DONE as policy | composite v1 FAIL (E8); nothing advances it |
| 9 | short/context derivatives follow-through | SUPERSEDED by 14/15; deferred | read-only collection only |
| 10 | registry fails closed on unknown strategy | DONE | `strategy_registry.compute_signal` 58-68 returns `unknown_strategy`, hold (read 2026-11-14) |
| 11 | archive-first backtesting | DONE in practice | `research/multisymbol_baseline_v1/public_archive.sqlite` + `dataset.freeze.json`; replays read the archive; not re-checked as a general path |
| 12 | crypto-edge context strategies in the registry | PARTLY DONE | `funding_extreme` takes explicit context (registry 76-99); others not re-checked |
| 13 | crypto-edge paper qualification as high-risk gate | OPEN-UNOWNED | not re-checked |
| 14 | scheduled read-only OKX collection | DONE, operating | collector running (audit session 20), 733 cycles, 0 errors; no retention |
| 15 | derivatives/intraday read-only boundary | MAINTENANCE | standing rule |
| 16 | Hetzner host follow-through before state migration | SUPERSEDED by engineering item 2 (deployment, profiles, provisioning, R2/R3/R10) | |
| 17 | SCRIPTS.md / GOLDEN_PATH alignment | MAINTENANCE | guard test exists per the item |
| 18 | retired-family regression guard | MAINTENANCE | |
| 19 | advisor coverage classification | DONE 2026-07-03 | per the item |
| 20 | strategy-runner single-instance lock hardening | DONE (appears) | `_acquire_lock` uses `O_CREAT|O_EXCL` and `clean_stale_lock_file` (strategy_runner 272-277, read today); patch 0031's "two starters" proof not re-checked |
| 21 | sample-mode provenance from the data source | OPEN-UNOWNED | patches 0032-0034 not in code (inventory re-check 2026-11-15); the simulation uses `public_ohlcv_1h`, so low relevance to it |
| 22 | per-strategy governance configs | OPEN-UNOWNED, low | Group A profiles now give each account an explicit config (different route) |
| 23 | paper/gate event alerting | SUPERSEDED for the simulation by R3 (audit session 18: all eleven conditions present) | live/ES alerting still manual |
| 24 | stop and retirement criteria | PARTLY SUPERSEDED | R7 evaluation rules frozen 2026-11-14; project-level POP in AGENTS.md; live stop criteria not written |
| 25 | paper-to-shadow first-hour runbook | OPEN-UNOWNED (live path) | |
| 26 | widen the paper universe | SUPERSEDED by ED-002 (25 symbols) and Group B | |
| 27 | single-operator continuity and absence runbook | OPEN-UNOWNED, relevant now | the simulation, tracker and alerts all depend on one operator (this week's tracker run included); R3/R10 do not cover "operator unreachable for a month" |
| 28 | paper fee/PnL semantics | DONE | `paper_trading_sqlite.py` 1104 (fee-inclusive cost basis), 1223 `pnl_usd_semantics: net_of_fees` (read today) |
| 29 | market-quality guard defaults fail closed | OPEN-UNOWNED (live) | `market_quality_guard.py` 32-34 defaults still `max_spread_bps 500`, `require_bid_ask False`, `block_when_unknown False` (read today); the simulation uses strict snapshot quotes instead |
| 30 | govern dormant risk-based sizing | SUPERSEDED for the simulation by `available_cash_v1`; ES `decide()` sizing still dormant | |

## What this suggests, without re-ranking anything
- Candidates for the owner's attention that no current item owns: 27 (continuity runbook), 29 (live guard defaults),
  1-2 (whether ES runs), 25 (shadow runbook), 21 and 13 (provenance), 4 (sandbox proof).
- Everything else is done, superseded by the simulation work, or obsolete after the October research results.
- The Deferred Live-Money (19) and Hygiene (25) lists were not reconciled here; they are older and live-path.

## Deferred Live-Money Substrate backlog (REMAINING_TASKS.md 1-19), reconciled 2026-11-15T12:3xZ
Same labels. Live-path items stay deferred by the owner's standing restriction (no live trading); this only records
what the current code already satisfies so nothing is rebuilt.

| # | Item (short) | Status | Evidence |
|---|---|---|---|
| 1 | Decimal quantization at the order boundary | PARTLY DONE | precision increments from the venue (coinbase precision repair 2026-11-14), `decimal_value` in rules/validate, Decimal cash sizing; LP-13 (rounding checked against stored rules); full end-to-end migration not shown |
| 2 | trading config fails closed | PARTLY DONE | `load_user_yaml(strict=True)` path; sizing/slot code refuses malformed config; a broad-handler sweep not shown |
| 3 | typed retry classification, verify by client order id | DONE (appears) | LP-02 (`exchange_client.py` 160-235: dedupe store, submit_unknown, remote check) |
| 4 | crash-consistency tests for submit/fill/reconcile/restart | DONE for the live path (8 kill points, `test_crash_consistency_fault_injection.py`, read 2026-11-15); paper consumer: 3 draft gaps D1-D3 (`integration_test_drafts_20261115/kill_between_coverage_20261115.md`) | R8/R12 atomicity and recovery tests (2026-11-03); live-path kill-between-writes not re-checked |
| 5 | server deployment units | SUPERSEDED by engineering item 2 (R2 unit composition, INCOMPLETE) | |
| 6 | loop metrics and dead-man alerting | SUPERSEDED for the simulation by R3 (status age > 600 s) and R10 heartbeats (stopped); live loop still open | audit session 18 |
| 7 | state-store consolidation decision | DONE 2026-07-04 (record written) | per item text; multi-store risk accepted |
| 8 | backup/restore drill | SUPERSEDED by R10 (STOPPED) | `docs/FULL_STATE_BACKUP_RESTORE_DRILL.md` |
| 9 | evidence-write failures surfaced, refuse after threshold | OPEN (live) | BA-28: a failed daily-loss write counts as success; patch 0076 not in code |
| 10 | config authority consolidated | DONE as a decision | `docs/CONFIG_AUTHORITY_DECISION.md`; migration state not re-checked |
| 11 | clock/venue-time sanity | DONE | `live_intent_consumer.py` imports and calls `check_venue_clock` (line 16, 354) |
| 12 | server secrets and rotation model | OV-01 RESOLVED 2026-11-15 (no values ever committed; `repo_security_audit_20261115`); SEC-01 untrack pending approval | |
| 13 | supply-chain verification in CI | OPEN → SEC-02 MEDIUM (2026-11-15): no SHA-pinned actions, 10/14 workflows without `permissions:`, 0 hashes in pinned requirements | `repo_security_audit_20261115` |
| 14 | operator action audit coverage | PARTLY DONE | `operator_event_journal` used by auth and config saves (audit session 16) |
| 15 | execution-cost research | SUPERSEDED by E1 (engineering item 6) | |
| 16 | ai_engine router hook error path | DONE | per item text (fixed; do not repeat) |
| 17 | resume-hard live governance | DONE | `resume_gate.py` 18-48 never writes `live_enabled`, needs a ceremony (read 2026-11-15) |
| 18 | intent TTL on live/shadow consumers | DONE | `check_intent_age` in `live_intent_consumer.py` (line 17, 319) |
| 19 | no hardcoded reference-price fallback (paper) | DONE | accepted for the paper engine per item text |

Still open on the live path and unowned: 9 (BA-28 / 0076), 12 (OV-01, owner), 13 (CI gate), the live halves of 1, 2, 4, 6.
The 25-item "Structure and Research Hygiene" list is housekeeping and was not reconciled.

## Deferred Structure And Research Hygiene (REMAINING_TASKS.md 1-25), heading-level reconciliation 2026-11-15T12:3xZ
Housekeeping; none gates the simulation. Items that intersect current findings are marked; the rest are "not
re-checked, still housekeeping".

| # | Item (short) | Note |
|---|---|---|
| 1, 2, 8, 9, 10, 15 | stubs, twin modules, three paper execution surfaces, dormant discovery modules, orphan stores, companion repo | housekeeping; audit coverage ledger (130 rows) already labels most of these modules "unused" or "cited only"; `core/` and `paper_trader` (session 14) are examples of 8 |
| 3 | walk-forward archive proof | folded into Active 11 (done) |
| 4 | `ws_*` streaming surfaces | housekeeping, intraday deferred |
| 5 | backtest-to-paper fill parity test | parity guard added 2026-07-04 per text; exit-parity audit (2026-10-31) is the research counterpart |
| 6 | `synthetic_mid_ohlcv` branch | known: the default signal source is one-second synthetic bars (C-06, exit-parity audit); the simulation profiles set `public_ohlcv_1h` |
| 7 | paper-ledger invariant tests around `apply_fill` | R8 exit accounting and account reconciliation tests (2026-11-03) cover the transaction; item text predates them |
| 11 | promotion-gate library | housekeeping |
| 12, 19 | product objective triage; repo identity wording | superseded by `docs/PRODUCT_VISION_20261113.md` (two objectives; "lab" framing is the owner's call) |
| 13 | candlestick research behind gates | standing policy |
| 14 | dashboard page wiring | product backlog; session 16 covered only control surfaces |
| 16 | risk-tiered governance lanes | partly in AGENTS.md (high-risk triggers, cross-review, quality-gate proposal pending) |
| 17 | `CORE.md` operational core | `docs/CORE.md` exists (listed in docs/); not re-checked for currency |
| 18 | protect operator attention; cap review churn | relevant: today's register shows review loops are the main cost (O-155..O-177); the self-check rule added 2026-11-14 is the first measure |
| 20, 21 | AI copilot governance; operator briefing agent | deferred per the product vision (AI engine/copilot after the research architecture) |
| 22 | permanently ignored CI tests | open, low; `docs/CI_IGNORED_TEST_POLICY.md` exists |
| 23 | retention policy for stores | relevant now: the market-context collector grows 1.3-4.8 MB/day with no pruning (O-189 correction; `collector_storage_20261115`), and the simulation journal projection is 54-58 GiB vs 33 GB free (BA-59); the simulation's 26-week disk projection is a commissioning criterion |
| 24 | scheduled loss-replay ritual | partly covered by the weekly POP status task; no replay ritual |
| 25 | stock-options requirements | out of scope by the owner's crypto focus |

Closing the sweep: 74 legacy items read at heading level (30 + 19 + 25). Open and unowned with current relevance:
Active 27 (continuity), 29 (live guard defaults), 1-2 (ES campaign), Live 9 (BA-28), 12 (OV-01), Hygiene 23 (retention).

## Sweep 2026-11-15T19:35Z (queue Q21): further SAFE items for Claude, in order
- Q22 Hygiene 22: audit the permanently-ignored CI tests (`ci-ignored-tests.yml`, `docs/CI_IGNORED_TEST_POLICY.md`): which tests, why, whether any covers simulation paths.
- Q23 Active 21: sample-mode provenance (patches 0032-0034 not in code): assessment in the BA-28/0076 pattern; does the simulation profile rely on it.
- Q24 Substrate 4: live-path kill-between test drafts (submit/fill/reconcile/restart) in the integration-draft pattern (REVIEW).
- Q25 Substrate 2: inventory of broad exception handlers on the config-load path (fail-closed audit).
- Q26 Hygiene 17: `docs/CORE.md` currency check against the current runner/engine entrypoints.
- Q27 Hygiene 24: loss-replay ritual design (read-only; uses the R6 replay).
