# Commissioning evidence pack: template and status (spec section 9)

Revision 2026-11-15: step-1 offline rows filled from receipts (Claude, plan item 10).

Claude (Cowork), 2026-11-14, owner direction "begin working on all recommended supporting tasks" (support for Codex's
workload, area A5). This is the checklist Codex fills when the owner authorises commissioning. It changes no rule of the
frozen spec v2; where it quotes a test, the spec's wording governs. Status column: SHOWN from `docs/PROJECT_STATE.md`
engineering item 2 and the work log as of 2026-11-14T18:50Z; self-checked, not independently verified.
Bot relation: BOT_RULES (the simulation runs the bot's code). Nothing here authorises a start, a deployment, R10 or a
market-data run.

## 0. Gate before anything below (owner decisions, all open)
| Decision | Why it blocks | Recorded where |
|---|---|---|
| R10 stopped 2026-11-12T04:48:51Z: keep the spec and resume R10 with limits, change the spec, or run an unofficial trial | Section 9 step 1 requires R10; step 2 requires "a backup was restored" | work log 2026-11-12/13; stopped_held_tasks_20261113 |
| Activation profile approval (nine candidate profiles, `paper_profile_candidate_20261114/profiles/`) | No account can start without its `user.yaml` | PROJECT_STATE item 2, 2026-11-14T12:02Z |
| Market-rules cache provisioning on the server (a market-data run; command exists: `scripts/refresh_market_rules.py --paper-state-dir`) | Cash sizing refuses every BUY without fresh rules (6-hour TTL) | item 2, 2026-11-14T05:15Z; BA-50; Claude 2026-11-13T23:54Z |
| Server access scope for deployment (last read-only preflight 2026-11-14T12:44Z exceeded its wording, O-165) | Every step below runs on the server | work log 2026-11-14T12:49:17Z |
| Codex verification of BA-40 to BA-51 (BA-44 fixed by 0067; BA-51 patch specified) | Audit findings on the simulation path | bot_audit README sessions 9-13 |

## 1. Step 1: build and test. R1-R10 and R12 implemented; every acceptance test passes
Offline rows filled 2026-11-15 by Claude from the review receipts under `docs/review_artifacts/` (SHOWN: counts and
dispositions as written there; Claude did not re-run any suite). "Source accepted" means a separate GATE accepted the
source on synthetic tests; it is not an operations result. Operations column stays NOT RUN until the server work.
`cbp_debug` no longer appears in `services/` (grep 2026-11-15).

| R | Acceptance tests (spec) | Source status and receipt (SHOWN) | Operations | Still to attach at commissioning |
|---|---|---|---|---|
| R1 cooldown lockout | restart keeps the count; stop-loss fills during cooldown; cooldown wall-clock in manifest | ACCEPTED_WITH_RISK 2026-11-03; `paper_simulation_r1_20261103/`: 77 R1 cases + 12 reviewer probes passed; 37 integration cases failed before the fix; patches 0001/0002 originals and SHA256.json sealed | NOT RUN | manifest line `cooldown_loops x 15 s`; restart test on the server |
| R2 restarts and one stop | kill -9 each process kind, reboot, crash loop stops and alerts, second copy refused, stop-all in 1 min | INCOMPLETE: 2026-11-04 policy renderer REJECTED (O-72); 2026-11-11 unit composition accepted but renders 0 units until a backup role exists (`group_a_unit_composition_20261111/`) | NOT DEPLOYED | unit files + hashes, systemctl output, kill/reboot timings, stop-all transcript |
| R3 alerts | each condition triggered once, owner confirms, date and channel | INCOMPLETE: review-only renderer names `scripts/run_group_a_alert.py watch <release>`; no startup directive; no send tested | NOT DEPLOYED | per-condition table with owner confirmation; **BA-61 one finding per cycle (≥ 4 min for nine); BA-62 single channel, no alerter liveness; BA-64 one manual test send before the 72 h run** (session 23, 2026-11-15) |
| R4 freshness | publisher stop, stale candles vs fresh quotes, gapped/zero data | three bounded source repairs ACCEPTED_WITH_RISK 2026-11-03/04: `paper_candle_freshness_r4_20261103/` (480 passed / 1 deselected; buy guard and TTL), `paper_market_data_r4_20261103/` (483 passed; 52 reader + 18 adversarial + 13 caller cases by reviewer), `paper_missing_price_valuation_r4_20261103/` (241 passed; 58 reviewer cases). Full R4 INCOMPLETE (publisher operation, per-account cache provisioning: `paper_market_rules_refresh_20261113/` command exists, never run) | NOT RUN | decision records with candle time/completeness, quote age, bid/ask; refusal reasons |
| R5 debug line | 100 loops, no `/tmp/cbp_debug.txt`; log cap; replay identical | ACCEPTED 2026-11-04T14:10Z after one REJECTION (O-69/70/71): debug write removed, bounded opt-in logs, 100-turn parity, 41 focused + 13 reviewer passes; `cbp_debug` absent from `services/` (SHOWN 2026-11-15) | NOT RUN | `ls /tmp` after 100 loops on the server; log sink ownership |
| R6 inputs saved, replay reproduces | every decision reproduces action, reason incl. filter, indicators, exit conditions, rule; 26-week size in manifest | ACCEPTED_WITH_RISK 2026-11-03 with R9 after O-47 correction; `paper_simulation_r6r9_20261103/`: 643 passed over 30 files; capacity_model.corrected.json gives the 26-week size estimate | NOT RUN | replay report N/N on the server; measured archive growth per day |
| R7 evaluation rules | section 7 approved before the start | DONE: owner-approved and frozen 2026-11-14T12:35Z (`evaluation/approval_20261114/`, SHA256SUMS) | n/a | the frozen section's hash in the manifest |
| R8 order lifecycle | expire unfilled buy at 120 s with alert; late sell filled and recorded; duplicate client ID one fill; 5-minute reconciliation | three stages 2026-11-03: buy lifecycle ACCEPTED_WITH_RISK (`paper_buy_lifecycle_r8_20261103/`, 356 reviewer cases incl. 8 probes; an interrupted author selection of 286 passed / 4 failed was corrected before review); exit accounting ACCEPTED_WITH_RISK after O-50 (`paper_exit_accounting_r8_20261103/`, 93 cases; 788 passed / 1 fixture failure on 32 files); account reconciliation ACCEPTED_WITH_RISK, owner-accepted with risk (`paper_account_reconciliation_r8_20261103/`, 546 passed) | NOT RUN | order rows with created/picked-up/final times; reconciliation log |
| R9 exit conditions recorded | synthetic path with stop, trailing and signal true: all recorded, stop acted on; on/off same actions | with R6 above | NOT RUN | decision record sample; on/off diff |
| R10 heartbeats and backups | section 8 tests | STOPPED by owner 2026-11-12T04:48:51Z. Offline pieces accepted: bundle (`group_a_backup_bundle_20261111/`), acquisition bridge (`group_a_backup_acquisition_20261111/`, 155 focused), prefix (`group_a_backup_prefix_20261112/`); native run attempts failed SIGABRT (`group_a_backup_native_20261112/`) | NONE | owner's provider accounts; 13 checks; restore log |
| R12 stuck exits retried | stop-loss fills during cooldown, after an injected refusal, while quotes are stale; never twice; superseded at zero holding | ACCEPTED_WITH_RISK 2026-11-03 (`paper_simulation_r12_20261103/`: 183 atomicity/integration cases + 8 reviewer probes; 487 passed / 397 passed runs recorded) | NOT RUN | the three blocker tests on the server; duplicate-send test |
| BA-44 / 0067 outcome path | (not an R; blocks the runner at first fill under the unit layout) | ACCEPTED_WITH_RISK 2026-11-13 (`paper_outcomes_0067_20261113/`; 95 passed / 1 unrelated fixture failure) | NOT RUN | first-fill survival on the server |
| Eng 1 multi-coin runner (patch 0004) | per-symbol decision/exit/order path | ACCEPTED 2026-11-03 (`multisymbol_runner_repair_20261103/`: 28 integration cases; 5 of 6 new regressions fail before) | NOT RUN | three-coin account not in Group A (one coin per account), so covered only if a multi-coin account is ever run |

Source added 2026-11-13/15 and accepted with risk, all default-off (receipts: `paper_cash_sizing_20261113/`,
`group_b_slots_20261113/`, `paper_market_rules_refresh_20261113/`, `coinbase_precision_shared_20261114/`,
`paper_account_currency_20261114/`, `paper_profile_candidate_20261114/`, `exit_unblocked_variants_20261114/`,
`ed002_sixteen_integration_20261115/`): their activation needs the profile approval in section 0 and, for Group B, the
BA-51 decision and BA-54's end-to-end coverage at commissioning.

Profile validation before first start (added 2026-11-15, BA-60): run `scripts/refresh_market_rules.py --paper-state-dir <state> --venue coinbase --symbols <SYM-USD>` (strict profile parse + rules provisioning) for every account before its paper runner's first start; a paper engine started on a corrupt profile certifies a USDT/10,000 ledger from defaults (fix: `strict=True`, Codex).

Also required by section 9 step 1: the evidence pack lists versions (Python, SQLite, ccxt, systemd: preflight 2026-11-14
showed Python 3.12.3, SQLite 3.45.1, ccxt 4.5.48, systemd 255 on the sampled host) and configuration hashes (each
account's `user.yaml` without secrets; presets; frozen spec section 7; the strategy source files).

## 1b. Step 1b (proposed 2026-11-15, pending owner conflict #4 in `simulation_readiness_20261115/route_vs_pack_reconciliation_20261115.md`): 24-hour single-account smoke run
One release string, one account (breakout-default-btc), publisher + strategy runner + paper runner + refresh timer, public GETs only, no R2/R3 required. Evidence: status cadence, decision journal replay 100%, at least one BUY and one exit reconciled to the cent, sizing evidence with `market_rules.age_s`, BA-59 measurements (bytes/record, CAS bytes, journald bytes, R1 sleep skips, `df`). Any source change it causes is folded in before the step-2 version freeze. Evidence template: `smoke_run_evidence_template_20261116.md`.

## 2. Step 2: 72-hour commissioning on the server (all Group A accounts and services, version to be frozen)
Record start/end UTC, the commit hash under test, and for each failure test: UTC injected, what happened, UTC recovered,
which R it exercised, alert time and owner confirmation.

| # | Failure test (spec) | Expected (R) | Pass evidence |
|---|---|---|---|
| F1 | Kill an account process holding a position (seed a commissioning test account if none holds one) | back within 1 min; cash, holdings, entry price, peak, hours held, order history unchanged (R2) | pre/post state diff = none; restart time |
| F2 | Kill the paper runner just after a fill | fill persisted once; no duplicate; reconciliation clean (R8, R12) | fill rows; reconciliation log |
| F3 | Reboot the server | every account back within 5 min, state unchanged (R2) | boot log; per-account status times |
| F4 | Cut the network for 10 minutes | buys refused, exits pending then filled on recovery, alerts (R4, R12, R3) | refusal reasons; pending exit fill time |
| F4b (added 2026-11-15, BA-68) | Slow-but-up venue: delay one `fetch_ticker` response by 6 s for 2 minutes (proxy or monkeypatched exchange on the server copy) | snapshot age exceeds 5 s → every account refuses BUYs `stale_quote`, pending exits wait; snapshot recovers within one poll after the delay ends; the watcher raises `quote_stale` for all nine and clears them | refusal reasons with timestamps; watcher findings with first_seen/clear times |
| F5 | Stop the market-data publisher | buys refused; pending exit fills on restart; both alerted (R4) | as F4; delivery-time expectation (BA-61): with one finding sent per 30 s cycle, nine simultaneous findings reach Slack within ≤ 5 min; record first and last receipt times |
| F5b (added 2026-11-15, BA-57) | Inject one failed status fetch into the running publisher | publisher survives or R2 restarts it within 1 minute; gap recorded and alerted | publisher log, restart time |
| F6 | Submit a duplicate order | one fill (R8) | order rows |
| F7 | Fill a test disk or simulate a write failure | failure recorded, alert; no silent drop (R3, R8) | alert record; ledger integrity |
| F8 | R12 three blockers on a commissioning test account: cooldown; refused stop sell; stale quotes | stop-loss fills in each (R12, R1) | three fill records with reasons |
| F9 (added 2026-11-15, BA-55) | Dashboard started against a non-account state directory only; account profile files read-only to the dashboard user; attempt a profile save from the dashboard | no account `user.yaml` changes (R6 settings hash unchanged) | before/after hashes of the nine profiles |
| F10 (added 2026-11-15, BA-58) | Run the R2 one-stop command; separately press the dashboard's "stop everything" | the one-stop command stops every account within 1 minute (R2); the dashboard button either does the same or is documented as not covering the accounts | per-account stop times; dashboard result payload |
| F11 (added 2026-11-15, blocker #1) | Age one account's `market_rules_cache` row past 6 h (set `updated_ts` back), then let the refresh timer fire (or run the refresh service once); inject one fetch failure on the following cycle | before refresh: sized BUY refused `market_rules_stale_or_future`; after refresh: next loop sizes a BUY; after the injected failure: the valid row is kept (not overwritten inactive), `rules_refresh.json` shows `consecutive_failures=1`, no alert yet; second failure alerts `RULES_REFRESH_FAILING` | refusal reason, decision record with `market_rules.age_s`, status file, alert record |
| F10c (added 2026-11-16) | Soft stop: set `safety.read_only_mode: true` in one account's profile on the host (unit keeps running) | the account's next BUY and SELL intents are refused `master_read_only` (BA-04 fence), status and decision journal keep recording, the watcher raises `order_refused`; revert → orders resume without restart | refusal rows, journal continuity, finding |
| F13 (proposed 2026-11-16, from the launch checklist's drill 3.6; BA-72) | Rollback: stop target; `restore_to_new` the stopped state into `state/<new-release>`; start `<new-release>` on the previous source | all accounts back within 5 min; ledger hashes equal the stopped copy; decision journals continue with new session ids | unit listing, source/ledger hashes, first journal records |

Pass criteria (all must hold; record the measured value next to each):
- decisions recorded in at least 99% of loops outside the deliberate failures (per account: loops expected, recorded);
- data stayed fresh (max quote age, max candle gap, outside failures);
- each failure behaved as R1-R10 and R12 require and its alert reached the owner (table above complete);
- ledgers reconcile to the cent (per account: cash + holdings x mark vs fills and fees);
- replay matched 100% of the 72 hours' decisions (R6 replay report);
- a backup was restored (R10; blocked while R10 is stopped);
- memory stayed under 70% (peak sampled every 5 min) and projected disk for 26 weeks under 60% (measured growth x 182 / disk size);
  **BA-59 (2026-11-15): the R6 capacity model projects 56.5-57.8 GiB of journals for nine accounts against 33.46 GB free; this criterion cannot pass without a decision on disk size or journal format before commissioning.**
- commissioning trades excluded from the evaluation (list their order IDs).
Any failure: fix, then restart commissioning from zero (record the attempt number).

Command checklists for F3, F5b and F10 (2026-11-16): `commissioning_procedures_f3_f5b_f10_20261116.md`.

## 3. Step 3: independent review
Reviewer other than the builder (AGENTS.md "Cross-review"): code changes since the last accepted hashes, this pack, the
commissioning report. Record reviewer, UTC, disposition, residual risks.

## 4. What this pack does not do
It does not resolve any decision in section 0, does not make any INCOMPLETE row complete, and does not substitute for
the owner's approval to start. Rows marked "not run" are unknown until run; a passing synthetic test is not a passing
commissioning test.
