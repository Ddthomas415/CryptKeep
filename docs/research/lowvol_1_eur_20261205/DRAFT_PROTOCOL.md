# LOWVOL-1 (U-20): EUR low-volatility selection screen

Status: design only, not frozen or authorized for execution. Owner replied
"approve" to the design-only proposal on 2026-12-05. No trial has run.

Bot relation: STANDALONE. Runtime configuration not checked or needed.

## Question and scope

Does selecting the lowest-volatility third of the same eligible EUR spot
universe improve net returns relative to equal-weight exposure to that universe,
or does it mainly reduce downside? This tests selection, not the position-sizing
rule of VOLTGT-1, the forecast quality of VOLFC-1, or residual momentum. The paper
already scouted in [October](../research_scout/reports/2026-10-19_T04.md) motivates
the hypothesis, not any claim about executable Coinbase costs.

Use the saved [F2 EUR daily archive](../../../research/coinbase_eur_daily_20261202/REPORT.md)
only. Its manifest SHA-256 at design time is
`105b6fed105290bfda0e77963732e49e4875c7ef9758350e6c7d7d937d29fb42`.
Fix the 12 bases with the common traded history: ADA, ATOM, AVAX, BTC, DOGE, DOT,
ETH, FIL, LINK, LTC, SOL and UNI. No special weight, priority or benchmark for
BTC or ETH. Eleven mandate bases have no EUR product in the archive snapshot;
XRP has a suspension gap and MATIC a delisting inside the window. This is a
survivor-selected subset, not the original top-100 proposal, full 25-symbol
coverage, or point-in-time tradability. It does not change either universe.

## Fixed comparison

- Use the last UTC daily close of each calendar month as the decision cutoff.
  Rank ascending on the population standard deviation of the 90 daily log
  returns ending at that close (91 contiguous, valid traded closes). Use
  ascending base symbol to break exact ties. Use no future price, volume or
  product status to compute a score or substitute a name.
- **Selection:** four lowest-ranked names, equally weighted. **Control:** all
  12 names, equally weighted. Both allocate the same starting exposure, 100%
  of the episode's hypothetical cash inclusive of entry fees. Report zero-yield
  cash separately, not as evidence of a risk-adjusted selection edge.
- In each independent month, enter at the archived open on day 2 of the month
  (one full UTC day after the decision becomes available) and exit at the next
  month's day-2 open. Use entry months March 2022 through October 2026, inclusive
  (56 paired episodes); the final exit is 2026-11-02. Report calendar-of-entry
  blocks March 2022 to December 2023 (22) and January 2024 to October 2026 (34),
  and the pooled result. These are descriptive slices of the same reused data,
  not holdouts. Do not move dates after seeing returns.
- Each episode is an arithmetic weighted combination of independently modelled
  symbol returns, not a funded or compounded portfolio. No shared cash ledger,
  rollover, strategy combination, or netting consecutive holdings. Each episode
  incurs entry and exit costs on every allocation; report bought and sold gross
  notional separately and their sum divided by initial episode cash. A future
  carry-aware design may differ; this screen must not reject it by implication.

## Cost, data and liquidity handling

Use the D3 EUR 1,000 normalization for both arms, not as a symbol gate or
promised fill size. Allow fractional modelled quantities and no minimum order
assumption. At each fee level the entry debit includes the fee; deduct exit fees
from proceeds. With entry and exit opens `P_in` and `P_out`, side fee `f`, and
adverse adjustment `s`, the per-symbol net return is
`(P_out / P_in) * (1 - s) * (1 - f) / ((1 + s) * (1 + f)) - 1`.
Use `f=0.005` primary and `f=0.009` stress; `s=0.0025` per side in both, matching
the earlier EUR rank screen's modeling assumption. Report `f=0.0025` as a
fee-only sensitivity with the same adverse adjustment, not a simulated maker
fill model. Report zero-cost gross returns and cost drag separately. No verified
spread, depth, executable size, precision or operating-expense allocation.

Validate the archive and required daily dates, finite positive prices, and
positive traded volume for all input, mark and fill bars used by either arm.
No forward fill, shifted opens, silent dropped rows, or replacement names.
Any invalid required bar makes that paired episode and the overall screen
INCOMPLETE; record the asset, date and reason. Execution-day full-day volume is
retrospective data-quality evidence, not a signal input or proof of a fill.
For each name, report the median of daily volume times close on the same 90
return-ending dates known at the decision. Report modelled order notional
relative to that proxy; flag thin or unknown capacity without excluding
otherwise valid signal observations. The proxy is not order-book depth or a
pass/fail liquidity threshold.

## Reporting and decision

Report gross and net EUR per normalized EUR 1,000 for both arms and the paired
difference, costs and turnover, fraction of positive episodes and positive
paired differences, worst episode, and worst peak-to-trough drawdown **within**
an episode (initial cash, closes from entry day through the day before exit,
then terminal net proceeds; no stitched portfolio). Reuse the entry fee and adverse entry price in interim
marks; interim positions are valued at close without assumed liquidation.
Include selection counts and contribution by symbol. Evaluate comparisons on
unrounded values.

- Consider a fresh validation proposal only if the screen is complete, the
  primary-cost pooled mean net result is strictly above cash and the control,
  and the unrounded arithmetic mean of the paired net EUR differences
  (selection minus control) at primary costs is strictly positive in each
  predeclared block. The fraction of positive episodes is descriptive only.
  The block requirement guards against one block alone driving the comparison.
- On a complete screen, report descriptive risk reduction only if, at primary
  costs, selection's largest within-episode peak-to-trough percentage loss
  across all episodes is strictly smaller than the control's. Compare unrounded
  loss magnitudes. Report the worst terminal net EUR result separately and flag
  if it favors a different arm. Neither downside metric changes the return gate.
  If complete but the return gate fails,
  report DO_NOT_ADVANCE for **this specification**. The lower fee sensitivity
  cannot rescue it; stress reports fragility, not a second selection rule.
- One selection specification; record the control and cost sensitivities in
  the trial ledger if a run is later approved. No p-value, Deflated Sharpe,
  repeatability or project-wide verdict from this survivor-selected sample.
  Shared history, overlapping lookbacks, correlated assets and earlier work
  preclude treating the episodes, blocks or symbols as independent validation.

## Before any run

Separate owner approval is needed. Freeze this design and exact inputs before
evaluation. Check fixture coverage for cutoff/availability, rank/ties, equal
cash and costs, missing/zero-volume fail-closed handling, stable reporting
windows, and successful exclusive result creation in the actual output path
before a one-shot run. No parameter search or automatic retry. D5's ED-002
portfolio-combination dependency, the 25-symbol mandate, D4 forward collection,
the infrastructure pause and existing studies remain unchanged. No new market
requests, implementation, market test, deployment or trading under this draft.
