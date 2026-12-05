# Task card proposals (Claude, 2026-11-15). Not approved; nothing starts until the owner moves one into a queue.

Both come from the Active Backlog reconciliation of the same day (items 27 and 29). Written in the AGENTS.md task-card
form so approval is one word.

## Proposal A: single-operator continuity runbook (backlog item 27)
- Decision it serves: whether the forward test, the simulation and the alerts survive the operator being unreachable
  for a week or a month; what stops, what degrades, what keeps writing evidence, and who can act.
- Done when: one runbook lists, for each running or planned process (tracker v2 automation, CMC daily task, weekly
  status/scout tasks, market-context collector, the nine simulation accounts and their support units, the R3 watcher,
  R10 backups when resumed): what it needs from the operator (a machine awake, an approval, a credential, a manual
  fallback), what happens after 1 day / 7 days / 30 days without the operator, which alerts fire and to whom, and the
  exact command or action a second person would need and where its credentials live (named, not copied). Gaps are
  listed as gaps, not solved. Owner reads it and marks each gap accept / fix / later.
- Budget: one Claude session (reading only; the facts are in the receipts and scheduled-task definitions). No
  changes to processes, schedules or credentials.
- Stop rule: stop at the list; any fix is a separate card.
- Searches for earlier work: REMAINING_TASKS item 27 (never started), `paper_simulation_spec_20261031` section 8
  (heartbeats, backups), R2/R3 status, the tracker README (Mac and Codex app dependency), the commissioning pack.
- Failure matrix: n/a (document). Risk: LOW. Bot relation: STANDALONE.
- Owner: Claude drafts; owner decides on each gap.

## Proposal B: live market-quality guard defaults fail closed (backlog item 29)
2026-11-15T19:0xZ: specification and fail-before evidence delivered in `docs/research/eng_quote_guard_spec_20261115/`; only the implementation and review remain for approval.
- Decision it serves: whether a live order can be gated on a missing or unusable quote. Today
  `services/risk/market_quality_guard.py` 32-34 defaults to `max_spread_bps 500`, `require_bid_ask False`,
  `block_when_unknown False`, so a live intent with no quote data passes with `reason=no_quote_data`. The simulation
  avoids this through strict snapshot quotes; the live consumer does not.
- Done when: the defaults become `require_bid_ask True`, `block_when_unknown True` and a realistic spread cap, with an
  explicit opt-out key for research or paper configurations that need the old behaviour; tests fail before (a
  no-quote live intent passes) and pass after (refused with reason); existing paper/simulation tests unchanged.
- Budget: one Codex session plus independent review; or Claude on a local branch if the owner so approves.
- Stop rule: source and tests only; no live configuration changed; no activation.
- Searches for earlier work: backlog item 29 text; CP-01 (gate order); LP session 1; `tests/test_market_quality_guard*`;
  the live consumer's call site (`live_intent_consumer.py` 30, 342).
- Failure matrix: no quote; bid or ask missing; spread over cap; stale quote; paper configuration with opt-out;
  simulation profiles unaffected. Risk: HIGH-trigger (live order path) under AGENTS.md; independent review required.
- Owner: Codex (engineering) unless the owner assigns Claude.
