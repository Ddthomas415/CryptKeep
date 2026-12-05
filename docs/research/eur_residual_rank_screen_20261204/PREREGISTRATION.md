# EUR residual-vs-raw ranking screen

Bot relation: STANDALONE; runtime configuration not checked or needed.
Owner approval: "GO FOR IT MORNING STAR", directly after the request for one offline
EUR residual-versus-raw screen. D5's portfolio hold remains unchanged.

- Question: does removing common market exposure from a 28-day ranking improve the
  after-cost outcome of a seven-day long-only selection over raw ranking and cash?
- Data: the saved F2 daily EUR archive, with these fixed covered bases: ADA, ATOM, AVAX,
  BTC, DOGE, DOT, ETH, FIL, LINK, LTC, SOL, UNI. This is a survivor-selected slice,
  not an estimate for all 25 mandate assets. Reasons for excluding the other 13:
  11 lack EUR histories in the snapshot; XRP has a long zero-volume break; MATIC
  delisted inside the common span. No change to the mandate.
- Rank at the end of each UTC Sunday. Use 58 preceding daily log-return observations
  through that close. For each asset use the mean daily log return of the other 11
  as its market factor. Estimate slope by centered OLS on the first 30 returns;
  subtract slope times the daily factor from each of the final 28 returns. Rank their
  sum against a control using the unadjusted sum of those same 28 returns. Ties use
  ascending symbol. Keep the top three per arm, regardless of score, for equal exposure.
- Each selected name is a separate normalized EUR 1,000 observation, not an account
  or a share of a shared portfolio. No compounding, carry, trading orders or partial
  fills. Buy at Monday open after the Sunday close; sell seven days later at the
  next Monday open. Adjacent events may meet at, but never overlap beyond, that open.
- Periods: 2022-01-01 to 2023-12-31 and 2024-01-01 to 2026-12-01, inclusive.
  Decision, entry and exit must fall within their own period. Use earlier data for warm-up.
  Missing, zero-volume or invalid required bars invalidate the paired week; save its
  reason and mark the entire screen INCOMPLETE. No forward-fill or unmatched weeks.
  Looking at full-day volume for simulated opens is retrospective and is not a
  historical permission or fill check.
- Costs: 0.50% fee per side primary, 0.90% stress, each plus 0.25% adverse price per
  side as an assumption reused from E6. Spend EUR 1,000 including the entry fee and
  deduct the exit fee from proceeds. No maker assumption, measured spread, operating
  costs, precision, or claims of executable size. Cash has zero modeled return.
- Report each week and period at both cost levels: mean net EUR per EUR 1,000
  observation for both arms, difference, positive-net fraction, worst observation,
  and per-asset observations/mean. Compare using unrounded numbers. Advance to a fresh
  test only if residual ranking is strictly positive and strictly beats raw ranking
  in both periods at the primary cost. Stress is a sensitivity, not a rescue.
- One residual configuration and one matched control, descriptive only. Existing
  history is reused, weeks share overlapping signal windows, and observations within
  a week are dependent. No significance, portfolio, economic deployment, or promotion
  claim. Preserve the result without tuning or another data run.
