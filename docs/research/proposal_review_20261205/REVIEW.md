# Independent review of the 20-proposal research package (P01-P20)

- Date: 2026-12-05 (UTC). Author: the former research AI. Requested by the owner ("Proceed with the authorized work").
- Authorization used: assessment only. This file and one work-log entry are the only repository changes. No experiment,
  no market-data analysis, no download, no paid data, no dependency, no implementation change, no commit.
- Labels: SHOWN (inspected directly), CLAIMED (reported by a source or agent, not established here), INFERRED (reasoned
  from related evidence), UNVERIFIED (not enough evidence).
- Paths whose folder names contain an AI product or model name are written as `<...>` with a description, per the
  project naming rule. The owner decision on redacting such paths is still open.

## 0. What was actually done

- Read the whole package (sections 1-14, all 20 proposals).
- External sources opened and checked (results in section 2): P01 arXiv 2606.00060 (abstract via RePEc), P04 JEDC 2024
  (abstract), P08 Sakkas and Urquhart (abstract), P09 MDPI JRFM 19/599 (full text), P10 Financial Management 2025
  (abstract and summary), P12 Financial Innovation 2025 (full text), P20 arXiv 2611.01951 (full text).
  Not reachable or not found: P03 Yadav, P06 order-flow paper, P11 funding-volatility paper, P15 maza replication,
  P17 Springer paper. Not opened: P05, P13, P14, P18 and P19 references.
- Repository evidence inspected (SHOWN): `docs/research/research_scout/SEEN.csv` (334 lines) and scout reports;
  `docs/PROJECT_STATE.md` (U-05, U-12, U-20, U-21, O-98); results and READMEs of E6 `xs_momentum_20261012`, E7
  `crash_brake_20261013`, E8 `composite_v1_20261013`, E9 `candidate_band_20261013`, E10 `multisymbol_trend_20261015`,
  `eur_residual_rank_screen_20261204/result_verified.json`, `basket_regime_btc_eth_20261204`,
  `donchian_btc_eth_20261204`, `failure_diagnosis_20261030`, `exit_parity_audit_20261031`,
  `exit_variants_spec_20261114/RESULTS.md`, the VOLFC-1 result (`docs/research/<VOLFC-1 folder, 2026-10-18; name
  contains a model name>/RESULT.md`), `ctrend_oos_20261022/PREREGISTRATION_DRAFT.md`, `lowvol_1_eur_20261205/`,
  `unlock_data_feasibility_20261020.md`, `recovered_evidence_20261205/eur_screens/`.
- Data inventories inspected (metadata and record format only; no returns or statistics computed):
  - `cryptkeep_data_archive/xs_momentum_20261012_candles_v1/` (INVENTORY.csv, PROVENANCE.md, one record of one file).
  - `docs/research/raw_archives_20261009/cmc_weekly_and_trending.tar.xz` (file list, one record of one snapshot).
  - `research/crash_brake_20261013/binance_funding_raw.jsonl` (line count and date span).

## 1. Consolidated table

| ID | Verification status | Existing CryptKeep evidence | Material difference | Economic potential | Research cost | Disposition | Next justified action |
|---|---|---|---|---|---|---|---|
| P01 | Abstract SHOWN; table figures CLAIMED | E9 band (Sharpe up, FAIL on turnover rule); hourly families +0.35-0.45%/trade before fees, negative net | Forecast-size threshold vs fixed band; no CryptKeep signal outputs an expected return | High if it transfers (touches every strategy) | Low to moderate | PARTIALLY TESTED; PROMISING | Pre-register a holdout test on data E9 did not see |
| P02 | Scout record only (CLAIMED) | LOWVOL-1 protocol and code ready; not run | None; it is LOWVOL-1 | Moderate (risk side more likely than return) | Minimal | READY FOR OWNER REVIEW | Owner approval to run once the tie correction is reviewed |
| P03 | UNVERIFIED (paper unreachable) | No test; scout found no Amihud work in repo | Unexplored factor; data exists offline | High claimed spread; long-only after Coinbase costs unknown | Low | UNEXPLORED; PROMISING | Pre-register a cross-sectional screen on the 492-product archive |
| P04 | Abstract SHOWN (JEDC 2024) | EUR 14-day catch-up screen (INCOMPLETE, 9 events); lead-lag deferred in coverage audit | Peer-lag prediction differs from residual and raw momentum | Low to moderate at daily horizon | Low | PARTIALLY TESTED | Declare one daily peer-lag test inside the P03 study |
| P05 | UNVERIFIED | E6 used a liquid universe; no interaction test | Interaction vs selection | Unknown; high multiple-testing risk | Low | PARTIALLY TESTED | Declare at most two interactions inside the P03 study |
| P06 | UNVERIFIED | E1 (4 products, 1 hour a day); FC-01 stopped | Signed multi-fiat flow | Low at reported 77% daily turnover | Unknown | DATA-LIMITED; ECONOMICALLY UNJUSTIFIED at reported turnover | Desk check of free signed-trade sources only |
| P07 | Package notebooks CLAIMED | EUR residual screen DO_NOT_ADVANCE (SHOWN) | Long-short only, not available to the account | Low for long-only spot | Done | ALREADY TESTED | None |
| P08 | Abstract SHOWN | U-05 never started; O-98 | Holder data | Low (adjusted p 0.053, CLAIMED) | Moderate to high | DATA-LIMITED | None until free dated holder data is found |
| P09 | SHOWN (full text) | Scouted 2026-10-24, untested | Capital protection by forecasting delisting or collapse | Moderate to high for a multi-coin book | Low to moderate | UNEXPLORED; PROMISING | Pre-register a delisting-forecast study on the archive |
| P10 | SHOWN (abstract and summary) | Not tested | Volume as disagreement, not confirmation | Low to moderate; transfer doubtful where perps exist | Low (proxy); moderate (faithful) | UNEXPLORED; DATA-LIMITED for the margin condition | Declare one abnormal-volume test inside the P03 study |
| P11 | UNVERIFIED | E7 FAIL (brake); VOLFC-1 FAIL (trailing vol hard to beat); funding data on file | Funding as volatility input, not brake | Low (better vol forecasts mostly cut turnover) | Low | PARTIALLY TESTED | Combine with P12 in one forecast-accuracy design |
| P12 | SHOWN (full text) | VOLFC-1 own-asset only | Cross-asset vol input | Low to moderate | Low | PARTIALLY TESTED; PROMISING (as risk tool) | Same combined design as P11 |
| P13 | UNVERIFIED | E11 / U-21 held since 2026-10-28; parameters never set | None beyond E11 | Moderate, but depends on P01 | Moderate | DUPLICATE (E11); blocked on owner | Owner sets E11 parameters or retires U-21 |
| P14 | UNVERIFIED | E1 installed and collecting; validation 6-8 Dec | Secondary markout analyses | Moderate for execution cost | Low after E1 | PARTIALLY TESTED (E1 running) | None until E1's primary result |
| P15 | UNVERIFIED | UNLOCK-1 feasibility only; calendar data paid | Dilution vs unlock event | Moderate for dilution part | Low (dilution); high (unlocks) | DATA-LIMITED (unlocks); PROMISING (dilution) | Include a dilution variable in the P03 study |
| P16 | No source | Operational safety exists; no statistical decay monitor | Statistical decay detection | Low now (nothing is live) | Low to moderate | PROMISING, premature | Reopen at paper or live promotion |
| P17 | UNVERIFIED | Failure diagnosis (corrected), exit parity, exit variants | Magnitude-weighted evaluation | Indirect | Low | ALREADY IMPLEMENTED (mostly) | Add adverse-move and magnitude fields to future trade records |
| P18 | UNVERIFIED | E8, E10, Donchian, basket regime, breadth, VOLTGT-1 | Little; 28-day TSMOM is E10's rule | Low | Done | ALREADY TESTED / DUPLICATE | Run the frozen 12-coin test (owner approval) |
| P19 | UNVERIFIED | Look-ahead tests, trial ledgers, hashes exist | Evidence location and integrity, not tooling | Indirect but real | Low | PARTIALLY IMPLEMENTED | Owner decision on evidence relocation (already open) |
| P20 | SHOWN (full text) | CTREND-OOS draft r2, not frozen | Draft already guards several defects | Low for CTREND itself | Low | READY FOR OWNER REVIEW | Owner: shelve CTREND-OOS; reuse its data layer |

## 2. Proposal-by-proposal assessment

Each block answers the package's 15 questions in order, using these short keys: Source (Q1-2), Mechanism (Q3-4),
Distinct and status (Q5-6), Components (Q7), Contrary (Q8), Transfer (Q9), Missing (Q10), Simpler (Q11),
Enough to decide (Q12), Next step (Q13), Cost (Q14), Significance (Q15).

### P01 Cost-aware signal conversion

- Source: SHOWN at abstract level: hourly BTC-USDT, 10 bp costs, a cost-aware filter turns the long-only model
  positive; bootstrap tests do not confirm dominance over buy-and-hold. The table figures (-64%, 10,619 trades,
  99.92% drawdown) are CLAIMED; full tables were not reachable. Methodology not fully inspected.
- Mechanism: trade only when the forecast move exceeds a multiple of the cost of the position change; otherwise hold.
- Distinct and status: PARTIALLY TESTED. E9 (`candidate_band_20261013/README.md` lines 9-25) tested a fixed 0.10
  weight band on the BTC/ETH trend candidate. SHOWN: higher Sharpe and ending value in D and H at both fees (D Sharpe
  1.620 vs 1.564); FAIL only because turnover fell to 0.90x, not the registered 0.75x. The README records that
  criterion as a design error and says retesting the band on the same history would be post-hoc. Band 0.20
  (reported only): D Sharpe 1.69, H 0.905.
- Evidence the problem is real here: `exit_variants_spec_20261114/RESULTS.md` (OKX hourly, 5 coins, Jan-Sep 2026,
  $100 per entry). CLAIMED (self-checked record; I only redid the division): breakout 310 trades, +$139.08 before
  fees, -$171.61 net at 0.50% per side, so about +0.45% per trade before fees. EMA cross 129 trades, +$45.13 before
  fees, so about +0.35%. Round-trip cost is about 1.0% plus slippage. A cost filter would have to pick trades whose
  edge is about 2.5 times the average.
- Components: (a) a hold-unless-worth-it rule; (b) calibrating a score into an expected return. CryptKeep's signal
  functions return buy/sell/hold, not a size of expected move (INFERRED from the observer hook described in
  RESULTS.md), so (b) must be built before (a) can be tested on the hourly families.
- Contrary: costs in the paper (0.10%) are 5-9 times CryptKeep's taker costs; many model and threshold variants were
  tried (CLAIMED in package); no proven Sharpe gain over buy-and-hold.
- Transfer: weak for hourly signals (the gross edge is small relative to costs). Better for the weekly trend rule,
  where the band already helped.
- Missing: a calibrated expected-return estimate for any CryptKeep signal; any data E9 has not already seen.
- Simpler: the fixed band (E9) is the simpler baseline and must be the comparison arm.
- Enough to decide: no. Enough to justify a test design.
- Next step: pre-register a comparison of no band, fixed band and cost-scaled threshold on data E9 did not use: the
  12 mandate coins (archive, offline) and/or a forward period after 2026-10-11. To run only after the 12-coin test.
- Cost: low (simulator exists and reproduces the reviewed harness to 1e-6). Significance: high if it transfers,
  because it applies to every strategy and every allocator (P13).

### P02 Low-volatility asset selection

- Source: listed in SEEN.csv (2026-10-19, T04). Not re-opened. CLAIMED.
- Mechanism: rank by trailing volatility; hold the low-vol group.
- Distinct and status: identical to LOWVOL-1 (U-20). `lowvol_1_eur_20261205/` holds `DRAFT_PROTOCOL.md`, `lowvol.py`,
  `test_lowvol.py`. SHOWN: not run. The readiness review (work log 2026-12-05T13:17:53Z) found a FAIL with a bounded
  tie correction. The package says the "latest economic result remains unverified": there is no result.
- Components: the low-vol tilt can be separated as a risk screen rather than a return claim.
- Contrary: October scout counter-evidence (later-period premium insignificant); confounds with size, liquidity and
  survivorship (package list is fair).
- Transfer: 12 EUR pairs is a small cross-section; INFERRED low statistical power for a return claim, adequate for
  a descriptive risk comparison.
- Missing: the run. Simpler: no. Enough to decide: yes, to run it. Next step: owner approval to run after the tie
  correction is reviewed. Cost: minimal. Significance: moderate; more likely a risk-reduction result than a return one.

### P03 Liquidity instability

- Source: UNVERIFIED. The paper (Yadav 2026) was not reachable; formation windows and universe rules unknown. Package
  figures are CLAIMED from publisher excerpts and are long-short, gross.
- Mechanism: daily Amihud illiquidity |r| / dollar volume; instability = its standard deviation divided by its mean.
- Distinct and status: UNEXPLORED. SHOWN: no "Amihud", "illiquid" or "liquidity instability" entry in SEEN.csv; scout
  report `2026-10-29_1144Z_T05.md` line 27 found no Amihud work in `docs/research`; scout `2026-10-29_0343Z_T04.md`
  line 146 found no new academic liquidity test outside blocked journals.
- Data (new, SHOWN): the archive holds 492 Coinbase USD daily files, 2017 to 2026-10-11, record format [time, low,
  high, open, close, volume]. 403 online and 89 delisted at fetch. 308 online and 81 delisted products have at least
  365 days. Dollar volume = close x volume can be computed for all of them. The CMC weekly archive (414 snapshots,
  2018-11-04 to 2026-10-04; fields: id, symbol, slug, rank, price, 24h volume, market cap, change, date added, tags)
  gives point-in-time size and age. The CTREND-OOS draft (sections 2, 3, 5, 7) already defines a point-in-time
  universe (Coinbase product mapped to a CMC id in that week's top list), Sunday-close timing, Monday-open fills and
  Coinbase costs on this archive. That data layer can be reused.
- This resolves the outside reviewer's question about a 14-coin limit: no limit is needed. With 14 coins a quintile
  is about 3 coins, which is far too few for a sorted-portfolio test (INFERRED). With 50 or more coins over about 200
  weeks the test is reasonable (INFERRED).
- Components: (a) return factor; (b) exclusion screen for execution risk; (c) sizing input. Each is a separate
  hypothesis.
- Contrary: wash volume on unregulated venues corrupts volume measures (scout T05 line 79, CLAIMED); Amihud levels
  track order-book liquidity poorly (scout T05 line 77, CLAIMED). Coinbase is a regulated venue, so its own volume is
  less exposed (INFERRED). The high-instability leg is likely small, illiquid coins, whose real spreads exceed the
  0.10-0.25% slippage CryptKeep models (INFERRED). E1 measures spreads only for BTC and ETH.
- Transfer: unknown for long-only after costs. A 2.77% weekly gross top-group return (CLAIMED) leaves room for
  costs only if turnover is modest.
- Missing: the paper's windows; spread estimates for small coins; the v0 downloader's possible silent gaps (15
  products have internal gaps, PROVENANCE.md).
- Simpler: plain average illiquidity or volume rank (E6 used a liquidity universe). The test must show instability
  adds information beyond those, plus volatility, size and momentum, as the package says.
- Enough to decide: no. Next step: pre-register one cross-sectional screen on the archive with the controls above
  and a delisting valuation rule, declared variants only, offline. Owner approval needed to write it, and again to
  run it. Cost: low. Significance: high if it survives, because it widens the coin universe the mandate needs.

### P04 Cross-asset return predictability

- Source: SHOWN at abstract level (Guo, Sang, Tu, Wang, JEDC 2024): minute-frequency, LASSO, long-short. The 2026
  spillover paper, connectivity and seesaw papers were not opened.
- Mechanism: lagged peer returns predict a coin beyond its own lags.
- Distinct and status: PARTIALLY TESTED. The EUR 14-day catch-up screen (recovered and reproduced byte for byte,
  `recovered_evidence_20261205/eur_screens/catchup_20261203/`) is INCOMPLETE with 9 events. The coverage audit lists
  lead-lag as "Deferred" (`<research document, 2026-10-20>/research_document_rev129.md` line 52).
- Contrary: `cedarquant/cross-asset-signal-lab` (package section 5) and the scout's lead-lag notes: statistical
  lead-lag often fails after costs. Stale and asynchronous prices create false lead-lag.
- Transfer: the published effect is at minute frequency. At daily frequency with a common UTC close, INFERRED weak.
  Hourly data exist only for 5 coins (OKX, Jan-Sep 2026), too short.
- Simpler: market-return lag (one peer) before any LASSO. Next step: one declared daily peer-lag regression inside the
  P03 study. Cost: low. Significance: low to moderate.

### P05 Conditional liquidity, volatility and momentum interactions

- Source: UNVERIFIED (not opened). Mechanism: the same signal behaves differently by liquidity or volatility group.
- Status: PARTIALLY TESTED; E6 selected liquid coins but never tested an interaction (SHOWN, E6 README).
- Contrary: subgroup search is the classic multiple-testing trap; SEEN lists "Predictability on the Move" (Wang and
  Pang, SSRN 7556359): a StepM test finds no cross-sectional predictor that survives the full sample (CLAIMED).
- Next step: declare at most two interactions (momentum x liquidity, reversal x volatility) inside the P03 study, all
  variants counted in the trial ledger. Cost: low. Significance: unknown.

### P06 International signed order flow

- Source: UNVERIFIED (not reached). Table figures CLAIMED.
- Status: DATA-LIMITED. Candles cannot sign trades. E1 records Coinbase trades for 4 products in a one-hour daily
  window only (SHOWN). FC-01 is stopped.
- Transfer: the package's own arithmetic (77% daily turnover x 0.50% per side) leaves about 0.02 points a day before
  spread (CLAIMED, illustrative). INFERRED: ECONOMICALLY UNJUSTIFIED at that turnover for this account. A slower
  variant would be a different, unproposed hypothesis.
- Missing: free historical signed trades. INFERRED (not checked): some exchanges publish free trade dumps with an
  aggressor flag; SEEN lists a Bybit spot dump with no licence or checksums (2026-10-24, T08).
- Next step: a desk check of free signed-trade sources and their licences; no download. Cost: unknown.
  Significance: low at the reported turnover.

### P07 Residual momentum

- Source: package says it inspected the notebooks (0.07% costs, dollar-neutral); not re-opened (CLAIMED).
- Status: ALREADY TESTED. SHOWN (`eur_residual_rank_screen_20261204/result_verified.json`, disposition
  DO_NOT_ADVANCE): mean outcome per trade, EUR, residual vs raw: 2022-23 at 0.50%: -11.99 vs -10.77; at 0.90%:
  -19.87 vs -18.65; 2024-26 at 0.50%: -21.86 vs -21.55; at 0.90%: -29.65 vs -29.35. Both negative, residual never
  better. The package's description matches.
- Transfer: the published form needs shorting; the account is long-only spot.
- Next step: none. Repeating residual ranking on the USD archive would be a neighbouring variant of E6, which failed.
  Significance: low.

### P08 Holder concentration

- Source: SHOWN at abstract level (Sakkas and Urquhart 2024). Package figures CLAIMED; the reported adjusted p-value
  of 0.053 is not significant at 5%.
- Status: U-05 never started (SHOWN, PROJECT_STATE line 2174); O-98 records an earlier over-generalisation.
- Missing: dated holder balances and wallet labels; likely paid. Contrary: the MDPI SOL exchange-flow paper (package
  section 5) found no consistent value (CLAIMED).
- Disposition: DATA-LIMITED. Next step: none until a free dated source is found. Cost: moderate to high.
  Significance: low on current evidence.

### P09 Asset distress prediction

- Source: SHOWN (MDPI JRFM 19/599, Kraken, 609 coins including delisted). Cross-validated AUC 0.68; rolling
  year-by-year average 0.605, with 0.45 in 2021 and 0.43 in 2024. No economic test in the paper. The package's
  "strongest annual AUC 0.79" was not confirmed here.
- Mechanism: falling liquidity, rising volatility, age and price path forecast sustained collapse or delisting.
- Distinct and status: UNEXPLORED as a test. SHOWN: SEEN.csv 2026-10-24 (T08) lists this paper as UNTESTED.
- Data (new, SHOWN): the archive has 89 Coinbase USD products delisted by 2026-10-12, with last trading days in 2022
  (6), 2023 (25), 2024 (16), 2025 (26) and 2026 (16). 81 of them have a year or more of history. CMC snapshots give
  size and date added (age).
- Simpler (Q11): SEEN 2026-10-23 (T05) records that Coinbase moves assets to limit-only about a month before
  suspension. That public status flag may give most of the protection with no model (CLAIMED; history of the flag
  not checked).
- Contrary: weak years exactly when protection matters; delisting is not the same as collapse; products delisted
  before about 2022 are not in the Coinbase product list, so survivorship remains (INFERRED).
- Next step: pre-register an offline study on the archive: predictors known at each week, outcome = delisting within
  a fixed window, report avoided losses and forgone gains against the limit-only flag and a simple age/size screen.
  Cost: low to moderate. Significance: moderate to high, because the multi-symbol mandate adds exactly the small coins
  that get delisted.

### P10 Abnormal trading activity

- Source: SHOWN (Garfinkel, Hsiao, Hu, Financial Management 2025): -0.498 points a day (t = -7.20), Binance
  2018-2021, 356 assets; the effect disappears once margin trading is available.
- Status: UNEXPLORED (no SEEN entry; one scout mention in an unrelated event study).
- Transfer: INFERRED weak for coins with perpetual futures or margin (all mandate majors). It may apply to newly
  listed small coins. The archive gives abnormal volume; dated margin availability is missing (DATA-LIMITED for a
  faithful test). Funding history on file covers only BTC and ETH.
- Use beyond profit: it is a direct check on any rule that treats a volume spike as buy confirmation.
- Next step: declare one abnormal-volume variable, split by "has a derivative listing at date" where knowable, inside
  the P03 study. Cost: low. Significance: low to moderate.

### P11 Funding-based volatility forecasting

- Source: UNVERIFIED (JEF 2026 not reached).
- Status: PARTIALLY TESTED. E7 used funding as a crash brake: FAIL (SHOWN, `crash_brake_20261013/README.md`). VOLFC-1:
  FAIL, trailing volatility not beaten (SHOWN). Funding file: 15,309 lines, BTC from 2019-09-10, ETH from 2019-11-27
  (SHOWN).
- Contrary: SEEN 2026-10-22 (T03): better volatility forecasts tend to cut turnover rather than raise Sharpe (CLAIMED);
  funding prints are often clamped at the neutral 0.01% (SEEN 2026-10-26, CLAIMED).
- Next step: one forecast-accuracy design with P12 (EWMA baseline; add funding; add BTC volatility), accuracy judged
  first, economics only if accuracy improves. Cost: low. Significance: low.

### P12 Cross-asset volatility transmission

- Source: SHOWN (Korkusuz and Sahiner 2025): 4 coins, 5-minute realised volatility, HAR beats ML, BTC/ETH volatility
  improves XRP forecasts by about 12%. No economic test.
- Status: PARTIALLY TESTED (VOLFC-1 own-asset only). Relevance: the frozen E10 rule and the 12-coin test size each coin
  by 0.50 / its own 30-day volatility; altcoin volatility forecasts are where a BTC input could matter.
- Transfer: daily OHLC only; range-based estimators are possible (INFERRED). Next step: the combined design under P11.
  Cost: low. Significance: low to moderate, as a risk tool.

### P13 Cost-aware portfolio allocation

- Source: UNVERIFIED (MDPI Risks 14/11/256 not opened).
- Status: DUPLICATE of E11 / U-21: held since 2026-10-28, parameters never set (SHOWN, PROJECT_STATE line 2190).
- Dependency: an allocator that weighs expected net benefit needs P01's expected-return calibration first (INFERRED).
- Next step: owner decision on U-21 (set parameters or retire). Cost: moderate. Significance: moderate, gated by P01.

### P14 Microstructure and adverse selection

- Source: references UNVERIFIED (not opened).
- Status: E1 (maker/taker study) installed 2026-12-05, first validation days 6-8 December (SHOWN, server check
  13:02Z). Its protocol is frozen.
- Next step: none until E1's primary result. Secondary markout work on E1 data needs separate approval and must not
  touch the primary analysis. Cost: low after E1. Significance: moderate for execution cost.

### P15 Token dilution versus scheduled unlocks

- Source: UNVERIFIED (maza replication not reached). SEEN lists the Guo token-dilution paper (2026-10-27, T01).
- Status: UNLOCK-1 feasibility only (`unlock_data_feasibility_20261020.md`); historical calendars are paid (SHOWN in
  U-12 notes).
- New (INFERRED, not computed): the CMC weekly snapshots carry price and market cap, so circulating supply can be
  approximated as cap / price each week, point in time, at no cost, plus date added for token age. That separates the
  dilution part from the unlock-event part.
- Contrary: cap / price inherits CMC's supply revisions; snapshot tags may reflect fetch time (UNVERIFIED).
- Next step: include a dilution variable (with age control) in the P03 study. Unlock events: DATA-LIMITED, no paid
  purchase recommended. Cost: low for dilution. Significance: moderate.

### P16 Strategy-decay detection

- Status: no statistical decay monitor exists; operational safety (circuit breakers, kill switches) is a different
  thing (CLAIMED from earlier review; not re-inspected). Nothing is live, so there is nothing to monitor yet.
- Contrary: SEEN 2026-10-25 lists a study of backtest-to-live decay across 1,726 strategies (UNTESTED, CLAIMED).
- Next step: reopen when a strategy is promoted to paper or live; design the monitor then, with false-alarm control.
  Cost: low to moderate. Significance: low now.

### P17 Economic evaluation of predictions

- Source: UNVERIFIED. Status: mostly ALREADY IMPLEMENTED: failure diagnosis (with a 2026-11-03 correction; its
  original text, including "a few signals make a small profit before costs", is retained but NOT reaffirmed, README
  lines 6-10 and 55), exit parity, exit variants (before-fee and net per trade).
- Gap (SHOWN): `failure_diagnosis_20261030/breakout_trades.csv` records best gain during the trade but no worst
  adverse move; `exit_variants_trades.csv` records neither.
- Next step: add adverse-move and favourable-move fields to future trade records. Cost: low. Significance: indirect.

### P18 Alternative trend and exposure architectures

- Source: UNVERIFIED (trade-lab not opened).
- Status: ALREADY TESTED for most listed mechanisms: E8 ensemble FAIL, E10 FAIL, Donchian FAIL, basket regime FAIL,
  EUR breadth DO_NOT_ADVANCE (all SHOWN). The "28-day TSMOM" finding uses the same 28-day lookback as the frozen E10
  rule (INFERRED duplicate).
- Remaining: the per-coin rule on 12 untested mandate coins, already frozen
  (`mandate12_trend_usd_20261205/`, amendment 1: archive data, no download).
- Next step: owner approval to run that test. Cost: low. Significance: low to moderate.

### P19 Research infrastructure

- Source: UNVERIFIED (repos not opened).
- Status: PARTIALLY IMPLEMENTED: look-ahead tests at 160 decision points, simulator reproduction to 1e-6, hash-pinned
  runs and trial ledgers (SHOWN in E-series READMEs).
- Real deficiency (SHOWN earlier today): 58 evidence links point outside the repo, and one evidence copy was altered
  by one byte without a log entry. External tools do not fix that.
- Next step: the open owner decision on relocating evidence and an off-laptop copy. No dependency. Significance:
  indirect but real (research integrity).

### P20 CTREND reassessment

- Source: SHOWN (arXiv 2611.01951, Pang and Wang, dated 2026-10-30): original, intermediate and comprehensive figures
  match the package; the intermediate correction already cut Sharpe from 2.08 to 1.48.
- Comparison with the local draft (SHOWN, `ctrend_oos_20261022/PREREGISTRATION_DRAFT.md`): signal at the Sunday close
  with Monday-open fills (section 3, timing); standard indicator definitions instead of the printed helpers (D9);
  missing-indicator exclusion (D8); delisted products included, three delisting valuations (sections 2, 6); Coinbase
  costs 0.50% + 0.25% per side (section 5). The draft already guards timing, indicator construction, eligibility and
  delisting. Forecast-availability and return-accounting details were not compared line by line.
- Economics: the comprehensive correction leaves about -0.87% a week net even at the paper's lowest costs (CLAIMED).
  At CryptKeep costs, INFERRED below that. The draft's own FAIL rule (mean weekly net excess at or below 0) would very
  likely be met.
- Next step: owner decision to shelve CTREND-OOS. Its data layer (universe, timing, costs, phase-0 data gate) should be
  reused for P03, P09 and P15. Cost: none. Significance: saves a run; no return expected.

## A. Material new findings

1. SHOWN: offline data already cover the cross-sectional proposals. The 492-product Coinbase USD archive (89
   delisted, 2017-2026) and 414 CMC weekly snapshots (2018-2026, with cap, volume and date added) make P03, P04, P05,
   P09, P10 and the dilution part of P15 testable with no download or purchase.
2. SHOWN: the frozen-design data layer exists. The CTREND-OOS draft already defines a point-in-time universe, timing,
   costs and a data gate on that archive.
3. SHOWN / CLAIMED: the hourly strategy families have a positive average edge before fees (+0.35 to +0.45% per trade)
   that costs remove. This is the exact case P01 targets, but no current signal produces an expected-return size.
4. CLAIMED: Coinbase's limit-only phase before delisting is a public early-warning flag (P09's simpler alternative).
5. INFERRED: free point-in-time token supply can be approximated from CMC cap / price (P15).

## B. Material contradictions

1. P02: the package expects a LOWVOL-1 result. None exists; the run was never approved.
2. P09: the package's "strongest annual AUC 0.79" was not confirmed; the paper's rolling-year average is 0.605.
3. P01 framing relies on diagnostics whose original text the repo marks NOT reaffirmed. The exit-variants trade
   records are the safer evidence.
4. P18: the external "28-day TSMOM" is E10's own lookback, so it is not new evidence for CryptKeep.
5. P08: the package presents the factor as supported, but its own adjusted p-value (0.053) is not significant.
6. My earlier advice (14:23:33Z) limited deep work to three items and suggested a 14-coin P03 universe. Both were
   wrong and are withdrawn (work log 14:34:24Z and the owner's message).

## C. Reusable mechanisms

1. Cost-aware hold rule (P01): applies to every strategy and to any allocator.
2. Point-in-time cross-sectional data layer (from the CTREND-OOS draft): reusable for every factor screen.
3. Delisting and distress screen (P09): a universe filter for any multi-coin strategy.
4. Free supply and age variables from CMC (P15): controls for any factor study.
5. One forecast-accuracy design for volatility inputs (P11 and P12): feeds every volatility-scaled rule.

## D. Research gaps

- Never tested and now feasible: liquidity instability and level (P03), delisting forecasting (P09), abnormal volume
  (P10), token dilution (P15 part), interaction effects (P05).
- Never tested and data-limited: signed order flow (P06), holder concentration (P08), unlock events (P15 part).
- Untested by design until something goes live: decay monitoring (P16).

## E. Priority ranking (all 20, after review)

1. P03: unexplored, feasible offline, large claimed spread, widens the universe. Risk: small-coin costs.
2. P09: unexplored, 89 real events on file, protects capital in exactly the coins the mandate adds; cheap baseline
   (limit-only flag).
3. P01: applies to everything and has a known failure pattern to target; needs held-out data, so it ranks after two
   cleaner offline studies.
4. P02: ready and nearly free; most likely a risk result.
5. P15 (dilution part): free new variable; best run inside P03.
6. P10: cheap inside P03; transfer doubtful for majors.
7. P05: only as two declared interactions inside P03.
8. P04: low prior at daily frequency; one declared test inside P03.
9. P12: useful as a risk input; turnover rather than return expected.
10. P11: same design as P12; source unverified; funding history only for BTC and ETH.
11. P13: worthwhile but blocked on owner parameters and on P01.
12. P14: E1 is running; nothing to do yet.
13. P20: high value per effort (a decision that saves a run), no return upside.
14. P19: fixes integrity (evidence location), not discovery.
15. P17: mostly in place; add two trade fields.
16. P18: covered; the 12-coin test is the live extension.
17. P16: premature.
18. P06: data-limited and uneconomic at reported turnover.
19. P08: data-limited, weak statistics.
20. P07: already tested negative for this account.

Items 1, 5, 6, 7 and 8 can be one pre-registered study (one universe, one data pass, every variant counted). That is
cheaper than five studies and keeps the multiple-testing count visible.

## F. Owner decisions

1. Run the frozen 12-coin trend test from archived data (no download). Yes or no.
2. Run LOWVOL-1 after its tie correction is reviewed. Yes or no.
3. Authorize writing (not running) pre-registrations for: (a) one cross-sectional study covering P03 with P05, P04,
   P10 and P15-dilution declared inside it; (b) the P09 delisting study; (c) a P01 holdout test. Each run would need
   its own approval.
4. Shelve CTREND-OOS (P20) and reuse its data layer. Yes or no.
5. E11 / U-21 (P13): set the parameters or retire it.
6. Section 13: please supply the text so it can be added to AGENTS.md; it is not in the repo.
7. No paid data is recommended now (P06, P08, P15 unlocks).

## G. Remaining uncertainties

- P03 paper not read: formation windows and universe unknown, so a CryptKeep test cannot claim to replicate it.
- P06, P11, P15, P17 sources unverified; P05, P13, P14, P18, P19 references not opened. Their package figures stay
  CLAIMED.
- Archive quality: the v0 downloader could save silent gaps; 15 products have internal gaps (PROVENANCE.md).
  Products delisted before about 2022 are absent, so survivorship bias is reduced, not removed.
- CMC snapshot depth (how many coins per week) not counted here; the CTREND draft assumes a top-1000 list
  (UNVERIFIED).
- Small-coin trading costs on Coinbase are not measured anywhere in the repo; E1 covers BTC and ETH only. This limits
  every conclusion about small-coin factors.
- Coinbase limit-only status history is not on file; whether it can be reconstructed is UNVERIFIED.

## Corrections and additions (2026-12-05, after the outside reviewer's response)

The sections above are kept as first written. These entries correct or add to them; where they conflict, these govern.

1. **P09 AUC (corrects section 2 P09 and contradiction B2).** The outside reviewer reports Table 6 of the paper:
   2021 0.451, 2022 0.791, 2023 0.713, 2024 0.433, 2025 0.635, average 0.605 (CLAIMED by the reviewer; the page was
   not reachable from here today, but 0.451, 0.433 and 0.605 match what I recorded earlier). The "0.79" is the 2022
   value. B2 was wrong: I listed a contradiction where I only lacked the figure. Withdrawn.
2. **P09 events (corrects section 2 P09, A1 and E rank 2).** "89 real events" overstated it. The archive holds 89
   Coinbase delistings. Delisting, price collapse, sustained distress and trading restrictions (limit-only) are
   different outcomes and need separate definitions in any design.
3. **P20 (corrects section 2 P20, E rank 13 and F4; the shelve recommendation is withdrawn).** SHOWN from arXiv
   2611.01951 today: the headline collapse (4.07% to 0.05% weekly gross, Sharpe 2.08 to 0.01; net -0.87% at 30/40 bp)
   is the long-short high-minus-low portfolio on the full universe "D0". Excluding one asset with cross-source price
   discrepancies (INNBCL, "D1"), the comprehensive mean is 2.66% weekly gross; excluding 27 further event assets
   ("D2"), 2.51%. The largest-100 portfolio goes 2.93% to 3.99% to 1.00% weekly gross (abstract). The authors call D1
   and D2 retrospective sensitivities. No net or long-only figure exists for D1, D2 or the largest-100 set. INNBCL is
   not in the Coinbase archive (SHOWN, INVENTORY.csv). My earlier statement that the draft's FAIL rule "would very
   likely be met" compared a long-short full-universe figure with a long-only Coinbase design. It had no basis.
   Defect-by-defect comparison with `ctrend_oos_20261022/PREREGISTRATION_DRAFT.md` (design text only; no code exists):
   - Future data via weekly resampling fallback: covered (daily candles; a candle on the signal Sunday is required, D1
     lines 99-102; no price filling, section 5).
   - Target-conditioned ranking, payoff timing in turnover: covered in design (signal-Sunday data only; costs on target
     vs drifted weights at the Monday open, section 5).
   - Indicator histories (a 200-day average that ignored missing observations): partly covered (no internal gap inside
     the 210-day lookback; D9 standard definitions). How the average counts days is not stated. Open point.
   - Forecast coverage shifting which coins get forecasts and the quintile cut: partly covered (D8 eligibility;
     floor(N/5) on the eligible set). The design does not report how coverage changes the cut. Open point.
   - Concentrated shorts: not applicable (long-only).
   - Uncapped cap weights: present by design (section 4 item 6); concentration risk on the long side is not reported.
   - Quotation-unit changes (redenomination): not covered. The identity map handles ticker migrations, not unit changes
     inside one product. Open point (a Phase 0 price-jump screen would cover it).
   - Terminal settlement: covered (exit rule plus three valuations, section 5).
   Revised P20 disposition: PARTIALLY TESTED; PROMISING. The reassessment does not establish that the CryptKeep
   design fails. Three open design points must be settled before freezing. Revised rank: 6 (after P02, before P15).
4. **P05 source (now SHOWN at abstract level).** Mercik, Bedowska-Sojka, Karim, Zaremba, IRFA 97 (2025): 40
   characteristics, double sorts, 500+ coins, 2017-2023; liquidity, risk and past-return interactions strongest;
   long-short out-of-sample Sharpe above 1. The authors attribute persistence to low liquidity raising trading costs
   (CLAIMED). That is direct counter-evidence for capturing these effects long-only at taker costs, and 40
   characteristics imply hundreds of pairs (multiple testing). Disposition unchanged; the P03 study must model
   small-coin costs before any economic claim.
5. **Sources searched today and still not found:** P13 (MDPI Risks 14/11/256), P14 (Frontiers 10.3389/fbloc.2026.1811716),
   P18 (trade-lab repository), P19 (Lacuna repository). Status: not reachable from here, now distinct from "not
   opened". P14's search returned a related 2026 microstructure preprint (arXiv 2602.00776), not the cited article.
6. **E11 (corrects F5: "retire" withdrawn as an option without evidence).** Open parameters, per the coverage audit
   (`<research document, 2026-10-20>/research_document_rev129.md` line 53): 30% cap per asset, top 10 assets, 60-day
   volatility lookback, +3% a year minimum effect. They set concentration, universe breadth, sizing input and the
   pass bar. VOLFC-1 kept the 60-day trailing volatility (FAIL of the alternative). The draft pre-registration is
   outside the repo (a shared document), the same evidence-location gap as P19. Cheapest unblocking default: approve the
   four drafted values as they stand; the design then comes into the repo for review.
7. **12-coin test (answers "materially distinct"; SHOWN from INVENTORY.csv and the frozen PREREGISTRATION.md).** Same
   frozen per-coin trend rule as E10; distinct coins, never tested individually. Only 4 of 12 have 365 days in period
   D and can reach CANDIDATE or REJECTED: MATIC 1,026 days, OP 579, INJ 468, APT 439. ARB 284, SUI 228, JTO 25,
   BONK 18; BNB, PEPE, PYTH and WIF none. These 8 are INCONCLUSIVE by the frozen rule (disclosed in the design, line
   39). MATIC-USD ends 2025-10-14. Currency: none of the 12 has a Coinbase EUR market (line 14); the test is in USD;
   EUR-USD conversion costs for a EUR account are not modelled (line 56). Value: 4 verdicts plus period-H
   descriptive results for 8 coins.
8. **P20 open points, corrected (2026-12-05, later).** On re-reading the draft, the first open point in item 3 (day
   counting in averages) is already covered: SMAs average the last L values (line 76) and D1 forbids any internal gap
   in the 210-day lookback (lines 101-102), so averages always span L calendar days. Two open points remain
   (coverage reporting, redenomination screen). See `../ctrend_oos_20261022/DRAFT_r3_CHANGES.md`.
9. **Data inventory was incomplete (O-236).** `docs/research/raw_archives_20261009/README.md` also lists Binance daily
   candles for all 677 USDT pairs ever listed, including delisted, since 2017-08-01 (quote volume included), and
   Coinbase hourly candles for 395 USD products over about 12 months to 2026-10-08 (current-listed at fetch, INFERRED
   from the leader studies). Consequences: P09 can draw delisting events from a second venue and earlier years; P10
   can be tested on the same venue as its source paper, after the paper's 2018-2021 sample; P04 has an hourly form
   (the hourly archive has already been used by the 2026-10-09 strategy search, short-hold and leader studies, so
   those trials count); cross-venue listing and liquidity timing becomes testable offline.
10. **P02 status (2026-12-05, 11:10 AM New York [16:10Z]).** Supersedes the earlier
    "not run" status and the proposed decision to authorize that first run. The one
    approved 12-pair historical EUR screen is closed: 56/56 complete monthly pairs and
    `FRESH_VALIDATION_CANDIDATE` under the frozen criteria. See
    [`result.json`](../lowvol_1_eur_20261205/result.json), its trial-ledger row and the
    16:10:04Z work-log entry. This is not fresh validation, a tested top-100 result,
    or authorization to run a follow-up. The original review is preserved above.
