# E11-ALLOC-1: changes for draft r2 (2026-12-05), settling the engineering Lead AI's review (work log 16:43:31Z, O-242)

r2 = r1 (0c4cfe3f...) + these. r1 unchanged. Lead AI (research). Not frozen.

1. **Correction (O-242).** r1 said the 30% cap binds only when three or fewer coins are active. Wrong: `cap x K < 1`
   is a feasibility test, not the clipping test. With inverse-volatility scores [100, 1, 1, 1] the first weight is
   clipped at 0.30 with four coins active. Every arm records each week where any weight is clipped.
2. **One volatility estimator for every paired arm.** E10's: simple daily returns, population standard deviation,
   30 days, annualised by sqrt(365). A4 becomes inverse-volatility weights from that estimator passed through Module A's
   own `capped_weights()`. Module A exactly as implemented (log returns, sample deviation, 60 days, equal-capped fallback)
   becomes reference arm A5, reported but outside the paired attribution.
3. **Cap handling, fixed now.** In every capped arm, weight above the cap goes to cash; no renormalisation.
4. **Exposure matching.** Paired differences are reported over all weeks and over weeks where neither arm of the pair
   clipped, with realised exposure for both arms. A difference that appears only in clipped weeks, or with a realised
   exposure gap above 5 percentage points, is not attributed to weighting.
5. **Trial count.** A1, A2-A4 x 3 caps, A5 = 11 configurations x 2 fees, plus the 60-day estimator and the
   expanded-universe sensitivities (2 more, counted), plus E10's recorded trials.
6. **The +3 percentage points a year bar** is the drafted E11 choice, stated as such; effect sizes are reported whatever
   the bar says. Nothing here creates a portfolio-work or ED-002 exception.

## Correction after the second review (2026-12-05, O-243)
7. **Cap handling replaces item 3.** `capped_weights()` (`scripts/research/module_a_candidate.py` lines 27-45)
   redistributes capped excess to the uncapped coins; it does not leave it in cash. One rule for every capped arm, chosen
   before any outcome: weights are capped at 0.30 of the portfolio and the excess is redistributed to uncapped active
   coins in proportion to their scores, up to the arm's deployment (A2: E_t; A3, A4: 1.0). Cash holds only what cannot
   be placed because every active coin is at the cap (deployment above K x 0.30). For A4 with K x 0.30 >= 1 this equals
   `capped_weights()` exactly; a unit test must show that equality before any run.
