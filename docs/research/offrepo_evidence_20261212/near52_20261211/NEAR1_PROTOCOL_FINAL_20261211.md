# NEAR-1 — final evaluation proposal for owner authorization (2026-12-11)

Supersedes the proposal section of `NEAR52_ASSESSMENT_20261211.md`. That file stays unchanged as the record of the earlier assessment and its errors. Nothing is run, fetched or written to the repository by this document. Labels: SHOWN, CLAIMED, INFERRED, UNVERIFIED.

## 0. What changed and why
- **Cost arithmetic corrected (§5).** My earlier table gave the *absolute* cost hurdle of the strategy and labelled it the gross *excess* needed over a benchmark. A relative hurdle must net out the benchmark's own trading costs. I also compared that hurdle with half of the published long-short spread. That mixes a long-short leg with an absolute long-only cost, and is withdrawn.
- **Historical-high coverage** is now defined by explicit validity rules and Phase 0 checks (§3).
- **Validation:** historical replication, historical holdout and unseen forward validation are now three separate stages (§6).
- **Added:** trial accounting (§8), uncertainty and power (§7), and delisting treatment (§4).
- **No parameter variants added.** One signal definition, one window (52 weeks), one portfolio rule, two pre-declared cost levels.

## 1. Evidence status carried forward
- **Publisher's introduction, as reported by the owner** (CLAIMED; I could not read it):
  - significant equal-weighted and value-weighted long-short returns;
  - robustness across 13–100-week formation windows;
  - predictability beyond conventional momentum.
- **Long-leg evidence: UNRESOLVED.** The paper's leg-level tables were not read. The nearest read evidence is Fičura (1-week high): top quintile alone +0.69% per week, t 0.83 (`scout_lead_classification_20261206/build_v1.py`, T04#4).
- **This doesn't block the test.** NEAR-1 measures the long-only economics directly. If the PDF becomes available before freeze, the only permitted change is aligning the nearness definition, by owner decision. Otherwise the protocol freezes as written.

## 2. Data
- **Source:** `cryptkeep_data_archive/xs_momentum_20261012_candles_v1/` (PACKAGE d71001f6…; SHA256SUMS must verify):
  - 492 Coinbase USD daily products, 89 delisted at fetch, to 2026-10-11;
  - record fields: time, low, high, open, close, base volume.
- **Secondary:** CMC weekly snapshots for market cap (mapped subset; size control only).
- **Prior exposure (SHOWN, `trial_ledger_reconciliation_20261015/data_overlap.csv` row D_XS):** this archive is "SEEN 2018-2026 by E6". No nearness statistic has been computed on it.

## 3. Signal and historical-high coverage (fixed before any data is read)
- **Nearness** = the close on signal Sunday d ÷ the maximum **valid** daily close over the 365 calendar days ending on d, inclusive.
- **A valid candle** has all four prices, volume > 0, and low ≤ close ≤ high. Invalid candles count neither toward the maximum nor toward coverage.
- **Coverage requirement:**
  - the first valid candle is at least 365 days before d (at least a year of Coinbase history);
  - at least 330 valid candles in the window;
  - no run of more than 7 consecutive missing or invalid days inside the window.
- **Redenomination screen:** XSECT-CHAR-1 §7. A product flagged at any point in the window is ineligible for that week, which covers MKR to SKY, MATIC to POL and similar cases.
- **Phase 0 checks** (counts and data checks only, no returns):
  - eligible counts per week, and exclusions by reason;
  - the 15 products with internal gaps (PROVENANCE.md) listed, with the weeks each is excluded;
  - a seeded random sample of 25 (product, d) maximum-close values recomputed by hand from raw candles;
  - a diagnostic: the share of eligible coins whose maximum close falls on a day with volume below that coin's own 365-day 5th percentile. This is reported only, not used as a filter.
- **Coverage expectation (SHOWN, INVENTORY.csv, before filters):** 38 products had at least 365 days of history on 2022-01-01, 133 on 2023-01-01 and 211 on 2024-01-01.
- **Gate:** at least 30 eligible coins in every included week, and at least 100 weeks in Period A. Otherwise **BLOCKED_DATA**: insufficient evidence, not failure.

## 4. Universe, timing and delisting
- **Eligibility:** XSECT-CHAR-1 §4 rules (exclusions; 110 of 120 days; no gap over 3 days in 60 days; 30-day median dollar volume of at least $100,000; redenomination screen), plus §3 above. Evaluated at d using data up to d only.
- **Timing:** decide at Sunday's UTC close; trade at Monday's open; hold to the next Monday's open.
- **Delisting:**
  - A product stays eligible until its last candle. No delisting notice or future status is used.
  - **A held coin with no valid open at the exit date** exits at the first later valid open within 7 days, at that price less costs.
  - **If there is none,** the position is valued at 0% (primary), 50% or the last close. The last two are reported sensitivities, not strategy variants.
  - Reported: the number of delisting exits and their P&L contribution.
- **Survivorship:** products delisted before about 2022 are absent (PROVENANCE.md). The test starts in 2022, which limits but doesn't remove the bias. Its size is UNVERIFIED and stated as a limitation.

## 5. Costs — corrected arithmetic
- **Definitions:**
  - Weekly one-way turnover T = ½ Σ|w_target − w_drifted|, where w_drifted are the weights after the week's price moves. It includes reweighting to equal weights and membership changes.
  - Cost per week = c × Σ|Δw| = **2cT** of NAV.
  - The first purchase and the final sale are included.
- **Absolute hurdle** (strategy breaks even before any benchmark): gross weekly return ≥ 2c·T_s.
- **Relative hurdle** against a benchmark charged the same costs: gross weekly excess ≥ **2c·(T_s − T_b)**. If T_s ≤ T_b, costs favour the strategy.
- **Reported break-even cost per side** = gross weekly excess ÷ (2(T_s − T_b)), for each benchmark, overall and by dollar-volume tercile.
- **Illustration** (INFERRED; T_s and T_b are unmeasured). Relative hurdle in gross weekly excess:

  | T_s − T_b | At c = 0.75% (0.50% fee + 0.25% slippage) | At c = 1.15% (0.90% + 0.25%) |
  |---|---|---|
  | 15% | 0.225% | 0.345% |
  | 30% | 0.45% | 0.69% |
  | 45% | 0.675% | 1.035% |

- **Benchmark turnover differs by benchmark (INFERRED):**
  - The equal-weight universe benchmark trades only to restore equal weights and to admit or drop coins. Its turnover is probably a few percent a week.
  - The momentum benchmark's turnover may be close to NEAR-1's or above it. In that case the relative hurdle against it is small, or the comparison even favours NEAR-1.

## 6. Three stages of evidence, kept separate
| Stage | Window | What it is | Can it promote? |
|---|---|---|---|
| A — replication | first eligible Monday to 2024-12-30 | Probably overlaps the paper's sample (period UNVERIFIED). A different venue and universe, so a replication, not independent discovery. | No |
| B — historical holdout | 2025-01-06 to 2026-09-28 (last exit 2026-10-05) | Fixed in advance and not yet used for nearness, but the data was already seen by CryptKeep (E6) and may overlap the end of the paper's sample (SSRN posted 2025-08). **Historical confirmation, not unseen data.** | No |
| C — unseen forward validation | candles after 2026-10-11, from the freeze date, at least 52 weekly decisions | The frozen rule applied to data that didn't exist at freeze. It is recomputable from public candles, so no live collector is needed. **Needs a separate future authorization to fetch candles.** | Yes: the only stage that can |

**Historical verdicts:**
- **ECONOMIC_CANDIDATE:**
  - the predictive test passes in A with the same sign in B;
  - the long-only account's net weekly excess over **both** the equal-weight universe and the momentum account is above 0 at c = 0.75% in A and in B;
  - absolute net return beats cash in both;
  - less than half of net profit comes from the bottom dollar-volume tercile.
- **PREDICTIVE_NOT_ECONOMIC:** the signal is informative but the long-only economics fail. The cause is classified as costs, turnover, overlap with momentum, or the low-liquidity tercile.
- **NO_EVIDENCE_UNDER_TESTED_CONDITIONS:** not significant conditional on 52-week momentum, or the sign reverses in B, **and** the power condition in §7 is met.
- **INCONCLUSIVE:** the power condition isn't met.
- **BLOCKED_DATA:** the Phase 0 gate fails.

**Stage C pass condition, fixed now:**
- the net mean weekly excess over the equal-weight universe is above 0 at c = 0.75%;
- the 90% bootstrap interval excludes a loss larger than the c = 0.75% relative hurdle.

The minimum is 52 weeks. Stage C is a forward test of a frozen rule, not a tuning period.

## 7. Uncertainty and power
- **Predictive test:** a weekly Fama–MacBeth regression of the holding-week return on rank-scaled nearness. Controls, all rank-scaled:
  - 28-day return;
  - 52-week return, skipping the last week;
  - 7-day return;
  - log 30-day median dollar volume;
  - Amihud illiquidity;
  - 30-day volatility;
  - the maximum daily return over 30 days;
  - log market cap, on the mapped subset, as a secondary.

  Newey–West t with 4 lags. Pass: t ≥ 1.96 for nearness **with the 52-week-return control**.
- **Conditional check (descriptive):** nearness quintile spreads within 52-week-return terciles.
- **Account statistics:** weekly net excess series against each benchmark.
  - Stationary block bootstrap: mean block 4 weeks, 10,000 resamples, seed fixed at freeze.
  - 90% and 95% intervals for mean weekly excess (also annualised) and for the break-even cost per side.
  - Leave-top-3-weeks-out, by calendar year, and maximum drawdown.
- **Power (INFERRED, reported with realised values):**
  - Minimum detectable annual excess at t = 2 ≈ 2 × TE ÷ √years.
  - With about 4.5 historical years and TE of 25–40% a year, that's about **24–38% a year**.
  - **Power condition:** a non-positive result counts as NO_EVIDENCE only if the realised minimum detectable effect is below the annualised c = 0.75% relative hurdle against the equal-weight universe. Otherwise the verdict is INCONCLUSIVE.

## 8. Trial accounting
- **This study:**
  - 1 predictive hypothesis (one Fama–MacBeth test);
  - 1 long-only strategy at 2 cost levels = **2 strategy cells**.
- **Not counted as strategy cells:** benchmarks (equal-weight universe, momentum account, BTC, cash), delisting-valuation sensitivities, tercile splits and the double sort. These are reported, not selected.
- **Same archive (ledger SHOWN):** E6, 9 configurations (1 primary + 8 sensitivities). Nominal count for the Deflated Sharpe = 2 + 9 = **11**. If XSECT-CHAR-1 runs first, its 14 cells are added.
- **Literature-level selection:** the authors studied 30-day (2022 working paper) and 13–100-week windows. NEAR-1 adopts the published 52-week headline without searching. Their number of trials is unknown and is stated as a limitation, not estimated.
- **Nominal versus independent:** weekly holding periods don't overlap, but returns are correlated across coins and across Stages A and B. The counts are nominal and are not presented as independent trials.

## 9. Benchmarks and account
- **Account:** one continuous $1,000 account holding the top nearness quintile, equal weight.
  - Only the differences are traded, with costs on traded notional.
  - Cash when the quintile has fewer than 5 coins; idle cash earns 0.
- **Benchmarks,** all under identical rules and costs:
  1. the equal-weight eligible universe;
  2. the top 52-week-return quintile (the incremental-value test);
  3. BTC buy-and-hold;
  4. cash.

## 10. Resources and authorization requested
- **Build:** one script reusing XSECT-CHAR-1/E6 loading, about one day. Synthetic tests (look-ahead, validity rules, netting, turnover definition, delisting valuation, bootstrap seed). Hand checks against raw candles.
- **Review:** one independent review before the run, and verification afterwards.
- **Compute:** minutes. **No new data and no spend** for Stages A and B.
- **Authorization requested now:** freeze this protocol, then run Phase 0, A and B once.
- **Later, separate decision:** Stage C (one public candle fetch after at least 52 weeks).
