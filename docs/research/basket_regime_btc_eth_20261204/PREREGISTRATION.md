# Pre-registration: basket-level regime trial on BTC+ETH (2026-12-04)

Written 2026-12-04, BEFORE running. Research only. Bot relation: STANDALONE; runtime configuration not checked (offline backtest on saved data).
Owner authorization: "approve" (2026-12-04), directly after the decision review of this trial (PROJECT_STATE Parked). An experiment, not a trading strategy.
Script: `basket_regime.py`, SHA-256 `f6af3024022689fdb46e4d2400c210188f1711b6335f499c86d63e945e23a4fa`. Run once.

## Question
Does one basket-level regime signal with stepped exposure beat the incumbent per-asset 28-day rule on BTC+ETH under E8's registered criteria? Design source (CLAIMED, read 2026-12-04): the outside project trade-lab, `RESULTS.md` (github.com/gistrec/trade-lab). Its 7-coin basket is out of scope here (owner decision D5); this tests the architecture on the incumbent's two assets.

## Rule (PRIMARY, one setting)
- Basket index B: equal-weight BTC+ETH, rebalanced daily (B[0] = 1; B[i] = B[i-1] x (1 + mean of the two daily close-to-close returns)). trade-lab's index construction is not stated in its RESULTS.md; this choice is fixed here.
- Ladder at a decision close i: the mean of [B[i] / B[i-28] - 1 > 0] and [B[i] / B[i-60] - 1 > 0], so 0, 0.5 or 1. Gate: ladder = 0 when B[i] <= the mean of B over the last 200 days including i.
- Weights: ladder / 2 for each of BTC and ETH (total exposure 0, 50% or 100%). No volatility sizing (trade-lab's deployed sizing is not stated; its plain 0/50/100% steps are used).
- Trading: the ladder is checked at every Sunday close. A trade happens when the ladder level changes or on the month's first Sunday (day of month 1-7), which resets drift; otherwise no trade. The first decision of each period always sets the position.
- Execution, costs and marking: the reviewed harness (decide at close, trade next open, fee + 0.05% slippage per side through `rebalance()`, mark at closes).

## Data, periods, comparators
Identical to the Donchian trial and E8: hash-checked majors files to 2026-10-08 (USD); D first Sunday on or after 2017-01-01 to 2023-12-31; H first Sunday on or after 2024-01-01 to 2026-10-08; incumbent BTC+ETH 28-day rule; benchmarks hold BTC, 25/25/50, cash; exposure-matched 50/50 basket at the rule's own average exposure (D1 safeguard G3). Fees 0.50% and 0.90% decide; 0.25% and 0% reported only.

## PASS (all four checks at 0.50%, and separately all four at 0.90%)
1. D Sharpe >= incumbent. 2. D turnover <= 0.75 x incumbent. 3. H Sharpe >= incumbent - 0.05. 4. H max drawdown <= incumbent + 2 points.
PASS: replaces the incumbent as the rule to paper-track, after review; no profitability claim, no real-money step. FAIL: the incumbent stays; a valid rejection under these conditions only.

## Gates (any failure aborts; nothing is reported)
1. This file names the script's SHA-256. 2. Input and loaded-data hashes match; the volatility series reproduces the harness's. 3. The simulator reproduces the reviewed harness and E8's stored incumbent rows exactly. 4. Look-ahead test: changing every price after a decision close leaves that decision and all earlier ones unchanged, at 40 points per configuration.

## Reported only (cannot rescue a FAIL)
- Sensitivities (ablation): with the incumbent's volatility sizing (0.5 x ladder x min(1, 0.50 / vol30) per asset); daily checks (trade on a level change or the 1st of the month); without the 200-day gate.
- Deflated Sharpe of the primary (D+H daily returns, 0.50%, N = 15 and 120, E8's variance input): selection-bias diagnostic only; H has been used by E8 and the Donchian trial.
- Diagnostic: share of days at each ladder level per period.

## Trial accounting
1 primary + 3 sensitivities = 4 trials.

## Case against (stated before running)
Slower signals lost 2024-26 in E8 and the Donchian trial, so a FAIL is likely (INFERRED). trade-lab's own conservative DSR is 0.037 over 500 trials. H is reused.
