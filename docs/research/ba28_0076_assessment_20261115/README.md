# BA-28 / patch 0076 assessment (Claude, 2026-11-15, queue Q5). Live fill sink: a failed daily-loss write counts as success.

Status: investigation complete; patch verified to apply cleanly to HEAD (check only, nothing applied); implementation
and independent review need the owner's approval (live path, HIGH trigger under AGENTS.md; U-09). Bot relation:
BOT_RULES (live journal / risk accounting).

## The defect, re-read in HEAD today (SHOWN)
1. `services/journal/fill_sink.py` 147-152 calls `RiskDailyDB.apply_fill_once(...)` and ignores its return value.
   `apply_fill_once` (`services/risk/risk_daily.py` 214-266) returns `False` both when the fill was already applied
   (IntegrityError on the PK, the harmless case) and when any other error occurred after rollback (lines 258-263,
   logged, no raise). A failed write therefore leaves the fill out of today's realised loss, nothing raises, the
   `risk_sink_failed` flag is not written, and `place_order` keeps placing orders. BA-28 (bot audit session 2);
   first found 2026-10-05 (`fill_sink_loss_lock_review_20261005.md`, P2).
2. `_write_risk_sink_failed` (`fill_sink.py` 20-30) writes the flag under `data_dir()` without creating the directory;
   on a fresh state directory the flag write itself raises and no flag is left.
3. `storage/execution_store_sqlite.py` 471-479: a fill with `pnl == 0` (the buy that opens a trade, a break-even
   close) takes the "profit" branch and **resets the consecutive-loss count** (`reset_on_profit`), so the per-symbol
   loss lock could never pass a count of 1 across ordinary round trips.
All three are still present; `risk_daily_apply_not_recorded` appears nowhere in `services/` (grep).

## What 0076 does (patch extracted from the rev88 bundle, copied here; sha256 above)
- `fill_sink.py`: keeps the return value; if not applied now **and** `fill_applied(venue, fill_id)` is false, raises
  `RuntimeError("risk_daily_apply_not_recorded")`, which the existing `except` turns into the flag write and a
  `risk_daily_apply_failed` result (fail closed). Creates the flag's directory first.
- `risk_daily.py`: adds `fill_applied()` (a read of `risk_daily_fills`).
- `execution_store_sqlite.py`: `pnl == 0` records the event without changing the count or the lock.
- New `tests/test_symbol_loss_lock_counts_closing_fills.py` (265 lines).
- Replaces 0059 (same defect, earlier form). Review status in the inventory: READY_FOR_INDEPENDENT_REVIEW (Claude's
  statement in October, never reviewed by Codex).

## Rebase check (SHOWN, 2026-11-15T19:0xZ)
`git apply --check --exclude='docs/work_log/*' 0076.patch` against HEAD a167d88c6: applies cleanly (the three source
hunks and the new test file; the work-log hunk excluded). Nothing was applied; the working tree count is unchanged.

## Relevance
- Live path only. The paper simulation uses `paper_trading_sqlite` and the paper engine, not `fill_sink`/`RiskDailyDB`,
  so this does not gate the simulation.
- Before any live or capped-live operation it is a blocker (HIGH): the daily-loss limit is the control that the owner
  relies on to stop a losing day, and today a write failure silently disables it.

## Proposed task (needs approval; Codex implements, or Claude on a local branch if assigned)
Apply 0076 as is (it rebases cleanly), run its 265-line test file plus `tests/test_fill_sink*` and `tests/test_risk_daily*`
if present, add one more fail-before test: `apply_fill_once` forced to return False with the fill absent from the
ledger -> `fill_sink` returns `risk_daily_apply_failed:*` and the flag exists. Independent review of the diff. No
configuration or runtime change. Budget: one session.
