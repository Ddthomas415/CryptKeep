# REVERSAL-ABL-1 (Study C): volatility-reversal volume fix and where reversals recover (DRAFT r1, NOT FROZEN)

Status: draft r1, 2026-12-05, former research AI; owner approved writing it (2026-12-05). Relates to the reversal
diagnostic (2026-10-12), P05 and the Lead AI task in `REMAINING_TASKS.md` item 26 of the Deferred section. Running it
needs code, tests, independent review and a separate owner run approval. The original diagnostic, its plan and results
are not changed.

## 1. Question
Does the volume-baseline defect in `services/strategies/volatility_reversal.py` (line 59: four bars summed, divided by
three) suppress signals that matter? On a broad, uniform universe, do the reversal signals (original and two
corrected versions) earn more than costs, and does that depend on the size of the drop relative to normal volatility,
on whether the drop was market-wide, and on the volatility regime?

## 2. Signal versions (research copies; production code untouched until task 26 is reviewed)
- V0 original: sum of the 4 bars before the current bar / 3.
- VA: same 4 bars / 4 (arithmetic repair, same window).
- VB: the 3 bars before the current bar / 3 (window aligned to `min_dump_bars`).
Everything else from the preset `volatility_reversal_default` (`services/strategies/presets.py` lines 181-211):
RSI 14, entry RSI below 28, exit RSI 50, SMA 20, 3-bar drop of at least 8%, volume spike required (1.30), close
within 3% of the recent low. The research copy is checked against the production function on fixed inputs for V0
before use (identical outputs required).

## 3. Stages
**Stage 1, attribution only (no verdict).** The original diagnostic's setup (AVAX, QNT, ICP; 182 daily candles; its
saved plan and inputs) with V0, VA and VB. Reports signals fired, trades and outcomes per version. V0 must reproduce
the recorded results exactly.

**Stage 2, uniform universe.** Daily candles, decision at the daily close, entry at the next open, exit at the next
open after the exit condition or after 30 days (declared cap; the original strategy has no time stop, so the cap is
reported with its hit count). One position per coin; $100 per entry; no pyramiding (the preset's scaling is a separate
question).
- Coinbase: `cryptkeep_data_archive/xs_momentum_20261012_candles_v1/` (492 USD products incl. 89 delisted), universe
  rules of XSECT-CHAR-1 section 4. Periods D (2019 to 2023) and H (2024-01-01 to 2026-10-11) reported separately.
- Binance replication: `docs/research/raw_archives_20261009/binance_daily_all_incl_delisted.tar.xz` (677 USDT pairs,
  quote volume; volume ratios use quote volume), median 30-day quote volume at least USD 1,000,000, same periods.
  Offline research use only (Binance terms; see `../derivatives_data_note_20261205/NOTE.md` section 5).
- Costs per side: 0.50% fee + 0.10% slippage (primary), 0.90% + 0.25%, and the diagnostic's 3.00% + 0.50% for
  continuity. Delisted holdings: 0%, 50% and last close.

**Stage 3, decomposition (descriptive, no selection).** For every Stage 2 trade: drop size in units of the coin's
daily volatility (3-day log drop / (30-day daily volatility x sqrt(3)), units matched); market-wide shock (equal-weight
universe 3-day return in the bottom 10% of its own history to date) or coin-specific; volatility regime (30-day
volatility above or below the coin's trailing 365-day median); maximum adverse and favourable move before exit; days
to recover the entry price; gross and net return. Splits are reported, never used to pick a rule in this study.

## 4. Verdicts (per version, Stage 2)
- ECONOMIC_CANDIDATE: on Coinbase, at least 30 trades in each of D and H, mean net per trade above 0 at the primary
  cost in both, bootstrap 95% lower bound above 0 in D+H pooled, and Binance mean net per trade above 0 at the primary
  cost (replication).
- DEFECT_MATERIAL: VA or VB fires at least 25% more signals than V0 and the extra trades' mean net differs from V0's
  by more than its bootstrap interval. This answers the defect question regardless of profitability.
- NO_EVIDENCE_UNDER_TESTED_CONDITIONS, BLOCKED_DATA (fewer than 30 trades in a period) otherwise.
Trial accounting: 3 versions x 2 venues x 3 cost levels, plus the original diagnostic's 36 arm runs.

## 5. Open points for review
1. The 30-day time stop is new; without it open positions never resolve in a historical test.
2. Whether Stage 2 should also run on hourly data (the bot may run this preset hourly; the timeframe is runtime
   configuration and is not read here until the whitelist script exists).
