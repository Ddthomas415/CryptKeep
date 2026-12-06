# COSTAWARE-1: changes for draft r2 (2026-12-05), settling the engineering Lead AI's review (work log 16:43:31Z)

r2 = r1 (6826f8e8...) + these. r1 unchanged. Lead AI (research). Not frozen.

1. **Arm D state transitions (complete list).**
   - Flat, E10 target above 0, entry gate passes (mu(s) x h >= 2c): buy to the E10 target weight.
   - Flat, E10 target above 0, entry gate fails: stay flat.
   - Held, E10 target above 0: size changes follow band 0.10.
   - Held, E10 target 0, exit gate fires (mu(s) x h <= -2c): sell everything.
   - Held, E10 target 0, exit gate does not fire: keep the units unchanged (no resizing) until the exit gate fires or
     the E10 target turns positive again.
2. **What beats what.** Primary metric: net terminal value per coin at the 0.50% fee. "D beats A" for a coin means a
   higher net terminal value. The 60% bar counts coins on that metric. The verdict also needs D's median Sharpe above
   A's and B's, as in r1. B and C are compared with A on the same metric.
3. **Fixed before test data.** mu(s) by quintile and h (mean weeks a position stays open under arm A) are computed on the
   calibration set and written to the result file before any test-set return is computed. 2c is the round-trip cost at
   each cost setting.
4. **Arm C** stays labelled post-hoc comparator; it can support BAND_SUFFICIENT only together with arm B.
5. **Trial count.** 4 arms x 3 cost settings = 12 configurations, plus E9's and E10's recorded trials.
6. **Fresh versus calibration.** The test coins were not used to calibrate, but the archive was used by E6 and VOLFC-1:
   the result is labelled out-of-calibration, not fresh history.

## Clarification after the second review (2026-12-05)
7. **The three cost settings, per side:** (1) fee 0.50% + slippage 0.10% (verdict); (2) fee 0.90% + slippage 0.10%;
   (3) fee 0.50% + slippage 0.25% (small-coin sensitivity). 2c in arm D is twice the setting's fee plus slippage.
