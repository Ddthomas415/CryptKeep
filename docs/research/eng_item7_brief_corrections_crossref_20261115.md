# Engineering item 7: the four research-brief corrections of 2026-10-30, cross-referenced to their evidence

Claude (Cowork), 2026-11-15, plan support for Codex. The corrections are Claude's own (RESEARCH_BRIEF.md line 5:
"section 4 gains rows for VOLFC-1, ATTN-1 and ENTR-CB-1, and the tracker v2 row gains a dated status update"), so this
is the author's source-to-claim map, not the independent verification item 7 requires; Codex (or a reader other than
Claude) still verifies. Every number below was re-read from the cited file on 2026-11-15; nothing was re-run.
Bot relation: STANDALONE (research records).

| # | Brief claim (section 4) | Source file and line | Re-read 2026-11-15 | Match |
|---|---|---|---|---|
| 1 | VOLFC-1: FAIL on all three registered criteria; mean weekly rank correlation 0.5217 (Chronos-2) vs 0.5123 (trailing 60-day std), needed +0.03; EWMA 0.94 ranked best at 0.5283 as an observation | `chronos_vol_forecast_20261018/RESULT.md` lines 11-13 (B1 0.5123, B2 0.5283, C 0.5217), 15-19 (delta +0.0095 needed >= 0.03; bootstrap lower bound -0.0065 needed > 0; C-B2 -0.0066 needed >= 0; "FAIL on all three criteria. Module A keeps trailing 60-day volatility"); `result.json` lines 8-9 (B2 0.52834, C 0.52175) | all three numbers and the verdict present | yes |
| 2 | ATTN-1 phase 0: BLOCKED_DATA; mapped coins cover 55.6% of the primary sample's selections (43.4% strict) against a required 70%; no pageviews requested | `attn1_phase0_20261021/README.md` lines 3-4 (result, 55.6%, 43.4%, 70%, "No pageview counts were requested"), 11 (gate a: 70%), 57-58 (lenient 43 coins / 2,180 / 55.6%; strict 30 / 1,702 / 43.4%) | all present | yes |
| 3 | ENTR-CB-1: STOP under its pre-registered rule; paired mean vs control -7.17 per $1,000 cycle, -30.00 without the largest cycle; no further variants on this archive | `coinbase_tradable_entrants_20261019/RESULTS_V1.md` line 7 (Verdict: STOP), 12 ((2) largest cycle removed, -30.00, fail), 13 ((3) paired mean on 96 jointly valued cycles, -7.17, fail), 16 ("STOP applies because (3) fails ((2) also fails) ... no further variants"), 18 (sensitivity: -7.62) | all present; the brief omits the -7.62 sensitivity and the 96-cycle count (neither changes the verdict) | yes |
| 4 | Tracker v2 update: 2026-10-18 decision reconstructed and recorded 168.87 h late (2026-10-26 00:52 UTC); 2026-10-25 on time (0.87 h); marks to 2026-10-25: rule $985.38, hold BTC $970.83, 25/25/50 $982.95, cash $1,000; one week, no conclusion | `paper_btc_eth_trend_v2_20261012/state/decisions.jsonl` (account rule: 2026-10-18 lag 168.87 reconstructed true, recorded 2026-10-26T00:52:26+00:00; 2026-10-25 lag 0.87 reconstructed false); `state/marks.jsonl` last rows (rule 985.377232, rule_band10 985.377232, hold_btc 970.834486, mix_25_25_50 982.953517, cash 1000.0); `state/state.json` last_completed_day 2026-10-25 | all present; the brief omits rule_band10 (equal to rule at that date) | yes |

Not changed since 2026-10-30: the four source files' content for these claims (the tracker state files are unchanged
since 2026-10-26T00:52Z; the three study folders have no later edits per their READMEs). The brief's line 5 note that
"no existing text was removed or reworded" was not re-verified here (it needs the pre-correction brief; Codex has the
git history: the brief's commit before 2026-10-30).

What Codex's verification still needs to do that this map cannot: confirm independence (a reader other than the author),
diff the brief against its pre-2026-10-30 version for the "nothing removed" claim, and decide whether the two omissions
noted above (the -7.62 sensitivity; rule_band10) should be added as dated addenda.
