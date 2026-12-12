# NEAR-1 results: Phase 0, Stage A (replication), Stage B (historical confirmation) — 2026-12-11

**Run and provenance:**
- One authorized run under protocol v1.2, frozen 2026-12-11T12:48:01Z (`FREEZE.txt`).
- Run 12:48:10Z–12:48:40Z, exit 0 (`out_run.log`). Outputs: `out/phase0.json`, `out/result.json`.
- Independent pre-run review: READY_WITH_MINOR_FIXES; its must-fix was applied before the freeze.
- Post-run verification: see §6.

**Costs, write-off and period:** all figures are at c = 0.75% per side with the 0% write-off, unless stated. Accounts are continuous $1,000 accounts per stage. Data covers Coinbase USD to 2026-10-11.

## 1. Phase 0 (SHOWN)
- **Inputs:** all pinned hashes verify, including all 494 SHA256SUMS lines. The hand check shows 0 mismatches in 25.
- **Stage A:** starts **2021-12-13** (the first Monday with at least 30 eligible coins: 31). It has 160 weeks; Stage B has 91. There are no skipped weeks, so the gate passes.
- **Eligible coins per week:** min 31, median 128, max 207.
- **Data checks:** no redenomination flags; no ties at the quintile cutoff for nearness or momentum. Max-close days with very low volume: 183 of 30,789 coin-weeks (0.6%).
- **Continuation overlaps:** RNDR and RENDER were both eligible in 19 weeks, MATIC and POL in 6. That counts one asset twice in EW for those weeks; the effect wasn't measured.

## 2. Measured economic outcomes (facts, before any inference)

| | Stage A (2021-12-13 → exit 2025-01-06) | Stage B (2025-01-06 → exit 2026-10-05) |
|---|---|---|
| **NEAR ending value** | **$450.45 (−55.0%)** | **$281.34 (−71.9%)** |
| EW universe | $654.16 (−34.6%) | $190.96 (−80.9%) |
| MOM (52-week return) | $259.89 (−74.0%) | $321.13 (−67.9%) |
| BTC hold | $1,934.20 (+93.4%) | $866.46 (−13.4%) |
| NEAR excess vs EW | **−$203.71** | **+$90.37** |
| NEAR excess vs MOM | **+$190.56** | **−$39.79** |
| NEAR excess vs BTC | −$1,483.75 | −$585.13 |
| NEAR before costs (c = 0) | $746.90 (EW $775.80) | $349.70 (EW $213.90) |
| NEAR mean weekly turnover (EW, MOM) | 20.7% (6.8%, 17.8%) | 15.4% (7.8%, 15.0%) |
| NEAR costs paid | $210.80 | $97.70 |
| NEAR max drawdown (EW, MOM, BTC) | 84.4% (80.3%, 87.7%, 68.0%) | 85.2% (88.7%, 83.0%, 51.9%) |
| NEAR position P&L by dollar-volume tercile (low / mid / high) | −163.3 / −20.0 / −366.2 | −118.7 / −9.7 / −590.2 |
| Delisting events: NEAR / EW write-offs | 1 / 18 | 2 / 20 |

**What the measurements say:**
- **Absolute:** NEAR lost money in both stages and trailed BTC by a wide margin in both. Stress costs (1.15%) gave $343.84 and $250.53.
- **Against EW:** it trailed in Stage A, even **before costs** ($746.90 against $775.80). It led in Stage B, where the whole universe fell about 81%.
- **Against momentum:** it led in A and trailed in B.
- **Liquidity:** losses were concentrated in the **most liquid** tercile, not the least liquid.
- **Write-off sensitivity:** the conclusions are unchanged at the 50% and last-close write-off values. EW's ending values rise at those values, which widens the A deficit (to −$250 and −$301) and slightly narrows the B lead (+$88 and +$86).

## 3. Statistical status (separate from the measured outcomes)

**Regression**, holding return on rank-scaled characteristics with momentum, reversal, liquidity, volatility and lottery controls:

| | Stage A | Stage B |
|---|---|---|
| Mean slope | +0.0048 | **−0.0208** |
| Newey–West t | 0.69 | **−2.03** |
| Market-cap secondary t | 1.44 | −1.23 |

- **Not PREDICTIVE:** Stage A is not significant.
- **Stage B points the other way:** coins near their 52-week high **underperformed** after controls, and the t is about −2.
- **Double sort:** the near-high minus far-from-high spread within momentum terciles was small and mixed in sign.

**Bootstrap, annualised mean weekly excess** (90% interval):

| Against | Stage A | Stage B |
|---|---|---|
| EW | −14.7% [−36.2, +7.7] | +19.9% [−7.7, +50.9] |
| MOM | +16.9% [−3.5, +37.5] | −9.9% [−23.8, +4.1] |

All four intervals include 0.

**Power:** the minimum detectable effect against EW is 24.7% (A) and 34.1% (B), above the relative cost hurdles of 10.86% and 5.93%. **Not powered.**

**Exact break-even** (the account-based measure governs):
- **Stage A:** against EW, behind at every cost on the grid. Against MOM, ahead only below c* = 6.34% per side.
- **Stage B:** against EW, ahead only below c* = 3.54%. Against MOM, behind at every cost.
- **Analytical cross-checks:** 6.41% (A, MOM) and 3.25% (B, EW).

## 4. Label (protocol §10, computed in code)

**INCONCLUSIVE:**
- **Why not NEGATIVE:** NEGATIVE requires the same benchmark to be negative in both stages. EW was negative only in A, and MOM only in B.
- **Why not NO_EVIDENCE:** that label needs power, which the data didn't have.

**What the label does not hide (C3):**
- the strategy **lost money in absolute terms in both stages**;
- it trailed BTC in both;
- its relative results flipped sign between stages;
- the confirmation period's regression slope was **negative**, at t −2.03.

**Plain reading:** on Coinbase USD in 2021–2026, proximity to the 52-week high did **not** produce a usable long-only selection advantage, and the most recent period points the other way. This is a measured historical result under the tested conditions. It does **not** establish that the published mechanism fails elsewhere: other venues, universes, long-short form, earlier periods or value weighting.

## 5. Limitations
- **Sample and history:**
  - Stage A starts with 31 eligible coins.
  - Products delisted before about 2022 are missing (survivorship).
  - The archive had already been seen by E6.
- **Universe:**
  - Token migrations are written off at 0%.
  - RNDR/RENDER and MATIC/POL were double-counted in EW for 25 weeks.
- **Execution:** the Sunday close and the Monday open are effectively the same instant. Costs are modelled, not measured, for small coins.
- **Long-leg evidence:** the paper's long-leg evidence remains UNRESOLVED.
- **Literature window search:** the number of windows the authors tested is unknown.
- **Nominal trials:** 11 (2 here plus 9 E6). These are not independent.

## 6. Independent post-run verification: PASS_WITH_ISSUES
The same independent reviewer wrote its own minimal implementation from the raw candles, without importing `near1.py`, and did not rerun the study.

**Exact matches:**
- `FREEZE.txt` hashes;
- eligible counts in all 251 stage weeks (0 mismatches), and the Stage A start (the week before had 29 eligible);
- NEAR and EW ending values in both stages, to the cent;
- MDE and drawdown;
- the Stage A and B near-slope Newey–West t (0.6944 and −2.0295);
- the label derivation, which also holds under both alternative write-off values and the stress cost.

**Consistent:** reconciliation, BTC turnover, break-even crossings against the analytical cross-check, and that every write-off is a product delisted in INVENTORY.csv.

**Issues (reporting only; no number or label changes):**
- **(a) MPL, not on the §5 migration list, was written off by NEAR in Stage B.** It probably migrated to SYRUP (SYRUP listed 2025-03-13; MPL delisted 2025-04-30). At the last-close write-off, NEAR's Stage B ending value is $300.81 rather than $281.34.
- **(b) Several write-offs are probably migrations or renames** (INFERRED, unverified):
  - in EW: NU and KEEP (to T), POLY, GALA, LOOM, MATIC, RNDR, MKR, MPL, EOS, RBN and TVK;
  - in NEAR: LOOM (A), and MPL and MKR (B).

  The 0% write-off penalises whichever account held them. NEAR's sign against EW is the same under every write-off value.
- **(c)** The absolute losses, BTC dominance and the negative Stage B slope should be stated plainly. They are, in §2–§4.

**Not independently recomputed:** MOM and BTC account values; the alternative write-off and stress runs; the bootstrap intervals; the market-cap secondary regression; the double sort; the tercile split (whose totals are consistent); and the per-week exclusion reasons.

**Write-off products (primary run):**
- **Stage A:** NEAR LOOM; MOM LOOM. EW (18): COVAL, DESO, ENJ, GALA, JUP, KEEP, LOOM, MIR, NU, OMG, POLY, REN, RGT, RLY, SYLO, UNFI, VGX, YFII.
- **Stage B:** NEAR MPL, MKR; MOM MKR, MPL. EW (20): BIT, DYP, EOS, ERN, FX, LOKA, MATIC, MKR, MOBILE, MPL, MUSE, ORN, PRQ, RBN, RNDR, STORJ, SYN, TIME, TRU, TVK.

## 7. Recommended next action and expected value
- **Stage C:** no forward validation is warranted for this rule. Stage C passes only if the strategy beats EW and MOM and makes money in absolute terms, and nothing in A or B suggests it would. The confirmation slope is negative. Expected value of running it: low.
- **Status:** keep the mechanism's status as "not supported on Coinbase USD long-only, 2021–2026". It is not rejected in general.
- **What would reopen it:** evidence that the effect lives in a different implementation, such as value weighting, long-short form, or a universe or period outside this one. Any such test would be new and need separate authorization.
- **Resources used:** about 1 session of build and run, two independent reviews, 30 s of compute, no spend.
