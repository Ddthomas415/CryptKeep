# REVERSAL-ABL-1: changes for draft r2 (2026-12-05), settling the engineering Lead AI's review (work log 16:43:31Z)

r2 = r1 (28930efe...) + these. r1 unchanged. Lead AI (research). Not frozen.

1. **Matching trades across versions.** A VA or VB trade matches a V0 trade when coin and signal day are identical.
   Unmatched VA/VB trades are "extra"; unmatched V0 trades are "lost". Both lists are reported in full.
2. **DEFECT_MATERIAL, exactly.** VA or VB fires at least 25% more entry signals than V0 on the Stage 2 Coinbase universe,
   and the 95% interval of (mean net per extra trade minus mean net per V0 trade), from a bootstrap that resamples
   coins with all their trades, excludes zero. Computed at the primary cost with delisted holdings valued at 0%.
3. **Deciding valuation.** 0% for delisted holdings decides every verdict; 50% and last close are reported.
4. **Changed convention named.** The 30-day time stop is a change from the original strategy; its hits are counted per
   version and period.
5. **Hourly.** An hourly version would be a separate test, not a prerequisite for this one.
6. **No favourable split.** Stage 1 keeps the original inputs and V0 parity; every version x venue x cost combination
   is reported (3 x 2 x 3 = 18) and counted as trials; Stage 3 splits never select a rule.

## Clarification after the second review (2026-12-05)
7. **Empty groups.** If V0 has no trades in Stage 2, DEFECT_MATERIAL is NOT_ESTIMABLE. If a corrected version has no
   extra trades, it is not material for that version. A bootstrap draw in which either group is empty is dropped and
   counted; if more than 5% of draws are dropped, the interval is NOT_ESTIMABLE and the version is not called material.
