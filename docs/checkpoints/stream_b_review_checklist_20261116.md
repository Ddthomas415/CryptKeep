# Stream B: independent verification checklist for Codex branches T1-T5 (Claude; 2026-11-16T00:3xZ)

Applies AGENTS.md "Self-check before review" and "Authority and scope". A branch is VERIFIED only when every line below
is answered with evidence in the review record (`docs/review_artifacts/<task>_<date>/`); otherwise it is returned with
the failing line named. Claude never edits the branch; corrections go back to Codex. Nothing is merged or deployed by
either agent.

## Before reading the diff
1. Task card present and matches the register row (T#, BA ids, failure matrix rows listed).
2. Branch base is the reviewed HEAD (`git merge-base` = a167d88c6 or the later owner-approved base); no unrelated files.
3. `SOURCE_SHA256SUMS` for every changed production file; before/after copies preserved.

## Fail-before / pass-after (the core)
4. For each failure-matrix row: the named test, its FAIL output on the base, its PASS output on the branch — both
   attached as pytest XML or log, not described. Rows without a test say why.
5. Claude's own verification draft for the task (`integration_test_drafts_20261115/test_t1_t5_verification_draft.py`,
   plus the three earlier drafts) run by Claude on the branch; expected PASS. If an interface name differs from the
   draft, Claude adjusts the draft (recorded), never the implementation.
6. The full suite for the touched packages run by Codex (`make test-fast` or the targeted selection) with counts; any
   new skip or deselect is named and justified.

## Scope and safety
7. No live-path behaviour change unless the card says so (T1: `keep_valid_on_failure` default False; T4: strict load
   only in the two named functions; T3: no change to `assess_paper_quote` semantics; T5: envelope hash still over the
   plaintext payload; T2: argv comes from the renderer, never typed).
8. No credential, network, server, Docker or `.env` touch; no new dependency; no print of configuration or provider
   text in logs (BA-67 pattern).
9. No widening by inference: the card's "out of scope" lines are respected; anything found along the way is parked.

## Task-specific checks
| Task | Claude verifies in addition |
|---|---|
| T1 | status table schema; reason-code vocabulary fixed; existing `test_refresh_paper_market_rules.py` and `test_market_rules_validation.py` unchanged and green; timer/unit text has `Persistent=true`, lock inode kept; Group B symbol source documented |
| T2 | `scripts/run_group_a_ctl.py` refuses an invalid release; reports per unit; `op.py` `precedence` list updated and its allowlist test (`test_dashboard_operator_run_op_allowlist.py`) green; BA-71: target `[Install]` removed or stop procedure disables; BA-70: timeouts sum ≤ 60 s (unit-graph draft passes 5/5) |
| T3 | `timeout` passed to ccxt and `close()` called; one `fetch_tickers` (or bounded concurrency); no stdout under the entrypoint; BA-57 I/O retry bounded with a consecutive-failure exit so R2 still restarts; snapshot `ts_ms` semantics unchanged for the readers |
| T4 | `ConfigLoadError` propagates to the unit (exit non-zero, no partial ledger); BA-56 either fail-closed or explicitly documented as advisory in the card |
| T5 | `replay_matches` 366/366 on `corrected_synthetic_hours`; old-format journals still readable (reader accepts both layouts) or a migration note; measured bytes/record on the demo stream attached |

## Result record
`INDEPENDENT_REVIEW.md` in the receipt folder: ACCEPTED / ACCEPTED_WITH_RISK (risk named) / RETURNED (line number of
this checklist that failed), with UTC time, branch SHA and the hashes checked. Register row moves to VERIFIED only on
ACCEPTED or ACCEPTED_WITH_RISK.
