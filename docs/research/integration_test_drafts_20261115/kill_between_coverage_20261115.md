# Kill-between (crash-consistency) coverage: paper consumer and live path (substrate 4; queue Q24; 2026-11-15T19:4xZ)

Read, not run: `tests/test_crash_consistency_fault_injection.py` (live), `tests/test_paper_buy_lifecycle.py`,
`tests/test_paper_buy_fill_expiry.py`, `tests/test_pending_paper_exit_integration.py`, `paper_runner.py` 123-345.
Purpose: say what commissioning test F2 ("kill the paper runner just after a fill") already has as an offline
equivalent, and what is missing, before anyone writes new drafts.

## 1. Live path (substrate 4): DONE in substance
`test_crash_consistency_fault_injection.py` kills (SystemExit) at eight points — in submit; after submit before dedupe
mark; after dedupe before status write; after status write (reconciler converges); submit-unknown lookup; in canonical
fill accounting; after accounting before filled transition; multi-fill cursor edge — each followed by a restart against
the same SQLite stores. The backlog row "PARTLY DONE: live-path kill-between" can be closed to DONE for submit/fill/
reconcile/restart; what remains open on the live path is BA-28 (evidence-write failure counted as success), a
different item.

## 2. Paper consumer (`_consume_queued_intents_once`): BUY side covered, SELL side covered by R12, one gap
| Kill point | Covered by | Gap |
|---|---|---|
| after `eng.submit_order` writes the order/fill, before `_consumer_status(submitted)` | `test_crash_after_ledger_write_recovers_without_second_order_or_fill[new, filled]`; `test_submit_exception_after_commit_recovers_before_disposal`; `recover_paper_buys` on every entry (line 124) | — |
| restart with an aged unwritten buy | `test_restart_expires_unwritten_old_buy_with_receipt_and_alert` | — |
| SELL rejected/exception → pending exit retained and retried | `test_pending_paper_exit_integration.py` (R12: blockers, supersede, size, alert) | — |
| kill after a SELL fill before the intent status write | none found by name: a SELL has no `recover_paper_buys` analogue; on restart the intent is re-claimed and `submit_order` relies on client-order-id idempotence (R8 duplicate test covers the engine, not the consumer's restart path for sells) | **Draft D1** |
| kill inside `buy_selection_verdict` fence after `refuse_group_b_buy` wrote a receipt, before `finish_buy` | `recover_paper_buys` is called in the handler, not on the fence path (line 251-258 `continue`) | **Draft D2** |
| kill between the engine's fill and the decision journal / outcomes write (R6/0067) | not found | **Draft D3** (ties to F2's "fill persisted once; reconciliation clean") |

## 3. Drafts to write (REVIEW lane; same SystemExit mechanism as the live file)
- D1: seed a holding; queue a SELL; monkeypatch `_consumer_status` to raise SystemExit on the first `submitted`
  write after `submit_order` returned a filled order; restart `_consume_queued_intents_once`; assert one fill row,
  holding 0, intent ends `filled`, no second order.
- D2: Group B guard on; artifact mismatched; monkeypatch `finish_buy` to raise SystemExit; restart; assert the BUY
  ends `rejected`/`expired` once from the stored receipt, no fill.
- D3: kill in the capture writer after `apply_fill` committed; restart; assert ledger/fill present once and the
  decision journal either has the record or an explicit gap entry (`_append_runner` failure receipt), and
  reconciliation reports clean.
Pass-after conditions need no code change if the existing recovery already covers them; the drafts then become
regression tests for F2's offline half. Owner of the build: Codex; Claude verifies.
