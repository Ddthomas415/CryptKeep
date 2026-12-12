# NEAR-1: proximity to the 52-week high as a long-only selection signal — economic assessment and evaluation proposal (2026-12-11)

Prepared by the Lead AI (research) for the owner's independent economic assessment. Read-only: no experiment, data computation on returns, download, spend or repository change. Labels: SHOWN (checked against a source now), CLAIMED (a source says so, not verified), INFERRED (my reasoning), UNVERIFIED.

## 1. What the original research shows, and what could not be read

**Access.**
- **Published version, JBF vol. 182, 2026** (DOI 10.1016/j.jbankfin.2025.107592): the ScienceDirect page is closed to automated reading (robots refusal).
- **SSRN 5386180** (posted 2025-08-11, 56 pages): the PDF request failed (client error). On Dec 6 the built-in browser reached a Cloudflare human check, which I may not complete. The built-in browser isn't available in this session.
- **Earlier working paper SSRN 4170936** (posted 2022-07-23, revised 2025-08-07): abstract page only.
- **Searched with no legitimate full-text copy found:** RePEc, the authors' SSRN page, Oklahoma State's experts page (robots refusal) and the repository and preprint results returned by two web searches.
- **Result:** everything below about the paper is abstract-level. **The paper's tables were not read.**

**Abstract-level claims (CLAIMED):**
- "Nearness52" (price ÷ 52-week high) positively predicts the cross-section of next-week coin returns, after standard controls and alternative specifications.
- A value-weighted long-short spread, "cANCHOR", earns about 130 bp per week (RePEc, SSRN 5386180). QuantSeeker's recap says 1.4% per week and "profitable after costs", without details.
- The authors say risk exposure and market frictions do not explain it. Adding cANCHOR to the Liu–Tsyvinski–Wu three-factor model improves pricing.
- JEL G12/G11/G41. Keywords include "Nearness to N-week high".

**Not visible, so UNKNOWN:**
- sample period, data vendor and universe filters;
- whether delisted coins are included;
- the exact nearness definition (close or intraday high);
- the number of portfolios;
- **the long-leg and short-leg returns separately;**
- results by size or liquidity group;
- turnover and the cost assumptions behind "profitable after costs";
- the regression coefficients against momentum and reversal.

**One provenance point (SHOWN from SSRN metadata; interpretation INFERRED).** The 2022 working paper (4170936) was titled around anchoring and "market anomalies", and its keywords name **nearness to the 30-day high**. The published version uses the **52-week** high, and its keywords say "N-week high". So more than one look-back window was studied over three years. Without the paper's robustness tables, the 52-week result can't be distinguished from the best of several windows. That's a specification-search risk, not a finding of error.

## 2. Economic mechanism and why it might persist (INFERRED, grounded in the cited literature)

**Mechanism.** It follows the equity account in George & Hwang (2004) and Li & Yu (2012, JFE), both cited by the paper:
- Traders use the recent high as a reference point. They are reluctant to buy above it, and they sell into it.
- When good news pushes a coin toward its high, prices under-react. The rest of the move comes later as the anchor is broken.
- Coins far below their high are not "cheap"; they keep under-performing as holders sell on rallies, for example to break even.

**Who supplies the return.** Anchoring buyers and sellers who trade against the information near the high: late buyers, and holders selling to get back to cost. In crypto, retail activity, salience of all-time-high headlines and the absence of cash-flow anchors make this plausible.

**Why it might persist:**
- **Limits to arbitrage:** shorting is costly or impossible in most small coins, so the low-nearness leg is hard to arbitrage.
- **Concentration in illiquid names:** frictions concentrate any mispricing there.
- **Attention cycles:** they keep recurring.

**What undermines persistence, for a long-only account:**
- If the spread comes mainly from the **short leg** (coins far below their high keep falling), a long-only account can capture only part of it, by avoiding those coins.
- Publication, and the growth of systematic crypto funds since 2021, may have reduced the effect. Wang & Pang's finding that crypto return premia are weakening, which I noted in Ledger U4, has not been verified.

## 3. Long-leg contribution

**From the Jia et al. paper: UNKNOWN** (tables not read). The best related evidence CryptKeep holds is SHOWN from our own Dec 6 full-text read of Fičura, recorded at `scout_lead_classification_20261206/build_v1.py`, entry `2026-10-29_T04#4`:
- **Signal and data:** distance from the **1-week** high, not 52-week; CMC data including delisted coins; 2017-06 to 2022-12.
- **Large, liquid, high-momentum coins:** the Q5−Q1 spread is +2.68% per week (t 4.93), but "profit mainly from the short leg". **Q5 alone is +0.69% per week, t 0.83**, not significant.
- **Small, illiquid coins:** the sign reverses (−3.67% per week, t −9.03). The author warns that closing-price execution may be unattainable there.
- **No costs, Sharpe or drawdown** are reported.

**Implication (INFERRED).** For the most comparable published signal, the long side alone was not reliably profitable. That doesn't decide the 52-week version, but it makes the long-leg question decisive rather than secondary.

## 4. Incremental value over momentum, reversal, liquidity and size

**From the paper:** CLAIMED robust to "standard controls"; coefficients and which controls were used are UNKNOWN.

**Overlap with existing characteristics (INFERRED):**
- **52-week momentum:** nearness correlates mechanically with it. A coin at its high has usually risen over the year, unless it peaked long ago and recovered.
- **Shorter-term trend:** it is also correlated with time-series trend over shorter windows. CryptKeep's incumbent decides on BTC and ETH against a 28-day reference close (`paper_btc_eth_trend_v2_20261012/tracker.py`).
- **Where the incremental information sits:** in the stock literature (George & Hwang 2004, CLAIMED), nearness dominates past-return momentum, because it separates coins that rose and are still near the high from coins that rose and have since fallen back. Whether that holds in crypto is exactly what must be tested conditionally.

**Existing CryptKeep evidence on correlated characteristics.** This is not evidence on nearness, and per the owner it must not decide the conclusion:
- E6 weekly cross-sectional momentum on the same Coinbase archive lost money: $1,000 → $157.93, and $310.89 at lower costs (`integrity_audit_20261015/vm_scratch/xs_rerun.json:768`). E6 bundled ranking, a positive-momentum filter, liquidity selection and weekly allocation, so it did not isolate any one component (engineering review, 2026-12-10).
- **What this means for NEAR-1:** nearness must beat a momentum-ranked portfolio built the same way, not just the universe.

**Overlap with existing designs:**
- **XSECT-CHAR-1:** not one of its seven hypotheses (`build_v1.py`: "none (not in XSECT-CHAR-1)").
- **CTREND-OOS:** an indicator-based trend factor. Not checked whether its indicator list includes a 52-week-high measure; to be checked before freeze.
- **The edge map and trial ledger:** no nearness trial.

## 5. Data: what exists and whether it is suitable

**Primary source:** `cryptkeep_data_archive/xs_momentum_20261012_candles_v1/`, with PROVENANCE.md and INVENTORY.csv, SHOWN:
- 492 Coinbase */USD daily files, 89 of them delisted at fetch, 2017 to 2026-10-11, fetched 2026-10-12.
- Each record holds low, high, open, close and volume.
- 15 products have internal gaps (XRP 904 days, STG 483).
- Products delisted before about 2022 are absent, so survivorship bias is reduced, not removed.

**Coverage, from INVENTORY first and last days only** (no prices read). Products with at least 365 days of history and still trading on each date:

| Date | Products (of which later delisted) |
|---|---|
| 2018-01-01 | 3 (0) |
| 2019-01-01 | 4 (0) |
| 2020-01-01 | 6 (0) |
| 2021-01-01 | 15 (2) |
| **2022-01-01** | **38 (9)** |
| 2023-01-01 | 133 (38) |
| 2024-01-01 | 211 (47) |
| 2025-01-01 | 223 (35) |
| 2026-10-01 | 306 (1) |

These counts come before the volume floor, gap rule and stablecoin exclusions, so eligible counts will be lower.

**Consequence (INFERRED; Phase 0 must confirm):**
- **The usable test window starts around 2022.** A 52-week cross-section of at least 30 coins starts early to mid-2022 at the earliest, not 2017.
- **Discovery** is about 2022–2024, covering one bear market and one bull. **Confirmation** is 2025-01 to 2026-09.
- This is a short, two-regime sample. A null result would be weak evidence.

**Supporting data:**
- **Size:** Coinbase has no market cap. The CMC weekly snapshots (2018-11 to 2026-10, 414 files; 383 IDs mapped in the XSECT draft) give market cap for mapped coins only. Size is therefore a secondary control on the mapped subset. Liquidity, measured as dollar volume and Amihud illiquidity from the candles, is the primary size-related control.
- **Execution:** EUR-market costs and Coinbase EUR availability for the 25-symbol mandate are separate questions. This archive is USD.

**Suitability:**
- **Good** for the predictive test.
- **Adequate** for a historical economic test, at modelled costs only. Small-coin costs are unmeasured anywhere in the repo; E1 covers BTC and ETH only.

## 6. Turnover, executable costs and break-even

**Turnover: UNMEASURED.**
- **Why it is probably lower than short-window momentum (INFERRED):** the 52-week high changes only at new highs, and nearness ranks move with weekly returns.
- **What still drives it:** crypto's weekly volatility (often 10–20%) moves ranks among coins with similar nearness.
- **Plausible range:** 20–50% of the top quintile replaced per week. That's a range for planning, not an estimate.

**Break-even arithmetic.** For a weekly long-only portfolio, break-even all-in cost per side = gross weekly excess return ÷ (2 × weekly one-way turnover).

Primary modelled cost = 0.50% fee + 0.25% slippage = **0.75% per side** (XSECT-CHAR-1 convention). The gross weekly excess the long portfolio needs just to break even at that cost:

| One-way weekly turnover | Needed gross excess / week at 0.75% per side | At 1.15% per side (stress) |
|---|---|---|
| 20% | 0.30% | 0.46% |
| 35% | 0.53% | 0.81% |
| 50% | 0.75% | 1.15% |

**For scale (INFERRED from the figures above, not a prediction):**
- If the long leg earned about half of a 130 bp per week spread, about 0.65% per week, it would clear costs only below about 43% turnover at the primary cost.
- Fičura's comparable long leg, +0.69% per week (insignificant and gross), sits at the same margin.
- **The economic case therefore hinges on the long leg and on turnover.** Both are unknown.

**A cost lever that needs no new signal.** Trade only the changes in holdings: a coin that stays in the top quintile is not sold and rebought. That netting made LOWVOL-1's costs look overstated (my Dec 10 finding). It belongs in the account design, not in a variant search.

## 7. Supporting and contradictory evidence

| Direction | Evidence | Status |
|---|---|---|
| Supports | Jia et al.: positive nearness slope; ~130 bp/week value-weighted long-short; robust to controls | CLAIMED, abstract only |
| Supports | Equity 52-week-high literature (George & Hwang 2004; Li & Yu 2012; Huang, Lin & Xiang 2021), cited by the paper | CLAIMED (not read here) |
| Supports | Fičura: large/liquid near-high minus far-from-high +2.68%/wk | SHOWN (our Dec 6 read), 1-week window |
| Contradicts or limits | Fičura: long leg alone +0.69%/wk, t 0.83; reversed sign in small coins | SHOWN |
| Contradicts or limits | The window moved from 30-day (2022 WP) to 52-week (2025): specification-search risk | SHOWN (metadata) / INFERRED |
| Contradicts or limits | Size of the claimed spread (~67%/yr arithmetic) suggests illiquid-coin or short-leg concentration | INFERRED |
| Limits | E6 momentum on the same archive lost money (bundled design) | SHOWN; momentum, not nearness |
| Limits | Usable 52-week cross-section only from ~2022 in the archive | SHOWN (inventory); eligibility UNVERIFIED |

**Status: insufficient evidence, not demonstrated failure.** Nothing CryptKeep holds tests nearness. The external evidence is abstract-level for the paper itself and indirect for the long leg.

## 8. Proposed evaluation: NEAR-1 (draft; not frozen, not authorized)

**Question.** Does proximity to the 52-week high select coins whose long-only returns beat:
- (a) the eligible universe;
- (b) an otherwise identical momentum-ranked portfolio;

after Coinbase costs, with point-in-time eligibility and continuous capital accounting? And does it carry information beyond momentum, reversal, liquidity, volatility, lottery-like returns and size?

**Data:** the archive in §5 only. The CMC snapshots are used for the secondary size control. No download.

**Timing (causal):**
- Decide at the Sunday UTC daily close, using only candles up to and including that Sunday.
- Trade at the Monday open; hold to the next Monday open.
- Same convention as XSECT-CHAR-1 and CTREND-OOS.

**Signal, fixed before any data is read:**
- **Nearness:** the Sunday close divided by the maximum daily close over the 365 days ending that Sunday.
- **Why closes:** maximum close rather than intraday high, because thin-book wicks in small coins would distort an intraday maximum.
- **History requirement:** at least 330 candles in the 365 days.
- The paper's exact definition is UNKNOWN. If the PDF shows a different definition, the owner decides which one is primary **before freeze**. There is never more than one primary.

**Point-in-time eligibility.** XSECT-CHAR-1 §4 rules, unchanged:
- stablecoin, wrapped and tokenized exclusions;
- at least 110 of 120 days present, with no gap over 3 days in the last 60;
- 30-day median dollar volume of at least $100,000;
- the redenomination screen;
- plus the 365-day history requirement above.

Delisted coins stay in until their last candle. A missing exit price is valued at 0% (primary), 50% and the last close. Nothing uses information after the decision date.

**Phase 0 (counts only):**
- **Discovery start:** the first week with at least 30 eligible coins.
- **Gate:** at least 100 discovery weeks and at least 30 eligible coins in every later week. Otherwise the outcome is **BLOCKED_DATA**: insufficient evidence, not failure.

**Predictive test (incremental value).** A weekly Fama-MacBeth regression of the holding-week return on rank-scaled nearness, with controls:
- 28-day return (E6 momentum);
- 52-week return, skipping the last week;
- 7-day return (reversal);
- log 30-day median dollar volume;
- Amihud illiquidity;
- 30-day volatility;
- the maximum daily return over 30 days;
- log market cap, mapped subset only, as a secondary.

Newey–West t with 4 lags. Discovery period only.

**Conditional check:** nearness quintiles within 52-week-return terciles. Is the nearness spread positive within momentum groups?

**PREDICTIVE** requires:
- a discovery slope greater than 0 with t ≥ 1.96 **including the 52-week-return control**;
- the same sign in confirmation.

**Economic test (continuous capital accounting):**
- **The account:** one account starting at $1,000, holding the top nearness quintile, equal weight, rebalanced weekly.
- **Trading:** only the differences are traded (netting). Costs apply to every traded dollar, including the first purchase and the final sale.
- **Costs:** 0.50% fee + 0.25% slippage per side (primary); 0.90% + 0.25% (stress).
- **Cash:** uninvested cash earns 0. With fewer than 5 eligible names in the quintile, the account holds cash.

**Benchmarks**, each built under the same rules and costs:
1. an equal-weight eligible-universe account;
2. a **momentum top-quintile account**, ranked on the 52-week return and otherwise identical. This is the incremental-value test;
3. BTC buy-and-hold;
4. cash.

**Reported:**
- ending value and weekly mean net excess against benchmarks 1 and 2, with stationary block-bootstrap intervals (4-week blocks);
- drawdown, turnover and Sharpe;
- **break-even all-in cost per side**, overall and by dollar-volume tercile;
- leave-top-3-weeks-out results;
- results by period;
- the share of profit from the bottom dollar-volume tercile.

**Verdicts**, under the AGENTS.md result classes; none is a strategy rejection:
- **ECONOMIC_CANDIDATE:**
  - PREDICTIVE;
  - and the long-only account's net mean weekly excess over **both** the universe and the momentum account is above 0 at the primary cost in both periods;
  - and its absolute net return is above cash;
  - and the result is not mainly from the bottom liquidity tercile.
- **PREDICTIVE_NOT_ECONOMIC:** the signal is informative, but the long-only account fails after costs or against momentum. The cause is classified as costs, turnover, short-side concentration or overlap with momentum.
- **NO_EVIDENCE_UNDER_TESTED_CONDITIONS:** the slope is not significant conditional on 52-week momentum, or the sign reverses in confirmation. Scope is stated: 2022–2026, Coinbase USD, this definition.
- **BLOCKED_DATA:** the Phase 0 gate fails.

**What would invalidate the hypothesis for this account (stated in advance):**
- no incremental slope given 52-week momentum;
- a long-only account that doesn't beat the momentum account;
- a primary-cost break-even below 0.75% per side;
- results concentrated in the bottom liquidity tercile;
- a sign reversal in confirmation.

**Trial accounting:**
- **This study:** 1 hypothesis × 2 cost levels = 2 strategy cells, plus 4 benchmarks.
- **Earlier trials on this archive, counted for the Deflated Sharpe:** E6 and its sensitivities.
- **If XSECT-CHAR-1 runs first:** its 14 cells are counted too.
- **No windows other than 52 weeks are tested.** The paper's 30-day variant is not added.

**Relation to XSECT-CHAR-1.** It could be added as H8 in the same data pass, since it shares the universe, timing and controls. That would change XSECT-CHAR-1's Holm family from 7 to 8. Running it standalone keeps XSECT-CHAR-1 as drafted. Either way the data pass and loader code are shared. **Owner's choice.** I recommend standalone, for two reasons:
- its economic test adds a momentum benchmark and continuous accounting that XSECT-CHAR-1 lacks;
- its usable window (from about 2022) is shorter than XSECT-CHAR-1's.

**Resources:**
- one script (a loader reused from XSECT/E6, plus the signal, regressions and account), about a day of build;
- synthetic tests: look-ahead, netting, delisting valuation and the eligibility edge cases;
- hand checks against raw candles;
- one independent review;
- minutes of compute;
- **no new data and no spend.**

**One input from the owner would sharpen the design before freeze:** the paper's PDF, which is free from SSRN 5386180 after a human check. It would settle:
- the nearness definition;
- the long-leg and size-group results;
- turnover and costs;
- the robustness across windows.

## 9. Recommendation (justified)

1. **Pursue, in a bounded way.** The signal is cheap to compute from data already held. It has a stated behavioural mechanism with a long equity record. Nothing in CryptKeep tests it. Current evidence is insufficient, not negative.
2. **First obtain the paper's tables.** The long-leg and size-group results decide whether the economic test is promising. Fičura's comparable long leg was insignificant. If the paper shows the long leg is insignificant, or confined to small coins, NEAR-1 still answers the long-only question, but with lower expectations. That doesn't close it.
3. **Then run NEAR-1 once**, if you authorize it, under the protocol above, with Phase 0 deciding feasibility first.
4. **Don't merge it with the incumbent or E6 conclusions.** The incremental-value test against a momentum account is built in for exactly that reason.

**Expected value (INFERRED, not a forecast):**
- The most likely outcome is PREDICTIVE_NOT_ECONOMIC or NO_EVIDENCE, given the short window, Fičura's long-leg evidence and the costs.
- The upside, a long-only selection rule that beats momentum after 0.75% per side, would be the first cross-sectional selection result on this archive.

## Sources
- RePEc record: https://ideas.repec.org/a/eee/jbfina/v182y2026ics0378426625002122.html
- SSRN 5386180: https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5386180
- SSRN author page (4170936 and 5386180): https://papers.ssrn.com/sol3/cf_dev/AbsByAuth.cfm?per_id=2728738
- QuantSeeker recap: https://www.quantseeker.com/p/weekly-research-recap-734
- Repository:
  - `docs/research/research_scout/reports/2026-10-29_0343Z_T04.md` lines 79–90;
  - `docs/research/scout_lead_classification_20261206/build_v1.py` (T04#4, T04#5);
  - `docs/research/xsect_char_1_20261205/PREREGISTRATION_DRAFT.md` §2–§6;
  - `cryptkeep_data_archive/xs_momentum_20261012_candles_v1/PROVENANCE.md`, `INVENTORY.csv`.
