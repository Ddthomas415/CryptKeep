# Pre-registration DRAFT: the frozen per-coin trend test on the 12 untested mandate coins

Status: FROZEN 2026-12-05 (former research AI), on the owner's "carry on" in reply to the draft; hash in the work log. Nothing has been downloaded or run. The download (step 3) still needs the owner's explicit approval, because it fetches market data. Changes from the draft: the download start date and request count in "Data" are now exact; nothing else.

## Why this test
- Owner direction U-01 (repeated since October): research lower-value and newer coins, not only BTC and ETH.
- `research/symbol_coverage.csv` (checked 2026-12-05): 12 of the 25 mandate coins have no record beyond UNTESTED: APT, ARB, BNB, BONK, INJ, JTO, MATIC, OP, PEPE, PYTH, SUI, WIF. (The "15" in U-17 is out of date.) The other 13 coins have been run through the per-coin trend rule below (`multisymbol_trend_20261015/`, 2026-10-15; MANDATE3, 2026-12-04).
- This applies the same frozen rule and the same classification to the 12, so every mandate coin gets a comparable first record. It is not a new strategy and has no new parameters.

## Question
For each of the 12 coins alone: does the frozen 28-day volatility-scaled trend rule beat simply holding that coin, on Sharpe ratio and maximum drawdown, after costs?

## Data (requires owner approval: one public download)
- None of the 12 has a Coinbase EUR market (`research/coinbase_eur_daily_20261202/REPORT.md`). All trade, or traded, as Coinbase USD markets (products list of 2026-12-02: 11 online, MATIC-USD delisted with last candle 2025-10-14).
- Existing USD candles in the repo (`research/coinbase_listing_stepB_20261019/`) were fetched around listing dates and have gaps of 300 to 1,200 days, so they cannot be used.
- Download: Coinbase Exchange public daily candles for APT-USD, ARB-USD, BNB-USD, BONK-USD, INJ-USD, JTO-USD, MATIC-USD, OP-USD, PEPE-USD, PYTH-USD, SUI-USD, WIF-USD, from 2019-01-01 (the start of period D; none of the 12 has a Coinbase candle before 2021) to the last complete UTC day, in 300-day windows; one products-list request; 1 + 12 x 10 = 121 requests expected for a run on or before 2027-03-27, cap 150, at most 3 per second; raw responses, timestamps and SHA-256 preserved in `research/coinbase_usd_daily_<date>/`. No account, keys, order or private endpoint.
- Tool: `scripts/research/fetch_coinbase_listing_dates.py` full-history mode (reviewed 2026-12-02), with one additive change: a `--quote` option (default EUR, so the 2026-12-02 behaviour is unchanged) and an explicit `--bases` list, so no configuration file is read. New tests; independent review before the download.

## Rule (frozen, from `multisymbol_trend_20261015/PREREGISTRATION.md`, secondary section; unchanged)
- Decision at each Sunday daily close; execution at the next day's open.
- Eligible on a decision day only with candles on each of the last 61 days.
- Weight = min(1, 0.50 / annualised 30-day volatility) when the 28-day close return is above 0; otherwise cash.
- Costs: fee 0.50% per side plus slippage 0.10% per side (primary). Fee 0.90% reported as a sensitivity only.
- Comparison: holding the same coin from the same first eligible Sunday, same costs.
- Code: the simulator functions of `multisymbol_trend_20261015/ms_trend.py` (SHA-256 550dc2ea708c2a37...), loaded by hash and not edited, called by a short new runner that only supplies the 12 coins and periods. The runner is reviewed before the run. Simulator check before any result is read: the runner must reproduce the published SOL standalone row of `ms_trend_result.json` exactly from the October data.

## Periods (same as the October test)
- D: first Sunday on or after 2019-01-01 to 2023-12-31. H: first Sunday on or after 2024-01-01 to 2026-10-11.
- Each coin starts at its first eligible Sunday in each period.
- MATIC: evaluated only to its last full trading week before delisting (2025-10-14); no conversion to POL is modelled.

## Classification (frozen; written to `research/symbol_coverage.csv`, family `trend_28d_volscaled_standalone`)
- CANDIDATE (for further portfolio research only): trend Sharpe >= hold Sharpe AND trend max drawdown < hold max drawdown, in BOTH D and H.
- REJECTED_UNDER_TESTED_CONDITIONS: trend Sharpe < hold Sharpe in BOTH D and H.
- INCONCLUSIVE: otherwise, or fewer than 365 days of data in D.
- None of these statuses authorizes trading.

## What this test can and cannot show (stated before the run)
- Coins listed on Coinbase after about the end of 2022 cannot reach CANDIDATE or REJECTED under this frozen rule: they lack 365 days in D. INFERRED from the October-19 listing data: likely only APT, INJ, OP and MATIC qualify; ARB, SUI, BONK, PEPE, WIF, PYTH, JTO and BNB are expected to be INCONCLUSIVE by construction. For them the H comparison is reported descriptively, labelled "H only", and does not change their status.
- 0.10% slippage is likely too low for the smallest coins; the 0.90% fee sensitivity is the only check.
- Survivorship: the 12 were chosen from today's universe; that is acceptable for a coverage record, not for a profitability claim.

## Trial accounting
12 standalone trials added to the ledger (one per coin), plus the fee sensitivity reported only.

## Steps after approval, each stopping on failure
1. Freeze this file (hash in the work log).
2. Fetcher change and tests; independent review.
3. One download; hashes; data report (listing dates, gaps, delisting).
4. Runner; independent review; simulator check.
5. One run. Result, README, ledger rows and coverage rows written; then stop for the owner.

## Case against
- Most of the 12 are too new for a two-period verdict, so the test mainly records structure, not edge. A forward observation would say more about the newest coins, but takes months.
- The rule already failed as a 10-coin portfolio (October) and mostly cut drawdowns without improving Sharpe. Applying it to 12 more coins is a coverage step, not a new idea; it adds 12 trials to the count.
- Coinbase USD fees for a EUR-based account and conversion costs are not modelled.
