# Result: Donchian 55/20 breakout on BTC+ETH (2026-12-04). Verdict: FAIL

Bot relation: STANDALONE; runtime configuration not checked (offline backtest on saved data).
- **Files:** `PREREGISTRATION.md` (fc81666b...), `donchian.py` (0d93b244...), run once; `donchian_result.json` (cc180c10...).
- **Gates passed:** pre-registration named the script hash; input and loaded-data hashes match; the simulator reproduced the reviewed harness and E8's stored incumbent rows exactly (D, H; 0.50%, 0.90%); look-ahead test passed at 160 decision points (4 configurations).
- **Run note:** a first launch on the owner's Mac was stopped by the shell's time limit before printing or writing anything; the single completed run was made on hash-identical copies (gates 1 and 2 check every input).

| Fee/side | Period | Donchian 55/20 | Incumbent 28-day rule | Hold BTC | 25/25/50 | Exposure-matched basket |
|---|---|---|---|---|---|---|
| 0.50% | D 2017-01..2023 | $19,869 (Sharpe 1.449, DD 50.2%, turnover 3.35x, exposure 31.6%) | $42,583 (1.564, 51.9%, 9.25x, 41.1%) | $42,355 (1.092, 83.8%) | $23,676 (1.316, 61.2%) | $8,489 (1.315, 43.7%) |
| 0.50% | H 2024-01..2026-10 | $1,266 (0.439, 41.9%, 4.78x, 33.6%) | $1,846 (0.869, 32.0%, 12.69x, 47.4%) | $1,848 (0.707, 53.1%) | $1,341 (0.526, 35.8%) | $1,242 (0.521, 25.4%) |
| 0.90% | D | $18,087 (1.409, 51.0%) | $32,852 (1.469, 54.1%) | $42,187 (1.091, 83.8%) | $22,739 (1.302, 61.4%) | $8,225 (1.298, 43.9%) |
| 0.90% | H | $1,201 (0.373, 42.8%) | $1,605 (0.706, 33.9%) | $1,841 (0.704, 53.1%) | $1,325 (0.510, 35.9%) | $1,230 (0.502, 25.5%) |

- **Pass checks (both fees):** D Sharpe FAIL; D turnover PASS (3.35x vs the 6.94x limit); H Sharpe FAIL (0.439 vs 0.819 needed at 0.50%); H drawdown FAIL (41.9% vs 34.0% allowed). **Verdict: FAIL. The incumbent stays.**
- **Classification:** valid rejection under the tested conditions (55/20 entry/exit, Sunday decisions, 0.50% and 0.90% fees, D 2017-23 and H 2024-26, USD data). It does not reject breakouts at other settings, horizons or data, which stay untested hypotheses.

## Cause (Diagnose every failure)
- **Not execution costs.** At the 0.25% maker fee the breakout still trails in both periods (D Sharpe 1.474 vs 1.623; H 0.481 vs 0.971). SHOWN in the result file.
- **Ineffective signal in 2024-26, concentrated in BTC.** Each sleeve alone at 0.50%: BTC in H, Sharpe -0.199 and drawdown 34.3% vs the incumbent's 0.494 and 17.5%; ETH in H, 0.867 vs 1.018. SHOWN.
- **Lower exposure explains part of D.** The breakout was invested 31.6% of the time against 41.1% and ended at less than half the money ($19,869 vs $42,583), though its D Sharpe beat the same-exposure basket (1.449 vs 1.315). In H it trailed that basket (0.439 vs 0.521). SHOWN.
- **Consistent with E8 (INFERRED, not proven):** slower signals lost the 2024-26 period in E8 too (composite H Sharpe 0.450).

## Reported only (cannot change the verdict)
- Sensitivities at 0.50%: 20/10, D Sharpe 1.058, H 0.46; daily decisions, D 1.703, H 0.314; no volatility sizing, D 1.532 (end $97,182), H 0.37. Every variant trails the incumbent in H. The daily variant's D Sharpe is above the incumbent's but was chosen after seeing results; acting on it would be selection, not evidence.
- Deflated Sharpe of the primary (D+H, 0.50%): 0.927 at N = 15, 0.65 at N = 120. A selection-bias diagnostic only; H was E8's holdout.

## Trial accounting
4 trials added (1 primary, 3 sensitivities). The per-asset sleeves are a decomposition of the primary, not extra trials.

## What would reopen it
A registered design that addresses the 2024-26 BTC failure for a stated reason (not a parameter search on these periods), or forward data from a later period.
