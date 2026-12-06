# E11-ALLOC-1 (Study B as E11): asset weighting versus capital deployment in the per-coin trend portfolio (DRAFT r1, NOT FROZEN)

Status: draft r1, 2026-12-05, former research AI; owner approved developing Study B as E11's design (2026-12-05).
Supersedes the earlier E11 draft (held 2026-10-28, kept outside the repo) as the proposed design; that draft is not
deleted. Covers P13 and P18. Running it needs code, tests, independent review and a separate owner run approval. E10's
results and the protected forward tracker (25% BTC / 25% ETH / 50% cash comparator) are not changed.

## 1. Question
E10 (equal slots, each scaled by min(1, 0.50 / 30-day volatility), unused capital in cash) and Module A
(inverse-volatility weights, 30% cap, fully invested) differ in two ways: relative weights and how much capital is
deployed. Which of the two, if either, improves after-cost results?

## 2. Arms (same signal for all: E10's 28-day return above 0)
- A1 E10 unchanged. Exposure E_t = sum of E10 weights.
- A2 Same exposure, inverse-volatility weights: spread E_t across active coins in proportion to 1/volatility, capped;
  target B_t = min(E_t, K_t x cap). Weeks where the cap binds are flagged (not exactly exposure-matched).
- A3 Full deployment, E10's relative weights: E10 weights rescaled to sum to 1, capped (cap binds: the excess stays in
  cash). A3 vs A1 isolates deployment.
- A4 Full deployment, inverse-volatility weights: `module_a_target()` as implemented (`scripts/research/module_a_candidate.py`
  line 66), including its equal-capped fallback when fewer than `min_assets` coins are active. A4 vs A3 isolates
  weighting at full deployment; A2 vs A1 isolates weighting at E10's exposure.
- Comparators: cash; BTC hold; E10's BTC+ETH incumbent; 25% BTC / 25% ETH / 50% cash rebalanced weekly; equal weight
  of active coins, fully invested.

## 3. Parameters, with the evidence for each
- Volatility input: 30-day annualised volatility for every arm (E10's frozen choice), so weighting is not confounded
  with a lookback change; 60-day (Module A's default, kept by VOLFC-1) reported as a sensitivity.
- Cap: 0.30 primary (the drafted E11 value). With 10 coins it binds only when 3 or fewer are active
  (`capped_weights()` refuses cap x K < 1, line 33). Sensitivities 0.50 and none. Three values, all counted as trials.
- min_assets: 4 (Module A default), used only in A4; fallback weeks counted.
- Decision bar: an arm "improves" on its paired arm if CAGR is at least 3 percentage points a year higher (the
  drafted E11 minimum effect) and Sharpe is higher, in both D and H, at the 0.50% fee. The bar is the draft's, kept
  so it is not chosen after results; effect sizes are reported regardless.

## 4. Data, simulation, costs
- Coins: E10's 10 core pairs (BTC, ETH, SOL, DOGE, LTC, LINK, AVAX, ADA, XRP, DOT; E10 PREREGISTRATION line 8) as the
  primary set, so A1 reproduces E10. Secondary set: the 4 mandate coins with enough history (MATIC, OP, INJ, APT)
  added, reported separately.
- Candles: `cryptkeep_data_archive/xs_momentum_20261012_candles_v1/`. Periods D (2019 to 2023) and H (2024-01-07 to
  2026-10-11), E10's.
- One simulator for every arm: `scripts/research/corrected_research_math.py` `rebalance()`, $1,000 start (E10's),
  Sunday-close decision, Monday-open trade, E10's missing-price rule for all arms (no execution price: not traded,
  held at last close). Module A's stop-on-missing rule is replaced by E10's for comparability (stated deviation).
  Gate: A1 must reproduce E10's stored results to 1e-6.
- Costs per side: 0.50% and 0.90% fee, 0.10% slippage (E10's).

## 5. Reporting
Per arm, period and fee: ending value, CAGR, Sharpe, maximum drawdown, turnover, average target and realised
exposure, cash share, per-coin contribution, cap-binding and fallback weeks. Paired differences (A2-A1, A3-A1, A4-A3)
with a block bootstrap (8-week blocks) 95% interval. Return per unit of average exposure for every arm, so a gain from
being more invested is not read as better selection.

## 6. Verdicts (per comparison, not one overall verdict)
- WEIGHTING_IMPROVES (A2 vs A1 and A4 vs A3 both meet the bar), DEPLOYMENT_IMPROVES (A3 vs A1 meets the bar and its
  return per unit exposure is not lower), NO_IMPROVEMENT_UNDER_TESTED_CONDITIONS.
- Trials: 1 + 3 arms x 3 caps = 10 configurations x 2 fees, plus E10's recorded trials. Deflated Sharpe reported for
  the best arm.

## 7. Open points for review
1. Whether the +3% a year bar is right for both periods (H is about 2.8 years).
2. Whether A3's cap handling (excess to cash) or a renormalisation is the cleaner deployment arm.
