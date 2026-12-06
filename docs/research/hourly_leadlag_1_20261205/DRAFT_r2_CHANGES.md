# HOURLY-LEADLAG-1: changes for draft r2 (2026-12-05), settling the engineering Lead AI's review (work log 16:43:31Z)

r2 = r1 (b43cabe4...) + these. r1 unchanged. Lead AI (research). Not frozen.

1. **Confirmation target.** The Wald test has no sign. Confirmation requires the combined leader effect, the sum of
   the BTC and ETH coefficients, to have the discovery sign in the confirmation window; its t is reported.
2. **Spillover test.** Horizon k = 1 only; the BTC coefficient in the lowest liquidity tercile must exceed the highest
   tercile's (one-sided, inside the Holm family as before).
3. **Execution clock.** An hour's candle is treated as known only after the hour ends. Primary practical execution:
   entry at the open of hour t+2 (one full hour after the signal hour closes), exit k hours later. Entry at the open of
   t+1 is reported as an idealized upper bound and cannot decide the verdict.
4. **In-sample labels.** Economic results that use discovery-fitted coefficients are labelled in-sample in the
   discovery window; only confirmation-window results count toward ECONOMIC_CANDIDATE.
5. **No overlapping positions.** One open position per coin at a time; a new signal while a position is open is
   skipped and counted. Per-trade results are not portfolio evidence; a portfolio test would be a separate design.
6. **Kept as declared.** The 720-hour eligibility and USD 10,000 floor stay, with Phase 0 counts. ETH is not tested
   separately (that would be another trial).

## Clarification after the second review (2026-12-05)
7. **Forecast aligned with the tradable entry.** For the primary (practical) execution, the regression outcome is the
   log return from the open of hour t+2 to the open of hour t+2+k, fitted on discovery data, and the cost hurdle is
   applied to that forecast. The idealized t+1 version keeps its own outcome (t+1 to t+1+k) and its own fit, and is
   reported only. The predictive Holm tests use the t+2 outcome.
