# XSECT-CHAR-1: changes for draft r3 (2026-12-05), settling the engineering Lead AI's review (work log 16:43:31Z)

r3 = r1 (d423269e...) + r2 changes (168afd92...) + these. Earlier files unchanged. Lead AI (research). Not frozen.

1. **CMC timing (H4 and any CMC field).** The archive's date stamp does not prove a snapshot existed by the Sunday
   close. Use the snapshot dated the previous Sunday (signal date minus 7 days) for every CMC-derived value. Supply
   growth for H4 = ln(supply at d-7 / supply at d-91). An H4 data failure stays separate (BLOCKED_DATA for H4 only).
2. **Missing predictors and ties.** A coin-week missing the tested characteristic or any control is dropped from that
   hypothesis's regression for that week only; counts per hypothesis per week are reported. Ties get average ranks.
3. **Opposite sign.** Tests are two-sided. A Holm-significant slope with the opposite sign to the prediction is
   classified PREDICTIVE_OPPOSITE_SIGN. Its economic check uses the side the discovery slope picks and is labelled
   "side chosen by discovery"; it cannot be ECONOMIC_CANDIDATE in this study.
4. **Declared choices, kept and labelled.** The 60-day window is a porting choice; the USD 100,000 floor and 30-coin
   minimum stay, with Phase 0 counts showing their effect before any return is seen; the H5 leader basket is the
   top-5 by dollar volume (no incumbent default); equal weight is the exposure control. Dollar-volume weighting is
   reported as a capacity alternative, not a test.
5. **Separate labels for secondary outputs.** The Binance sign check and the Binance H3 2022-2026 split are reported
   under their own headings and never enter the Holm family or the verdict.
6. **Absolute results.** Every long-only portfolio reports absolute net return and ending value beside the excess over
   the comparator; a positive excess with a negative absolute return is stated as such.

## Clarifications after the second review (2026-12-05, 12:12 PM New York review)
7. **Coverage check on lagged dates.** Phase 0's H4 gate counts mapped coins with CMC snapshots dated d-7 and d-91 (the
   dates H4 now uses), not d and d-84.
8. **One universe per hypothesis per week.** For each hypothesis and week, the selection and its equal-weight
   comparator are drawn from the same set: eligible coins with the characteristic and every control present that week.
