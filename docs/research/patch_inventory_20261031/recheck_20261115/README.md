# Patch inventory re-check against HEAD a167d88c6 (2026-11-15, Claude; research item 8 support, U-09)

Same read-only tool as 2026-10-31 (`../check_patch_presence.py`, line-presence of each October patch's new code in the
target commit; a fix written differently shows as "not in code", so that verdict means the patch's lines are absent,
not that the defect is unfixed). Output `inventory_a167d88c6.csv` (sha256 e8f14d594c5aa7f5…), 72 patches, run 05:1xZ.
Bot relation: BOT_RULES (source inventory). Codex verifies.

## Change since 2026-10-31 (then: 69 not in code, 3 no new code lines)
| Verdict now | Count | Patches | How they got there (SHOWN in the receipts) |
|---|---|---|---|
| in code (>= 80%) | 6 | 0006, 0010, 0020, 0021, 0023, 0067 | 0006 and 0010 reused in R1 and R4 (`paper_simulation_r1_20261103/0006.original.patch`, `paper_market_data_r4_20261103/original_0010.patch`); 0020/0021/0023 exit-event journal (Codex's own prototype line, present since October); 0067 applied for BA-44 (`paper_outcomes_0067_20261113/`) |
| partly (20-79%) | 3 | 0001 (65%), 0002 (70%), 0004 (73%) | rebased re-implementations: R1 cooldown (0001/0002) and the multi-coin runner repair (0004); the receipts say equivalent fixes with their own tests, not byte reuse |
| not in code | 60 | all others | includes patches whose defects were since fixed differently (R8, R12, R4 work) and patches never consumed |
| no new code lines | 3 | 0014, 0048, 0066 | tests only |

## The ones the registers already name as open (for the owner's U-09 decision; not a re-review of all 60)
- **0076 (replaces 0059)**: fail-closed daily-loss write in the live fill sink; BA-28 HIGH before live (a failed loss write
  counts as success today). Not in code. Live path only; irrelevant to the paper simulation.
- **0062**: kill-switch command records its changes (audit trail). Not in code. Operations hygiene, live and paper.
- **0069-0075**: live-enable restore on failure; live order boundary and consumer refusals; reconciler "not found" handling.
  Not in code; all live path; overlaps engineering item 9's spec (stuck exits) for 0071-0075.
- **0037-0045**: paper/live safety guards (no reference price, market-price safety check, unusable fees, invalid fills,
  quote-failure fills, dead-man, lost fill evidence, submit-error classes). Not in code by line; R4/R8/R12 receipts claim
  several of these behaviours were rebuilt (0038/0040/0041/0042 area). Needs Codex's per-patch disposition: "rebuilt
  (receipt)" or "still open".
- **0016-0018**: entries refused while an intent is open; exit counters recorded once. R8/R12 rebuilt the lifecycle;
  disposition needed as above.

## Not done
Per-patch judgement of the remaining 60 against the November receipts (which defects are now fixed differently) is the
work item 8 asks of Codex; this re-check supplies the current presence table and the register-cited open ones so that
judgement starts from facts. No patch was applied or proposed for bulk application.
