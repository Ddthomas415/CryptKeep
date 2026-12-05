# COSTAWARE-1: cost-aware trading decisions for the per-coin trend rule, tested on coins and years not used to set them (DRAFT r1, NOT FROZEN)

Status: draft r1, 2026-12-05, former research AI. Covers proposal P01 of the 20-proposal review
(`../proposal_review_20261205/REVIEW.md`). Owner approved writing it (2026-12-05). Running it needs code, tests, an
independent review and a separate owner run approval. It does not change the frozen E10 rule, the frozen 12-coin test
(`../mandate12_trend_usd_20261205/`) or any registered verdict.

## 1. Question
The per-coin trend rule (E10: if the 28-day return is above 0, weight = min(1, 0.50 / annualised 30-day volatility),
else 0; decide Sunday close, trade Monday open) trades whenever its target changes. Does a rule that trades only when
the expected gain from changing a position exceeds the cost of changing it improve after-cost results, on coins and
periods that played no part in calibrating it, compared with no band and with fixed bands?

## 2. Why this design (evidence)
- E9 (`../candidate_band_20261013/README.md` lines 9-25, SHOWN): a fixed 0.10 band raised Sharpe and ending value
  in D and H at both fees on BTC+ETH, but failed its turnover criterion; the README notes that most turnover comes
  from full entries and exits, which a band cannot avoid, and that retesting on the same history would be post-hoc.
- So the test must (a) act on entries and exits, not only on size adjustments, and (b) use data E9 did not see.
- The hourly families make +0.35% to +0.45% per trade before fees and lose after them
  (`../exit_variants_spec_20261114/RESULTS.md`, CLAIMED self-checked). They are out of scope here: their signals
  output no expected-return size to calibrate. That is a separate, later question.

## 3. Arms (all fixed here)
- A: E10 rule unchanged (no band).
- B: fixed band 0.10 on every trade (E9's registered value).
- C: fixed band 0.20. Labelled post-hoc: chosen after E9's reported sensitivity.
- D: cost-aware entries and exits plus band 0.10 on size adjustments:
  - signal strength s = 28-day log return / (30-day daily volatility x sqrt(28));
  - calibrated expected weekly return mu(s) by quintile of s, and expected holding length h (mean weeks a position
    stays open under arm A), both from the calibration set only (section 4);
  - with c = cost per side: enter a flat coin only if mu(s) x h >= 2c; exit a held coin only if mu(s) x h <= -2c,
    otherwise keep it; while held, size changes follow band 0.10.
  - Thresholds are recomputed for each cost level; nothing else is tuned.

## 4. Data and split (existing archive only)
- Candles: `cryptkeep_data_archive/xs_momentum_20261012_candles_v1/` (SHA256SUMS must verify).
- Calibration set: E10's 10 core pairs (BTC, ETH, SOL, DOGE, LTC, LINK, AVAX, ADA, XRP, DOT, as listed in
  `../multisymbol_trend_20261015/PREREGISTRATION.md` line 8), period D only (2019 to 2023-12-31). mu(s) and h are
  fixed from it and written into the result before any test-set return is computed.
- Test set 1 (primary): every other archive product eligible under XSECT-CHAR-1 section 4 (USD 100,000 dollar-volume
  floor, exclusions, redenomination screen), with at least 365 days of data, periods D and H separately.
- Test set 2 (out-of-time only): the 10 core pairs in period H (2024-01-07 to 2026-10-11).
- Each coin is a standalone sleeve (as E10's per-symbol results), so no capital-sharing assumption is needed.

## 5. Costs and reporting
- Fee 0.50% and 0.90% per side, slippage 0.10% per side (E10's convention), plus 0.25% slippage as a small-coin
  sensitivity because small-coin spreads are unmeasured.
- Per arm, per cost level, per period: net terminal value, Sharpe, maximum drawdown, turnover, number of trades,
  time in market; pooled across test coins (median and the share of coins where D beats A), and per coin.
- Deflated Sharpe trial count: 4 arms x 3 cost settings, plus E9's and E10's recorded trials, stated by count.

## 6. Verdict (result statuses as AGENTS.md defines them)
- COST_AWARE_BETTER: on test set 1, arm D's median net terminal value and median Sharpe exceed both A and B in D and
  in H at the 0.50% fee, D's turnover is lower than A's, and D beats A in at least 60% of test coins in each period.
- BAND_SUFFICIENT: B or C meets the same conditions against A and D does not beat B. The simpler rule is enough.
- NO_IMPROVEMENT_UNDER_TESTED_CONDITIONS: neither. Cause classified (calibration, costs, regime, data).
Test set 2 is reported, not part of the verdict (its coins built the calibration).

## 7. Phase 0 (counts only)
SHA-256 verification; number of eligible test coins and coin-weeks per period; calibration-set coin-weeks per
quintile of s (at least 100 per quintile, else quintiles become terciles, decided before any return is used).

## 8. What this study cannot establish
- Whether the hourly families can be fixed this way (no expected-return output).
- Real execution costs for small coins.
- Portfolio-level value under shared capital (that is E11's question, still waiting on its parameters).

## 9. Open points for the independent review
1. Whether a fixed holding length h is adequate or h should depend on s.
2. Whether 2c (a round trip) is the right threshold for a position that may be held for many weeks.
3. Whether arm C should be dropped as post-hoc or kept as a labelled comparator.
