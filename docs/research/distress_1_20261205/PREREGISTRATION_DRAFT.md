# DISTRESS-1: forecasting Coinbase delisting and price collapse from public daily data (DRAFT r1, NOT FROZEN)

Status: draft r1, 2026-12-05, former research AI. Covers proposal P09 of the 20-proposal review
(`../proposal_review_20261205/REVIEW.md`). Owner approved writing it (2026-12-05). Running it needs code, tests, an
independent review and a separate owner run approval. No data read beyond inventories and one record format check.

## 1. Question
Can information known at a weekly decision date forecast which Coinbase USD coins will be delisted, collapse in price
or stay in sustained distress over the following weeks, better than a one-variable liquidity screen? If so, does
excluding the highest-risk coins protect a multi-coin portfolio more than it costs in forgone gains?

This is a capital-protection question, not a return signal.

## 2. Data
Same archive, universe base, timing and exclusions as `../xsect_char_1_20261205/PREREGISTRATION_DRAFT.md` sections
2-4, except that the dollar-volume floor is USD 10,000 (distressed coins are the point, so the floor is lower).
SHOWN from INVENTORY.csv: 89 products were delisted by the 2026-10-12 fetch, with last candles in 2022 (6), 2023 (25),
2024 (16), 2025 (26) and 2026 (16); 81 of them have at least 365 days of history.

## 3. Outcomes (kept separate; each has its own result)
For coin i at signal Sunday d:
- O1 Delisting: Coinbase status "delisted" at fetch and last candle within 13 weeks after d.
- O2 Price collapse: the lowest close in the 26 weeks after d is at most 20% of the close at d (a fall of 80% or more).
- O3 Sustained distress: the median close over weeks 14-26 after d is at most 30% of the close at d.
- Not tested: Coinbase trading restrictions (limit-only, post-only). Their history is not on file; scout SEEN.csv
  2026-10-23 (T05) records the current practice only.
A delisting is not assumed to be a collapse: some are regulatory or venue decisions. O1, O2 and O3 overlap and are
reported with their overlap counts.

## 4. Predictors (all known at d; fixed here, no tuning)
1. Age: days since the product's first Coinbase candle.
2. Liquidity trend: ln(median dollar volume over days d-29..d / median over days d-119..d-90).
3. Liquidity level: ln(median dollar volume over 30 days).
4. 30-day daily volatility.
5. Drawdown: close at d / highest close in the 365 days to d (or since listing).
6. 28-day return.
7. Missing or zero-volume days in the 60 days to d.

Model: logistic regression on these seven, standardized within each training window, no interactions, no penalty
search. Fitted on an expanding window using only decisions whose outcome window had ended by d (13 weeks for O1, 26
for O2 and O3).

## 5. Evaluation
- Out-of-sample years: 2024 and 2025 for O1, O2 and O3; 2026 to the last decision whose outcome window ends by
  2026-10-11. Training for 2024 uses outcomes resolved by 2023 (31 delistings in 2022-2023, SHOWN).
- Metric: AUC per year and per outcome, with a bootstrap 95% interval (resampling coins).
- Simpler baseline (declared): liquidity level alone (predictor 3), the same logistic fit. A second baseline: age
  alone.
- Economic test: each week, exclude the eligible coins in the top decile of predicted O1-or-O2 risk from an
  equal-weight portfolio of the eligible universe (comparator: the same portfolio without exclusion), weekly
  rebalance, 0.50% + 0.25% per side (primary), 0.90% + 0.25% (sensitivity), delisted holdings valued at 0% (primary),
  50% and last close. Report: avoided losses (13-week return of excluded coins when negative), forgone gains (when
  positive), net difference, maximum drawdown difference, turnover added.

## 6. Verdicts (per outcome; result statuses as AGENTS.md defines them)
- PROTECTIVE_CANDIDATE: model AUC above the liquidity-only baseline in every test year, and the exclusion lowers
  maximum drawdown or raises net return at the primary cost without a larger net loss from forgone gains.
- PREDICTIVE_ONLY: AUC above baseline in every test year, economic condition not met.
- NO_EVIDENCE_UNDER_TESTED_CONDITIONS: otherwise, with scope stated.
- BLOCKED_DATA: fewer than 10 events of that outcome in any test year (O1 counts are SHOWN above; O2 and O3 counts
  come from Phase 0).
None of these authorizes a live screen; a candidate goes to the owner as a decision.

## 7. Phase 0 (counts only)
SHA-256 verification; weekly eligible counts; event counts per outcome per year; overlap of O1, O2, O3; the
redenomination screen from XSECT-CHAR-1 section 7 (a unit change must not register as a collapse).

## 8. What this study cannot establish
- Protection on other venues, or against delistings before about 2022 (absent from the archive).
- The value of Coinbase's limit-only warning, which is the simplest alternative and may do most of the job.
- Behaviour in a year unlike 2024-2026.

## 9. Open points for the independent review
1. 13- and 26-week horizons and the 80% / 30% thresholds are judgement calls, fixed before any outcome is counted.
2. Whether O1 should exclude delistings announced as regulatory (no dated reason data on file).
3. Whether the economic test should use the XSECT-CHAR-1 universe (USD 100,000 floor) instead of this lower floor.
