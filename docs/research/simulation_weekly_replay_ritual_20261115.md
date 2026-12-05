# Weekly replay ritual for the simulation (hygiene 24, adapted; queue Q27; 2026-11-15T19:5xZ)

Prior record: `docs/STRATEGY_REVIEW_RITUAL.md` (2026-07-03) and `make strategy-review` (2026-07-04) cover the legacy
paper campaigns via `report_paper_run_diagnostics.py` and `scripts/dev/replay_paper_losses.py`. Neither reads the
simulation's R6 decision journals; the R6 reader is `scripts/replay_runner_decisions.py` (journal or archive folder,
optional CAS dir, optional whole-file hash). This note defines the simulation's equivalent as a read-only weekly step;
it adds no scheduler, target or code.

## Weekly step (owner or Claude, after each Sunday close; ~15 minutes once the server exists)
1. Copy the week's journals and CAS from the backup bundle (never from the live state dir) to a scratch folder.
2. `./.venv/bin/python -B scripts/replay_runner_decisions.py <scratch>/runner_decisions --object-directory <scratch>/signal_inputs`
   per account; expected: 100% `replay_matches` (the R6 criterion). Any mismatch is a stop condition for the week's
   evidence, not a strategy question.
3. From the replayed records: count decisions per account per day (expected ≈ 5,760 at 15 s; fewer means gaps),
   the `market_rules.age_s` maximum (must be < 21,600 after the refresh timer exists), and the exit reasons of every
   SELL (R9).
4. Reconcile fills to the ledger to the cent (`paper_trading_sqlite` `net_of_fees` semantics) and list refusals by
   reason code (`market_rules_*`, `quote_*`, `pending_intent`, `account_not_flat_or_unknown`).
5. Write `docs/checkpoints/sim_week_<n>_replay_<date>.md` with the five numbers above, the disk growth for the week
   (BA-59 measurement), and one line per anomaly; link it from the work log. Conclusions stay advisory (no config or
   code change from this step; the frozen evaluation rules R7 decide outcomes).

## What this is not
Not a strategy tuning loop (R7 is frozen); not the BTC+ETH tracker (separate, criteria v3.3); not a scheduler
(continuity item 2 covers the missed-run check). A `make sim-week-replay` target can wrap steps 2-4 later (Codex).
