# ES daily-trend campaign (backlog items 1-2): evidence summary and decision brief (Claude, 2026-11-15, queue Q6)

Bot relation: BOT_PAPER (historical paper campaign records) and research. Self-checked. The decision is the owner's;
this brief only assembles what the repo records.

## What the ES campaign is
`es_daily_trend_v1` / `sma_200_trend`: a daily-candle 200-day trend rule run as a canonical paper campaign on the server
since 2026-09, under a promotion-gate policy ("slow_daily_single_symbol_v1": 45 calendar days, 60 qualified source
bars, 5 provenance-qualified round trips). Backlog items 1-2 ask to keep collecting until that gate is met and then
write a manual performance decision.

## What the evidence says (SHOWN)
- Fixed prospective trial 2026-09-13 to 10-13: **no orders, fills or positions**; paper cash unchanged at 10,000 USDT;
  endpoint report accepted with risk; "trading efficacy: INCOMPLETE because no trades occurred"; the report recommends
  closing the fixed trial as economically INCOMPLETE and not auto-extending
  (`docs/checkpoints/es_prospective_endpoint_result_2026_10_16.md` lines 5, 9-11, 67-69).
- Last strategy order on the local machine 2026-07-09 (`sma_200_trend`; three June-July exits were trailing stops);
  last runner run on the Mac stopped 2026-10-29 with 63 loops and 0 orders (exit-parity audit, section 1).
- Local evidence collector: status `idle` since 2026-10-29T14:33Z (PID 2737, not running: restart inventory 11-12).
- Server: as of 2026-10-11 two daily EMA paper collectors ran; current server state for ES is UNVERIFIED (the 11-14
  preflight read only platform/source metadata).
- Signal evidence stops 2026-10-29; whether ES should run at all "is not recorded" (bot audit session 7).
- Research results for the rule family: the BTC+ETH 28-day trend rule is the project's CANDIDATE (brief section 4) and
  is the subject of the frozen forward test starting 2026-11-16; the 200-day single-symbol ES rule is not that
  candidate and has no backtest result labelled in the brief.
- The promotion gate it waits for (5 qualified round trips) cannot be met by a rule that produced zero trades in a
  month of trial; at its signal frequency the gate is years away.

## Options (owner decides; none is recommended over another here)
A. **Retire the ES campaign**: stop collecting, record the closure with the endpoint report as the final evidence,
   retire backlog 1-2 and item 24's "retirement criteria" question for this rule. Frees the server's two collectors
   and the local evidence service; no simulation impact.
B. **Keep it running as a long-horizon observation** with no gate expectation: state that explicitly in the queue,
   with the collector restarted and monitored (today it is idle and nobody is watching it), and a review date.
C. **Fold it into the simulation's universe later**: the 200-day rule as a Group B-style account after the 26-week
   window, if the forward test of the 28-day rule passes. Needs no action now.
What would change the picture: an ES backtest with the corrected cost model (none exists in the brief), or the
server showing ES positions since 10-13 (UNVERIFIED).

## If A is chosen, the bounded closure task
Record the decision in PROJECT_STATE; stop the server collectors (server access, Codex); mark backlog 1-2 and the
Active-queue references DONE/retired with the endpoint report cited; preserve all evidence; no deletion.
