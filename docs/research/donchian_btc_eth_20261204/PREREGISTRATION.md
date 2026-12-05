# Pre-registration: Donchian 55/20 breakout on BTC+ETH (2026-12-04)

Written 2026-12-04, BEFORE running. Research only. Bot relation: STANDALONE; runtime configuration not checked (not needed: offline backtest on saved data).
Owner authorization: "do whats best" (2026-12-04), given after the proposal recommended running this trial; read as approval of this one offline run. Approving it approves an experiment, not a trading strategy.
Script: `donchian.py`, SHA-256 `0d93b24452827faa1c5a1839b1df30dec8ca31d29fbf0d5bf470b2bc54948eb6`. Run once.

## Question
Does a daily-data Donchian breakout on BTC+ETH beat the incumbent 28-day volatility-scaled trend rule under E8's registered criteria? Breakouts were tested only on 5-minute bars before (`strategy_horizon_scan_20261008.md`, `failure_diagnosis_20261030/README.md`).

## Rule (PRIMARY, one setting)
- Assets BTC and ETH; each sleeve at most 50% of the account; the rest cash. Long only, no leverage.
- Entry: at a Sunday close, a flat asset goes long if its close is above the highest close of the previous 55 days.
- Exit: at a Sunday close, a long asset goes flat if its close is below the lowest close of the previous 20 days. Otherwise it keeps its state.
- Size while long: 0.5 x min(1, 0.50 / annualised 30-day volatility), recomputed each Sunday (the incumbent's sizing, unchanged).
- Execution: decide at the Sunday close, trade at the next day's open, mark at closes (the reviewed harness). Costs: fee + 0.05% slippage per side through the shared `rebalance()` helper.
- Daily closes only. State is built by one forward pass from the first day with 55 days of history (2016), so the starting state uses only closes before each period's start.

## Data, periods, comparators
- Hash-checked majors files `docs/research/majors_trend_20261009/{BTC,ETH}-USD_d1.json` (USD), to 2026-10-08.
- D: first Sunday on or after 2017-01-01 to 2023-12-31. H: first Sunday on or after 2024-01-01 to 2026-10-08. Same as E8.
- Incumbent: BTC+ETH 28-day volatility-scaled trend rule. Benchmarks: hold BTC; 25/25/50 weekly; cash.
- Exposure-matched basket (D1 safeguard G3): 50/50 BTC/ETH at a constant total exposure equal to the breakout rule's own average invested share in that period and fee, rebalanced on Sundays.
- Fees per side: 0.50% (D3 base) and 0.90% (D3 stress) decide the verdict; 0.25% (maker sensitivity) and 0% (cost-drag reference) are reported only.

## PASS (all four checks at 0.50%, and separately all four at 0.90%; a pass at one fee cannot offset a failure at the other)
1. D: breakout Sharpe >= incumbent Sharpe.
2. D: breakout turnover <= 0.75 x incumbent turnover.
3. H: breakout Sharpe >= incumbent Sharpe - 0.05.
4. H: breakout max drawdown <= incumbent max drawdown + 2 percentage points.
- PASS: the breakout rule replaces the incumbent as the rule to paper-track, after review. No profitability claim, no real-money step.
- FAIL: the incumbent stays; the daily breakout is a valid rejection under these conditions (55/20, Sunday decisions, these costs and periods).
- Always reported: end value, Sharpe, max drawdown, turnover, average exposure and cost drag (0% minus 0.50%) against hold BTC, 25/25/50, cash and the exposure-matched basket.

## Gates (any failure aborts; nothing is reported)
1. This file names the script's SHA-256 before the run.
2. Every input, and the data files actually loaded, match their recorded hashes; the volatility series recomputed with the harness formula equals the harness's.
3. The simulator reproduces the reviewed harness curve (within 1e-6 USD) and E8's stored incumbent rows exactly in D and H at 0.50% and 0.90%.
4. Look-ahead test: changing every price after a decision close leaves that decision and all earlier decisions unchanged, at 40 decision points per configuration, for the primary rule and each sensitivity.

## Reported only (cannot rescue a FAIL)
- Sensitivities: 20/10 breakout; 55/20 with daily decisions; 55/20 without volatility sizing (0.5 per asset while long).
- Deflated Sharpe on the primary's D+H daily returns at 0.50%, N = 15 and 120, with E8's variance input. A selection-bias diagnostic only, not validation: H was E8's holdout.
- Diagnostic: each asset's sleeve alone (the other sleeve in cash), primary and incumbent, at 0.50%. A decomposition of the primary, not an extra trial.

## Trial accounting
1 primary + 3 sensitivities = 4 trials added to the project count.

## Limits
Reused history (H already examined by the project through E8); USD prices, two assets, daily closes; historical only. Any paper or forward step needs a separate owner decision.
