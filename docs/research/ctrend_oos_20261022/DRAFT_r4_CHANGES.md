# CTREND-OOS: changes for draft r4 (2026-12-05), settling the engineering Lead AI's review (work log 16:43:31Z)

r4 = r2 (17f37328...) + r3 changes (b9a0df2a...) + these. Earlier files unchanged. Lead AI (research). Not frozen.

1. **Cap availability.** The snapshot's date stamp does not prove it existed by the signal close. Caps, ranks and the
   top-1000 universe test use the snapshot dated the previous Sunday (signal date minus 7 days).
2. **Indicator buffer.** Complete-buffer convention: a coin is eligible only with all 210 daily candles before and
   including the signal day (replaces D1's "at least 200 of 210"). EMAs are seeded at the start of that full buffer.
3. **Unit changes.** A flagged day is treated as a unit change only with dated evidence (an exchange notice or a
   documented redenomination). Without it, the series is split at the flagged day and the coin is ineligible for the
   210 days after it. The adjudication list is frozen before any return is computed.
4. **Separate the primary question from reference comparisons.** PASS and FAIL rest only on the primary hypothesis:
   the long-only top quintile against the value-weighted market of the same eligible universe (r2 section 1). The BTC
   hold and BTC/ETH incumbent comparisons in r2 lines 157-164 become reference results, reported and not decisive. A
   promotion criterion against the incumbent, if wanted, needs its own owner-approved registration.
5. **Scope of a FAIL.** A FAIL applies to this recipe, this Coinbase universe, these costs and these dates, not to the
   trend-factor family. The external reassessment is not evidence for or against this long-only test.
