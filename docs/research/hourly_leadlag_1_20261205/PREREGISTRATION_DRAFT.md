# HOURLY-LEADLAG-1 (Study A): do completed BTC and ETH hourly moves predict other Coinbase coins? (DRAFT r1, NOT FROZEN)

Status: draft r1, 2026-12-05, former research AI; owner approved writing it (2026-12-05). Covers P04 at hourly
frequency; companion to XSECT-CHAR-1 H5 (daily, weekly holding). Running it needs code, tests, independent review and
a separate owner run approval. No data read for this design beyond archive READMEs and inventories.

## 1. Question
After accounting for a coin's own recent returns and the common market move, does the last completed hour's BTC or
ETH return predict the coin's return over the next 1, 2, 4 or 8 hours? If so, is the effect large enough to survive
Coinbase costs, and in which liquidity tier?

Competing explanations, each with a control: simultaneous market move (equal-weight universe return), own momentum or
reversal (own 1-hour and 4-hour returns), stale prices in thin coins (liquidity-tier split and the requirement of a
traded hour), costs (break-even reporting).

## 2. Data (existing archives only)
- `docs/research/raw_archives_20261009/coinbase_hourly_prior10m.tar.xz` (about 2025-10-09 to 2026-08-09) and
  `coinbase_hourly_last60d.tar.xz` (2026-08-10 to 2026-10-08): Coinbase hourly candles, 395 USD products, fields
  ts, open, high, low, close, volume (README). SHA-256 per `SHA256SUMS_archives.txt` and `SHA256SUMS_inputs.txt`.
- Known limits: products are those listed at fetch (survivorship); the October 27 audit found outages common to all
  products (2025-10-25 16:00-21:00, 2026-05-08 02:00-07:00 UTC) and internal gaps (OP, PYTH, WIF); OHLC values were
  not validated.
- **Not a holdout.** This data was used by the 2026-10-09 strategy search, the short-hold study (168 results) and the
  2026-10-12 leader studies. Those studied own-coin momentum and leadership, not BTC/ETH-conditioned prediction, but
  every result here is exploratory on previously examined data and its trial count includes them (section 6).

## 3. Universe and predictors (fixed)
- Leaders: BTC-USD and ETH-USD (named because the hypothesis is about them; they are predictors, not targets).
- Targets at hour t: every other product, excluding E6's stablecoin and wrapped list, with a traded candle (volume
  above 0) in each of the last 5 hours and at least 600 of the last 720 hours, and median hourly dollar volume over
  the last 720 hours of at least USD 10,000. Liquidity terciles by that median, recomputed each day.
- Predictors, all from candles that closed by the end of hour t: own return over hour t; own return over hours t-3..t;
  equal-weight return of all eligible targets over hour t (market); BTC return over hour t; ETH return over hour t.
  Continuous values; no thresholds.
- Outcome: log return from the open of hour t+1 to the open of hour t+1+k, k in {1, 2, 4, 8}. Any missing hour inside
  the predictor window or the holding window removes the observation (no bridging; counted).

## 4. Tests
- Pooled regression per k of the outcome on the five predictors. Primary test: BTC and ETH coefficients jointly zero
  (Wald), with standard errors clustered by hour (all coins share each hour's shocks) and Newey-West over k-1 lags
  for overlapping outcomes.
- Liquidity spillover (declared): the same regression with BTC x tercile interactions; test that the BTC coefficient
  is larger in the lowest tercile.
- Multiple testing: Holm across 5 tests (4 horizons + 1 spillover) at 5% family-wise, discovery window only
  (2025-10-09 to 2026-08-09). Confirmation (2026-08-10 to 2026-10-08): same sign required, t reported.
- Economic check (all reported; a verdict only for PREDICTIVE horizons): buy a target at the open of hour t+1 when its
  fitted k-hour return exceeds the round-trip cost, sell at the open of t+1+k; fitted values from discovery-window
  coefficients only. Costs per side: 0.50% fee + 0.10% slippage (primary), 0.90% + 0.25% (sensitivity), and a 0.25%
  maker-fee case labelled hypothetical (fills unproven). Report gross and net per trade, trades per day, break-even cost
  per side by tercile, concentration by coin, and net results with the top 5 coins removed.
- Entry delay: the economic check is repeated with entry one hour later; a large drop shows the effect lives inside
  the first hour and is unlikely to be capturable.

## 5. Verdicts
PREDICTIVE (Holm pass and confirmation sign), ECONOMIC_CANDIDATE (PREDICTIVE and net per trade above 0 at the primary
cost in both windows), PREDICTIVE_NOT_ECONOMIC, NO_EVIDENCE_UNDER_TESTED_CONDITIONS, BLOCKED_DATA (fewer than 50
eligible targets in more than 10% of hours). Prior expectation, stated so it can be checked: at a round trip near 1.2%,
an hourly effect must be large; INFERRED low prior from the hourly families' +0.35-0.45% gross per trade
(`../exit_variants_spec_20261114/RESULTS.md`, CLAIMED).

## 6. Trial accounting
5 tests here, plus the 2026-10-09 strategy-search and short-hold trials and the 2026-10-12 leader studies on the same
archive, stated by count from the trial ledger before freeze.

## 7. Open points for review
1. 720-hour eligibility and the USD 10,000 floor are judgement calls; Phase 0 reports their effect on counts only.
2. Whether ETH should be tested separately from BTC (here: jointly, then reported separately, not tested separately).
