# AFC-005: financial-uncertainty (FINU) data qualification (2026-12-12)

**Scope:** one bounded session.
- **Acquired:** only the two public releases needed for the two-vintage comparison, plus the producer's public folder listing (names and dates only).
- **Not done:** no strategy replay, no portfolio returns, no parameter variants, no spending, no accounts, no repository change.

**Labels:** SHOWN (computed or read from a saved file), CLAIMED (third-party text), INFERRED, UNVERIFIED.

## 1. The producer's historical vintages
**Source:** the producer's public "Vintages" folder (linked from the uncertainty-data page), listing saved 2026-12-12 07:52 UTC (`raw/drive_folder_listing_20261212.html`, `raw/producer_vintage_listing_20261212.json`). SHOWN.

- **Coverage:** **27 vintage files**, with data-end months from **2014-12 to 2026-06**. The cadence is semiannual (data ending June and December), plus 2015-04, 2020-04, 2025-03 and 2025-04.
- **Two file families:** `MacroFinanceUncertainty_*` and `MacroFinanceRealUncertainty_*` (2016-12 → 2021-06, and 2026-06). Their contents may differ; not inspected.

**Release dates and publication delay** (folder "modified" dates; data-end month → date shown):

| Vintages | Date shown | Delay after data end |
|---|---|---|
| 2020-04 / 2020-06 / 2020-12 | Aug 14 2020 / Sep 1 2020 / Mar 17 2021 | 1.5 / 2.0 / 2.5 months |
| 2021-06 / 2021-12 | Aug 16 2021 / Feb 24 2022 | 1.5 / 1.8 |
| 2022-06 / **2022-12** | Sep 6 2022 / **Feb 21 2023** | 2.2 / 1.7 |
| 2023-06 / 2023-12 | Aug 11 2023 / Feb 12 2024 | 1.4 / 1.4 |
| 2024-06 / 2024-12 | Aug 7 2024 / Feb 14 2025 | 1.2 / 1.5 |
| 2025-03 / 2025-04 / 2025-06 | Jun 2 / Jun 8 / Aug 21 2025 | — / — / 1.7 |
| 2025-12, 2026-06 | not shown in the listing | 2026-06: zip members dated **2026-08-05** (1.2) |
| 2014-12 … 2019-12 (most) | **Jun 11 2020** (one batch re-upload); 2016-12: Jun 16 2017; 2017-06: Aug 16 2017; 2015-04: Aug 20 2019 | **original release dates UNVERIFIED** |

**Matches to ALFRED's two vintages** (SHOWN):
- **2022-12 release:** folder date Feb 21 2023; the zip's members are timestamped 2023-02-21; ALFRED's first vintage is 2023-02-23.
- **2026-06 release:** zip members timestamped 2026-08-05; ALFRED and FRED show 2026-08-05. The 2026 values match FRED exactly (Apr 0.956482, May 0.941553, Jun 0.939739).

**Downloads:** both releases came from the producer (`raw/producer_download_manifest.json`, with sha256), because ALFRED's CSV endpoint returned an empty reply through this session's proxy.

**Decision-date availability:**
- **Rule:** a decision on date D can use only the latest release dated on or before D. FINU is then known only through that release's data-end month, so at decision time it is **1.2 to about 8 months stale**.
- **Construction consequence:** a point-in-time beta must end its window at the last published month. That is a timing adaptation, not a change of hypothesis.
- **Folder dates are conservative:** a later upload date can only delay availability. The risk is different: a re-uploaded file may hold revised content. Zip member timestamps give an independent production date; they verified both files used here.

## 2. Two-vintage revision comparison (SHOWN; `vintage_compare.json`, script `finu_vintage_compare.py`)
**Method:**
- **Construction (Colak, as described):** for each coin and formation month m, regress monthly returns over m−24…m−1 on **lagged** one-month-ahead FINU (h = 1). Require ≥12 consecutive monthly returns. Form terciles by count.
- **Data:** existing Coinbase USD daily candles (archive verified against its own SHA256SUMS), monthly closes, stablecoins and "USD" bases excluded.
- **Simplification:** the risk-free rate is not subtracted. It is identical under both vintages, so it does not affect the comparison.

**The two series** (h = 1, 2014-01 → 2022-12, 108 months):
- level correlation **0.9995**; change correlation **0.998**;
- mean absolute revision **0.0039** (series SD 0.17); maximum **0.031**, at **2022-12**, the old vintage's end point.

**Signal comparison** (26 formation months, 2021-01 → 2023-02; 15 → 139 coins):

| Measure | All eligible coins | Largest-50 proxy* |
|---|---|---|
| Spearman rank correlation of betas | mean **0.994**, min 0.967 | mean 0.993, min 0.963 |
| Low-tercile membership agreement | mean **97.1%**, median 100%, min 80% | mean 97.0%, min 80% |
| Overall tercile agreement | mean **96.3%**, min 76.5% | mean 96.1%, min 76.5% |
| Low-tercile monthly turnover | 19.9% (2022-12 vintage) vs **18.4%** (2026-06 vintage) | — |

\*Top 50 by trailing 30-day median dollar volume, a liquidity proxy for Colak's largest 50 by market cap.

**Asset coverage** (coins with ≥12 consecutive monthly returns, SHOWN in `eligible_counts_by_month.json`):

| | 2018-07 | 2019-07 | 2020-07 | 2021-01 | 2022-01 | 2023-01 | 2024-01 | 2026-07 |
|---|---|---|---|---|---|---|---|---|
| Eligible coins | 3 | 4 | 11 | 15 | 35 | 127 | 202 | 279 |

**What this establishes:**
- Revisions between the 2023 and 2026 views barely change beta rankings or terciles.
- **Limit:** the comparison mostly measures revision of *interior* months. A point-in-time decision always uses the newest (end-point) values, and those revise most (the maximum revision here was the end point, about 8× the mean). End-point effects need the semiannual vintages.
- **Implied cost:** turnover of about 19% a month in the low tercile is about 4.6× capital a year traded two-sided. At 55/95 bp per side that is **2.5–4.3% a year**, below the earlier 25% scenario (3.3–5.7%). Equal-count approximation; market-cap weighting not modelled.

## 3. Why Colak's Table 8 returns are so large (independently confirmed: largest 50, low FINU: 30.1% a month excess, 19.6% three-factor alpha)
**Scale check** against the existing archive (SHOWN; descriptive market statistics only, `return_scale_descriptives.json`):

| | Arithmetic monthly mean | Geometric monthly |
|---|---|---|
| Top 50 liquid Coinbase coins, equal weight, **2021** (a mania year) | 15.3% | 10.8% |
| Same, 2021-01 → 2026-10 | 2.2% | −0.8% |
| BTC, 2018–2021 | 5.0% | 2.5% |
| **Colak low-FINU tercile of the largest 50** (portfolio months ≈2016–2021) | **30.1%** | not reported |

So 30.1% a month is about **2× the liquid-coin mean in the 2021 mania**, sustained over a multi-year sample that includes the 2018–2019 bear market. That is not credible as capturable long-only performance (INFERRED).

**Likely explanations, in order of evidential support:**
1. **Arithmetic means of extremely skewed returns** (SHOWN in our data). Coin-month p99 is +128% to +194% and the maximum +831%. In 2021 the mean was 12.0% against a median of 3.0%. A market-cap-weighted tercile of about 16 coins is dominated by a few 5–10× months. The geometric return, the one an investor captures, is far lower. Portfolio-sort tables normally report arithmetic means; that Colak's do is UNVERIFIED.
2. **A persistent uncertainty level confounded with the 2017 boom** (SHOWN for FINU; INFERRED for the mechanism):
   - FINU's month-to-month autocorrelation is 0.977, and its yearly mean hit a trough of **0.694 in 2017**, exactly during the crypto mania.
   - A 24-month beta on the FINU *level* gives the most negative betas to coins that rose most while FINU was low, so the "low-FINU" tercile becomes a proxy for boom winners and then rides their continuation.
   - In 2021–2026 the beta–12-month-momentum rank correlation averages −0.12 but swings from −0.57 to +0.69 (SHOWN, `beta_characteristic_correlations.json`). The momentum loading is regime-dependent, not stable.
3. **Noisy betas collect volatile coins** (SHOWN): |beta| correlates with return volatility (mean rank correlation 0.44). Extreme terciles, including the low one, over-sample high-volatility coins, which amplifies point 1.
4. **Data and universe** (UNVERIFIED for Colak): CMC prices and market caps for thinly traded coins in 2014–2021. A top-50-by-market-cap list can include coins with inflated or illiquid caps.
5. **Few independent months:** an alpha of 19.6% left after three crypto factors indicates the factors do not span 2017-type episodes. It is not evidence of a persistent premium.

**Conclusion:** the size of the reported returns is more consistent with sample period, arithmetic averaging and beta–boom confounding than with a capturable premium (INFERRED). That is a reason for caution, not demonstrated failure. Nothing was tested.

## 4. Revised-data discovery vs genuine point-in-time validation

| | Revised-data discovery | Point-in-time validation |
|---|---|---|
| **FINU input** | the latest vintage (2026-06) | the release available at each decision date (producer vintages 2020-12 → 2026-06; folder or zip dates) |
| **Feasible window on CryptKeep's archive** | **2022-01 → 2026-11** (≈59 formation months, 35 → 280 coins). Earlier months are too thin (≤15 coins), so **Colak's 2014–21 sample cannot be reproduced on Coinbase data** | the same window, if about 12 more vintage files are acquired and their production dates checked |
| **Revision risk** | small for rankings on the 2021–23 overlap (§2) | none by construction, but needs a stale-window adaptation (§1) |
| **What a result would mean** | the sign replicates out of Colak's sample, on a different universe | it was available and actionable as of each decision |
| **Remaining methodological barriers** | the universe differs from CMC's; market-cap weights only from CMC weekly snapshots (2018-11 → 2026-10); beta–momentum confounding must be controlled | the same, plus release dates for re-uploaded pre-2020 files (irrelevant here, since the window starts in 2022) |
| **Execution-only (not discovery) limits** | EUR coverage (14 of 25 mandate assets), fees, liquidity | the same |

## 5. What authorization would be needed next (none requested in this submission)
1. **Point-in-time inputs:** download the 12 producer vintages with data-end 2020-12 → 2025-12 not yet held (about 0.3 MB each). Verify each zip's member timestamps against its folder date, and build the point-in-time FINU panel.
2. **Then one frozen historical evaluation** (if you authorize it):
   - **Specification:** Colak's, unchanged; 2022-01 → 2026-11.
   - **Comparison:** long-only low tercile against a same-universe control matched on volatility and momentum.
   - **Reporting:** arithmetic and geometric returns side by side; point-in-time and revised runs side by side; costs at 55/95 bp.
   - **Momentum control:** add a momentum-neutralized check, given §3.2.

## 6. Evidence (Mac: `cryptkeep_data_archive/afc005_20261212/`)
- **`raw/`:** folder listing HTML and parsed JSON; the two producer zips with download manifest and sha256.
- **`extracted/`:** both releases' xlsx files (financial: 00222e39… for 2022-12, 4fd80e73… for 2026-06).
- **`analysis/`:** `finu_vintage_compare.py`, `vintage_compare.json`, `eligible_counts_by_month.json`, `return_scale_descriptives.json`, `beta_characteristic_correlations.json`.
- **Candle archive:** `xs_momentum_20261012_candles_v1` (unchanged, verified).

**Sources:**
- [Producer uncertainty data page](https://sydneyludvigson.com/macro-and-financial-uncertainty-indexes)
- [ALFRED release dates](https://alfred.stlouisfed.org/release/downloaddates?rid=670)
- [FRED LMNUF1M](https://fred.stlouisfed.org/series/LMNUF1M)
- [Colak et al. manuscript](https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2025-Greece/papers/Financial_Uncertainty___Names1.pdf)
