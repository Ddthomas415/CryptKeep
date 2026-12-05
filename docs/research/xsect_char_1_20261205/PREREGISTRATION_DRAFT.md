# XSECT-CHAR-1: seven cross-sectional characteristics on Coinbase USD coins (DRAFT r1, NOT FROZEN)

Status: draft r1, 2026-12-05, former research AI. Covers proposals P03, P04, P05, P10 and P15 of the 20-proposal review
(`../proposal_review_20261205/REVIEW.md`). Owner approved writing it (2026-12-05, "carry on" in reply to the specific
proposal). Running it needs code, tests, an independent review of this draft and the code, and a separate owner run
approval. No data has been read for this design beyond file inventories and one record of each archive (format check).

## 1. Question
Do seven declared characteristics, each tested separately, predict next-week returns across Coinbase USD coins beyond
simple controls? Where they do, does a long-only portfolio on the favourable side beat the same universe after
Coinbase costs, and at what cost per side does it stop doing so?

The seven are separate hypotheses. They share one data pass and one universe. They are never combined into one signal
in this study. Each gets its own verdict and its own trial-ledger rows.

## 2. Data (existing archives only; no download, no new API request)
- Daily candles: `cryptkeep_data_archive/xs_momentum_20261012_candles_v1/` (PACKAGE.SHA256 d71001f6...; SHA256SUMS
  must verify). 492 USD products, 89 delisted at fetch, 2017 to 2026-10-11. Record format SHOWN: [time, low, high,
  open, close, volume], volume in base units; dollar volume = close x volume (as in E6 `xs_momentum.py` line 20).
- Supply and age (H4 only): CMC weekly snapshots, 2018-11-04 to 2026-10-04, 414 files
  (`docs/research/raw_archives_20261009/cmc_weekly_and_trending.tar.xz`). Fields SHOWN: id, symbol, slug, rank,
  price, 24h volume, market cap, change, date added, tags. Supply is approximated as market cap / price.
- Coinbase to CMC identity: `docs/research/coinbase_tradable_entrants_20261019/identity_map_v3/identity_map.json`
  (383 CMC IDs). Unmapped products have no H4 value; they stay in the universe for H1-H3 and H5-H7.
- Known data risks (PROVENANCE.md): the downloader could save silent gaps; 15 products have internal gaps; products
  delisted before about 2022 are absent, so survivorship bias is reduced, not removed. Coinbase is a regulated venue,
  so wash-volume corruption of volume measures should be smaller than on unregulated venues (INFERRED, scout
  `2026-10-29_1144Z_T05.md` line 79).

## 3. Timing (same convention as E-series and the CTREND-OOS draft)
- Decision at the Sunday daily close (UTC); everything used is known by then.
- Holding return: Monday open to next Monday open. Characteristics use days up to and including the signal Sunday.
- No price filling. A held coin with no candle at an exit open exits at the first later open within 7 days; with none,
  it is valued three ways: 0% (primary), 50%, last close.

## 4. Universe (point in time, Coinbase data only)
At each signal Sunday d, a product is eligible if:
- its base asset is not excluded: E6's stablecoin and wrapped list (`xs_momentum.py` line 7) plus any base containing
  "USD", plus tokenized and liquid-staking assets on the fixed list in the CTREND-OOS draft (D10), written before freeze;
- it has a candle on d and at least 110 candles in the 120 days to d, with no internal gap of more than 3 days in the
  last 60 days;
- its median daily dollar volume over the 30 days to d is at least USD 100,000 (fixed nominal floor);
- it is not flagged by the redenomination screen (section 7) in the 120 days to d.
BTC and ETH are included like any other coin. No condition uses anything after d.

Periods (Monday entries): discovery from the first Monday at which at least 30 products are eligible (set by
Phase 0, counts only) to 2024-12-30; confirmation 2025-01-06 to 2026-09-28 (last exit 2026-10-05; data end
2026-10-11). INFERRED from listing history: the discovery start will fall in 2020 or 2021.

## 5. The seven characteristics (all fixed here)
Daily illiquidity ILLIQ_t = |ln(close_t / close_t-1)| / dollar volume_t, on days with dollar volume above zero.

| ID | Proposal | Characteristic at d | Predicted sign | Source of the sign |
|---|---|---|---|---|
| H1 | P03 | Liquidity instability: standard deviation / mean of ILLIQ over the 60 days to d | + | Yadav 2026 (CLAIMED; paper unread, windows unknown, so 60 days is a porting choice) |
| H2 | P03 | Illiquidity level: mean ILLIQ over 60 days | + | illiquidity premium literature (CLAIMED) |
| H3 | P10 | Abnormal volume: ln(mean dollar volume, days d-6..d / mean dollar volume, days d-96..d-7) | - | Garfinkel, Hsiao, Hu 2025 (SHOWN at abstract level) |
| H4 | P15 | Supply growth: ln(supply at d / supply 12 weeks earlier), supply = CMC cap / price | - | dilution literature (CLAIMED) |
| H5 | P04 | Expected catch-up: beta_i x leader-basket return over d-6..d, where beta_i is the 60-day daily beta of coin i on the leader basket (the 5 eligible products with the highest 30-day median dollar volume, excluding i, equal weight) | + | lead-lag literature (CLAIMED); one leader basket only, no LASSO |
| H6 | P05 | Interaction: 28-day return rank x illiquidity-level rank | two-sided | Mercik et al. 2025 (SHOWN at abstract level) |
| H7 | P05 | Interaction: last-7-day return rank x 30-day volatility rank | two-sided | same |

Why H5 is not a plain "laggard" variable: the equal-weight market return minus a coin's own return ranks coins exactly
like the reversal control, so it would add nothing. Scaling the leader return by each coin's beta does vary across
coins.

Not tested here, stated so it is not mistaken for a null: P10's conditioning on margin or derivative availability
(no dated data on file); P15's unlock events (paid data); P04's minute-frequency effects.

## 6. Tests
**Predictive test (one per hypothesis).** Weekly cross-sectional regression of the holding-week return on the
characteristic's cross-sectional rank, scaled to [-0.5, 0.5], plus the controls, each also rank-scaled: log 30-day
median dollar volume; 30-day daily volatility; 28-day return (E6's momentum definition); last-7-day return. For H1 and
H6 the illiquidity level is also a control. For H6 and H7 both components enter alone as well. Time-series mean of
the weekly slopes, Newey-West t with 4 lags (Fama-MacBeth). Discovery period only.

**Multiple testing.** Holm adjustment across H1-H7 at a 5% family-wise level, two-sided. A hypothesis is
PREDICTIVE only if it passes Holm in discovery and its confirmation-period mean slope has the same sign (no
significance required in the shorter period; its t is reported).

**Economic test (PREDICTIVE hypotheses only; reported for all, labelled descriptive for the rest).** Long-only top
quintile on the favourable side (for two-sided H6 and H7, the side the discovery slope picks), equal weight,
rebalanced weekly; comparator: equal-weight portfolio of the same eligible universe at the same costs (declared
here). Costs on traded notional, both sides, including the first purchase and final sale: 0.50% fee + 0.25%
slippage per side (primary), 0.90% + 0.25% (sensitivity). Report the break-even cost per side at which net excess
over the comparator reaches zero, overall and within dollar-volume terciles of the universe. Small-coin execution
costs are not measured anywhere in the repo (E1 covers BTC and ETH only), so every economic result is labelled
provisional and is read through the tercile break-evens.

**Verdict per hypothesis** (result statuses as AGENTS.md defines them; none is a strategy rejection):
- ECONOMIC_CANDIDATE: PREDICTIVE, and the long-only portfolio's mean weekly net excess is above 0 at the primary cost
  in both periods under the 0% delisting valuation, and its Deflated Sharpe is reported.
- PREDICTIVE_NOT_ECONOMIC: PREDICTIVE, economic condition not met. Cause classified (costs, turnover, side).
- NO_EVIDENCE_UNDER_TESTED_CONDITIONS: Holm not passed or confirmation sign reversed. Scope stated.
- BLOCKED_DATA: Phase 0 gate failed for that hypothesis.
A CANDIDATE is not a strategy and does not authorize a backtest of a combined signal, a paper track or live use.

Deflated Sharpe trial count: 14 portfolio variants in this study (7 hypotheses x 2 cost levels), plus every earlier
cross-sectional trial on this archive in the trial ledger (E6 and its sensitivities), stated by count.

## 7. Phase 0: data gate (counts and metadata only; no returns, no characteristic values)
- Every SHA-256 verifies; candle row counts equal INVENTORY.csv.
- Weekly eligible counts: discovery start = first Monday with at least 30 eligible; every later week at least 30, else
  that week is skipped and counted. If more than 10% of weeks are skipped, the study is BLOCKED_DATA.
- H4 coverage: mapped eligible coins with a CMC snapshot on d and 12 weeks earlier; at least 25 per week in 90% of
  weeks, else H4 alone is BLOCKED_DATA.
- Redenomination screen: a day where close changes by more than a factor of 10 and base volume moves the opposite way
  by more than a factor of 5 is flagged. Each flagged product-day is listed and adjudicated as a unit change or a
  genuine move before any return is computed; unit changes split the product into two series.
- Delisted products: last candle dates cross-checked against `research/coinbase_listing_stepB_20261019/listings_v2/`
  where present; mismatches recorded as data failures.

## 8. What this study cannot establish
- Profitability after real small-coin execution costs (unmeasured).
- Anything about the original papers' results: windows, universes and costs differ (H1's paper was not read).
- Repeatability beyond one confirmation period of about 21 months.
- Combined-signal or portfolio value; each characteristic is judged alone.

## 9. Open points for the independent review
1. The 60-day window for H1 and H2 is a porting choice; the paper's window is unknown.
2. The USD 100,000 floor and the 30-coin minimum are judgement calls; Phase 0 counts will show how many weeks they
   cost before any return is seen.
3. Whether the leader basket in H5 should be fixed (BTC, ETH) instead of data-chosen; this draft uses the
   dollar-volume top 5 so that no symbol gets default priority.
4. Whether equal weight is the right primary for the long-only leg; dollar-volume weighting would be closer to
   tradable capacity.
