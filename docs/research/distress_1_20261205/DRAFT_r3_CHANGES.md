# DISTRESS-1: changes for draft r3 (2026-12-05), settling the engineering Lead AI's review (work log 16:43:31Z)

r3 = r1 (6efa9ac6...) + r2 changes (7caab14d...) + these. Earlier files unchanged. Lead AI (research). Not frozen.

1. **Truncated windows.** A decision is evaluated only if its outcome window ends on or before the venue's data end
   (2026-10-11 Coinbase, 2026-10-09 Binance); later decisions are excluded and counted, never scored as non-events. A
   coin that stops trading inside the window: O1 (or O1-B) is an event; O2 and O3 use the closes available before it
   stopped, with the stop valued at 0% (primary), 50% and last close.
2. **Combined score.** The exclusion test uses a separate logistic model fitted to the union outcome (O1 or O2), same
   seven predictors, same fitting rules. Every excluded coin-week records which outcomes occurred (O1 only, O2 only,
   both, neither), so avoided losses can be attributed.
3. **Event floor versus pooling.** A venue-year below 10 events is BLOCKED_DATA and cannot be rescued by pooling.
   PROTECTIVE_CANDIDATE requires the model to beat the liquidity-only baseline in every venue-year that meets the floor,
   with at least 3 such venue-years in total. Pooled results are reported, not decisive.
4. **Model fallback, fixed before fitting.** Unpenalized logistic regression; if a fit fails to converge or shows
   complete separation, ridge with penalty 1.0 on standardized predictors is used for that window and the switch is
   recorded.
5. **Horizons and floor.** 13 and 26 weeks and the USD 10,000 floor stay as declared, with Phase 0 coverage counts.
6. **Regulatory delistings.** Excluded only with a dated public notice on file; none is on file now, so none is
   excluded.
7. **Dependence.** Bootstrap intervals resample coins (all of a coin's decisions together) within each venue; the pooled
   report resamples asset identities, so a coin listed on both venues moves as one unit.

## Clarifications after the second review (2026-12-05)
8. **Temporary gap versus delisting.** Only a terminal stop counts as stopping: no later candle anywhere in the archive
   (and, for O1, Coinbase status "delisted" at fetch; for O1-B, absent from the 2026-10-09 trading list). A gap followed
   by later candles is missing data: O2 and O3 use the closes after the gap; the gap is counted, never an event.
9. **When the combined outcome is known.** The O1-or-O2 label enters training only after its 26-week window has ended
   (decision date at most the training cutoff minus 26 weeks), even if an O1 event happened earlier. O1-only and
   O2/O3-only models keep their own 13- and 26-week rules.
