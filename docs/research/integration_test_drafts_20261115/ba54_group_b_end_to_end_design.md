# BA-54: end-to-end Group B rotation test — design (queue Q24a; 2026-11-15T19:37Z)

Owner requirement: a proper end-to-end design, one run, real pieces. Existing coverage and its gap (BA-54, session 16):
`tests/test_paper_weekly_slot.py::test_rotation_waits_for_fill_then_changes_symbol_without_resetting_cash` runs the real
`resolve_slot` and real `PaperExitAccounting` but fills through the harness's **minimal fixture driver** (`_Harness.consume`
→ `apply_fill`, fee 0) and never touches `paper_runner._consume_queued_intents_once` (the consumer fence
`buy_selection_verdict`, paper_runner.py 243-262) or `PaperEngine` (fees, quote guard, `refuse_group_b_buy`). The runner
suite (ED-002, 16 accounts) covers the strategy side only.

## 1. Real pieces in one process (stubs: the quote snapshot file and the clock, nothing else)
| Stage | Real component | Stubbed | Assertion |
|---|---|---|---|
| 0 seed | `PaperTradingSQLite` with a BTC/USD holding bought through `PaperEngine` (fee 7.5 bps default) | snapshot quote file for BTC/USD and ETH/USD (`tick_reader.LATEST`) | cash and holding rows exist; fee charged |
| 1 selection | `group_b_selection.validate_selection` on an artifact whose `producer_code == producer_identity()` (BA-51 record-only fix: regenerate the fixture at test time, do not store one) | none | artifact accepted; `rank_at` = this week |
| 2 runner turn | `strategy_runner.run_forever` bounded to 2 turns via `_BoundedStop` (harness) with signal `hold` | signal function (harness `_strategy_signal` returning hold) | one SELL intent for BTC/USD with `meta.group_b_selection`, no BUY (`allow_buy` false while held) |
| 3 consumer | `paper_runner._consume_queued_intents_once(qdb=h.queue, eng=PaperEngine())` | `PaperEngine._price` reads the snapshot (real `read_paper_quote`) | SELL filled by the engine: fill row with fee > 0, quote identity on the fill, intent `filled`; holding 0 |
| 4 accounting | real `PaperExitAccounting.refresh` via `resolve_slot` | none | `unsettled` false after the fill; `rotation_symbols` empty; `allow_buy` true; `symbols == ["ETH/USD"]` |
| 5 runner turn | second bounded run, signal `buy` | signal | one BUY intent for ETH/USD, cash-sized (`available_cash_v1` evidence present), qty from `cash_quantity` with fee-inclusive cost |
| 6 consumer fence | `_consume_queued_intents_once` again | none | `buy_selection_verdict` ok → engine fills the BUY; cash after = proceeds − cost − fee to the cent (assert against `paper_trading_sqlite` semantics `net_of_fees`) |
| 7 negative fence | re-run stage 6 with the artifact's `sha256` mutated in state (same week) | none | `same_week_replacement_refused`; BUY deferred (`selection_deferred` event), not rejected, no fill |
| 8 restart | `h.reload_runner()`; `resolve_slot` again | none | state identical; no duplicate intent |

## 2. Fixture notes
- Market rules: `prepare()` from `tests/test_paper_cash_entry.py` seeds `market_rules_cache` for the symbol; the test must
  seed both BTC/USD and ETH/USD rows with `updated_ts = now` (the sizer refuses otherwise — this is also where the
  refresh-cadence gap would show if the clock were advanced 6 h; keep a variant that advances the clock and expects the
  refusal, tying BA-54 to F11).
- Fees: use the engine's defaults (7.5 bps) so the cash arithmetic is the production path, not the fee-free fixture.
- Group B guard: `engine.cfg["group_b_guard"] = True` so the fence is exercised, not skipped.
- `producer_code`: compute `producer_identity()` at fixture time; the stored demo artifact under `group_b_slots_20261113`
  is only a shape reference.
- Determinism: `NOW` fixed; `rank_at` = Monday 00:00Z of `NOW`'s week; `h.runner._now` patched (as in the slot tests).

## 3. Failure matrix (AGENTS.md self-check) — each row fail-before on the fixture driver, pass-after on the real path
| # | Injected | Expected |
|---|---|---|
| 1 | engine rejects the SELL once (`reject_sells`) | exit stays pending (R12), `allow_buy` false, no BUY |
| 2 | stale quote (snapshot older than freshness window) | SELL not filled; BUY refused `quote_stale` |
| 3 | artifact replaced same week | `same_week_replacement_refused`, BUY deferred |
| 4 | accounting reports `unsettled` after the fill (patch `refresh`) | no BUY |
| 5 | market rules aged > 6 h | BUY refused `market_rules_stale_or_future` (F11 link) |
| 6 | second holding appears (two symbols) | `unsupported_slot_ownership` → exits continue, no BUY |
Owner of the build: Codex (needs the harness extended with an engine-backed `consume`; estimate one task card).
Claude verifies the fail-before/pass-after table against the run output.
