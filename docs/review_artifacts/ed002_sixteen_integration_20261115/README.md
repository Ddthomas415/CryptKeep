# ED-002 sixteen-account synthetic integration

Bot relation: BOT_RULES; runtime configuration not checked.

Status: ACCEPTED_WITH_RISK - separate Nash2026-11-15T00:39:34Z source/synthetic gate; study not activated.
Engineering queue5; owner: "approve carry out the next recommended steps".
This artifact is evidence for the existing queue, not a new tracker or queue.

## Usable source path

- `services/backtest/dual_exit_comparison.py::simulate_dual_exit_comparison` runs the six adopted configurations
  under S/R-H1D in twelve separate shared-cash wallets, plus cash, BTC hold, declared BTC/ETH/cash fixed-unit mix
  and the unchanged incumbent signal rule. Exact25 caller symbols,1000 per alternative,50/90bps costs and25bps
  adverse adjustment. They are alternatives, not32000 of invested capital or independent samples.
- Existing seven-arm runner/reporter, frozen presets and per-policy adapter API are preserved. New comparison
  explicitly opts into the same settlement engine's guarded model-fill context. The ledger alone cannot prove
  a policy asked for its targets: carry replays every arm's complete source-policy history and compares exact
  saved state before replaying the extended prefix. Direct resume of the guarded ledger is intentionally refused.
- This replay is integrity checking, not an efficient182-day deployment claim. Long-horizon runtime and durable
  serialization remain UNVERIFIED. No new market-data run is performed here.
- `services/backtest/dual_exit_report.py::build_dual_exit_report` consumes the two cost journals; it reuses existing
  settlement/contribution/period checks and withholds a combined headline if any arm/cost/period is incomplete.
  Fractions retain exact money/quantity accounting. Overhead20/month is separate per alternative, not deducted
  from model wallets or multiplied into a supposed combined portfolio cost.

## Event interface and limits

`event_evidence` has exactly `identities`, `announcements`, `coverage`. Identities map every study symbol to
unique exact `asset_id`/`product_id`. Announcement rows include symbol, both identities, received_at_ms,
optional announced_at_ms, effective_at_ms (nullable), restriction, https source, sha256 and official=True.
Coverage rows assert all25 identities covered at one exact `at_ms`, received_at_ms=at_ms, complete=True,
symbols and the same source-declaration fields. The interface rejects unknown coverage rather than interpreting
no rows as no news. It is a deliberately explicit caller-supplied receipt contract, NOT an authenticated archive
or evidence that any real provider supplies complete/exactly timed coverage. A receipt hash alone proves neither.

The caller also supplies dated execution rules with explicit Boolean market_buy_allowed/market_sell_allowed,
in addition to legacy eligibility and precision. SignalT permission and the model's E=T+1hour permission are
separate and BOTH clocks must permit each actual side. Forbidden increases are excluded BEFORE joint cost
sizing, so they cannot create phantom resizing costs in other holdings. Announcements received byT block
entries and request a held exit atE only before the declared cutoff.
A notice first received betweenT/E can block a pending buy atE; it does not create a hindsight exit atT.
Disallowed sells abort the batch atomically. Missing execution opens/mandatory marks/exit evidence remain
INCOMPLETE with diagnostic holdings/last recorded valid equity; no zero recovery or invented limit fill.
An event liquidation invalidates BTC hold/the fixed-unit mix even if its diagnostic settlement succeeds.

All source fields (including official=True) are caller declarations. Real identity, complete official-source
coverage, metadata validity, current cost/host/monitoring feasibility and runtime remain unverified prerequisites
before any freeze. No new feed, schedule, collector, server, deployment or provider access is created here.

## Reporting semantics

Opening-gap P&L uses the units held BEFORE the batch; open-to-close P&L uses units AFTER the batch. Their sum
less exact fees/slippage/rounding must equal per-symbol and account P&L. Log-price segments separately classify
held/flat gaps and intrabar moves; flat rises/falls are descriptive missed moves, not earned cash, causal
avoidance, predictive skill or an executable alternative strategy. Missing flat marks break the log chain;
required held marks fail. Full-flat exits followed by actual modeled re-entry get dated price changes; never
re-entered cycles remain censored. Same-fill gross cost addback is NOT a zero-cost strategy rerun.
Whole/half periods use carry, not fresh accounts. There is no ranking, DSR, confidence, promotion or income claim.

## Verification boundary

Tests introduced before source failed collection because the new integration API did not exist. This is new-API
absence evidence, NOT evidence that legacy behavior failed every matrix row. The task-card M1-M12 matrix must
be recorded individually before independent review. No current full-suite/host/market proof follows from it.
The pre-change ledger is preserved under `before/`; the earlier accepted core manifest remains historical and
is not silently resealed when the explicitly opt-in ledger interface is extended here.
`SELF_CHECK.md` records every matrix row,308 consolidated passes and eight final correction checks, with exact
version-reuse limitations. `SOURCE_MANIFEST.json` binds21 files and the original ledger copy. O174/O175 records
the author-detected interface and phase-summary defects; they were corrected before first review, not hidden.
`INITIAL_REVIEW.md` records that Nash verified37tests/21pins yet found O176/O177; acceptance was withheld.
Initial reviewed sources/manifest are preserved under `initial_review/`. Corrected source needs fresh matrix
verification, new pins and changed-lines review; the initial green counts do not certify these corrections.
Correction2026-11-15T00:36:23Z: BOTH original counterexamples failed in author regressions before correction.
Corrected full matrix/legacy slice312passed161.43s (39new+273existing), not full suite. Current21pin revision2
manifest73780863...03c06 supersedes initialf32de327...70e1c; only ledger/comparison/new-test pins changed.
Changed-lines independent review remains pending; initial37passes are historical, not acceptance.
Closeout2026-11-15T00:39:34Z: separate review accepted corrected source WITH_RISK after both original probes,
atomic denied-sell proof,4focused independent passes4.19s and all21pins/3changed verification. See
`INDEPENDENT_REVIEW.md`. Earlier pending/blocked statements above are dated history, not current source status.
Author312/full slice is self-checked; reviewer reused37initial cases plus4correction cases, not an independent
312-run. Whole study still INCOMPLETE. No profitability, current-runtime or operational readiness established.

What do I know that could change the owner's decision that I have not yet said?
This can finish a synthetic comparison/report path, but cannot make the study ready without real point-in-time
identity/status/announcement coverage. That feasibility gap is distinct from code completion and R10 remains STOPPED.
