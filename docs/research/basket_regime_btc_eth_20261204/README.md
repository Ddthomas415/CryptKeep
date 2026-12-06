# Result: basket-level regime trial on BTC+ETH (2026-12-04). Verdict: FAIL

Bot relation: STANDALONE; runtime configuration not checked (offline backtest on saved data).
- **Files:** `PREREGISTRATION.md` (516ef503...), `basket_regime.py` (f6af3024...), run once; `basket_regime_result.json` (fa9514c9...).
- **Gates passed:** pre-registration named the script hash; input and loaded-data hashes match; harness and E8 incumbent rows reproduced exactly; look-ahead test passed at 160 decision points. Run on hash-identical copies in the research agent's workspace.
- **Design source (CLAIMED):** trade-lab `RESULTS.md`; tested here on BTC+ETH only (D5). Index construction, sizing and the monthly reset were not stated by the source and were fixed in the pre-registration.

| Fee/side | Period | Basket regime | Incumbent 28-day rule | Hold BTC | 25/25/50 | Exposure-matched basket |
|---|---|---|---|---|---|---|
| 0.50% | D 2017-01..2023 | $251,078 (Sharpe 1.655, DD 62.6%, turnover 4.84x, exposure 49.3%) | $42,583 (1.564, 51.9%, 9.25x, 41.1%) | $42,355 (1.092, 83.8%) | $23,676 (1.316, 61.2%) | $22,806 (1.316, 60.6%) |
| 0.50% | H 2024-01..2026-10 | $1,266 (0.433, 42.0%, 6.90x, 39.3%) | $1,846 (0.869, 32.0%, 12.69x, 47.4%) | $1,848 (0.707, 53.1%) | $1,341 (0.526, 35.8%) | $1,278 (0.522, 29.2%) |
| 0.90% | D | $219,182 (1.622, 64.3%) | $32,852 (1.469, 54.1%) | $42,187 (1.091, 83.8%) | $22,739 (1.302, 61.4%) | $21,908 (1.302, 60.8%) |
| 0.90% | H | $1,173 (0.342, 44.7%) | $1,605 (0.706, 33.9%) | $1,841 (0.704, 53.1%) | $1,325 (0.510, 35.9%) | $1,265 (0.505, 29.3%) |

- **Pass checks (both fees):** D Sharpe PASS; D turnover PASS; H Sharpe FAIL (0.433 vs 0.819 needed at 0.50%); H drawdown FAIL (42.0% vs 34.0% allowed). **Verdict: FAIL. The incumbent stays.**
- **Classification:** valid rejection under the tested conditions only (BTC+ETH, daily-rebalanced equal-weight index, 28/60-day ladder, 200-day gate, no volatility sizing, Sunday checks with a monthly reset, these fees and periods). trade-lab's 7-coin version and other settings remain untested hypotheses.

## Cause (Diagnose every failure)
- **Not execution costs.** At 0.25% it still trails in H (Sharpe 0.49 vs 0.971). SHOWN.
- **Regime recognition in 2024-26.** The ladder sat at zero on 53.9% of H days (45.1% in D). Without the 200-day gate, H Sharpe rises to 0.753 (still below the 0.819 needed) and D falls to 1.526. The gate is the largest single cost in H. SHOWN (sensitivities, reported only).
- **D's large end value is higher risk, not a better rule.** Exposure 49.3% vs 41.1% and drawdown 62.6% vs 51.9%; the Sharpe gain is 0.09.
- **Pattern across three registered trials (INFERRED):** E8, the Donchian breakout and this trial all beat or matched the incumbent in 2017-23 and all failed 2024-26 with slower or gated signals. No variant beats the incumbent in both periods. Whether the incumbent's 2024-26 lead is robust or regime luck cannot be separated on this reused history; forward data (the v3.3 tracker) is the test.

## Reported only (cannot change the verdict)
- Sensitivities at 0.50%: volatility-sized, D Sharpe 1.69, H 0.468; daily checks, D 1.712, H 0.446 (turnover 17.1x in H); no 200-day gate, D 1.526, H 0.753.
- Deflated Sharpe of the primary (D+H, 0.50%): 0.982 at N = 15, 0.852 at N = 120. Selection-bias diagnostic only; H has now been used by three trials.

## Trial accounting
4 trials added (1 primary, 3 sensitivities).

## What would reopen it
A stated reason why a basket-level design should handle 2024-26 differently (not a search over these periods), a test on forward data, or an owner decision on the 7-coin version (D5).

## Correction 2026-12-05: development-period risk attribution is not established

At the 0.50% fee in D, the [saved comparison](basket_regime_result.json) has the regime rule at $251,077.98
and its approximately exposure-matched basket at $22,805.55. Realized average exposures are 49.3% and 49.5%,
drawdowns 62.6% and 60.6%, and annualized volatilities 57.9% and 40.1%, respectively. The two paths did not
take identical risks. These fields do not establish that greater risk alone explains the ending-value gap,
or that the regime rule has a durable edge. The H acceptance checks and the registered FAIL stand.
