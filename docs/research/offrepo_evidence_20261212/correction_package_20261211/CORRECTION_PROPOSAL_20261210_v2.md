# Consolidated correction proposal, v2 (2026-12-10)

v2 incorporates the owner's amendments of 2026-12-10 to A2, A3, B4, B7 and C3, and adds the negative-findings safeguard. v1 is kept unchanged as `CORRECTION_PROPOSAL_20261210.md`. Status: for independent verification. Nothing applied.

## Amended items (these replace the v1 rows of the same ID; all other v1 rows stand as written below)

**A1 safeguard, no new rule.** Deleting AGENTS.md:30 leaves in force:
- "Result status is not rejection" (AGENTS.md:58–64);
- the evidence-labelling rules;
- the owner's standing instruction "never make results look better than they are" (owner, 2026-12-04, recorded in memory).

A negative result stays a valid result under its tested conditions. The restored objective is a direction, not a required outcome.

**A2 (AGENTS.md:172–174).**
- Current: "If your queue is empty, or every remaining approved item waits on an owner decision, stop and ask. Do not start new work, and do not use the selection loop or the production baseline to create work. …"
- Proposed first sentence: "If your queue is empty, or every remaining approved item is blocked: research development (reading existing records, analysis that writes nothing to the repository, hypotheses, designs and outside desk research, presented in conversation) continues without approval; execution (repository or work-log writes, experiment runs, data collection, downloads, spending, Git, scheduled-task, server or account changes) needs the owner's explicit authorization."
- Keep "do not use the selection loop or the production baseline to create work" and the rest of the text.
- Authority: owner 2026-12-05: "independent thinking, external research, hypotheses and research designs can be developed and presented directly in conversation without asking; repository modifications, work-log entries, experiment runs, data collection, spending and Git operations need his explicit authorization" (memory, preferences); owner decision 2026-12-04 on blocked items (AGENTS.md:166–168).
- This draws the line between development and execution. It adds no new category.

**A3 (AGENTS.md:207).**
- Current: "**No reopening.** A closed item is reopened only with a one-line statement of the new evidence."
- Proposed: "**Closed items.** A registered verdict stands as recorded. Reviewing a completed experiment's method, data, statistics or interpretation needs no reopening: record the review as a dated note next to the original. Running a closed experiment again needs a one-line statement of the new evidence or method issue, and run authorization as for any experiment."
- Authority: owner clarification 2026-11-29 (work-log entry 2026-11-29T23:58:22Z): historical conclusions stay open to methodological review, and restrictions on reopening "must not be used to avoid legitimate scrutiny"; "Only new execution or scope expansion needs separate authorization."

**B4 (PROJECT_STATE.md:2240).**
- Current: "CTREND-OOS on hold."
- Proposed: "CTREND-OOS: not run. D5 bounds the first exploratory screen only (owner, 2026-12-10: D5's first-screen restriction does not extend to standalone research). CTREND-OOS is standalone research. Its registered design needs at least 50 eligible coins, so it uses research inputs beyond the 25 symbols; that does not change the tradable mandate. Running it needs run authorization as for any experiment. The 2026-10-28 wording 'parked by the operator's 25-symbol choice' was an AI inference."
- Authority: owner D5 record (work log 60298); owner clarification 2026-12-10 (this chat). The 50-coin requirement is the engineering Lead AI's finding (my turn 1055).
- Same correction for my 12-02 recording (work log 60312) in D1 of this proposal.

**B7 (PROJECT_STATE.md:2154–2156, fix 3). Reconciliation, not just a flag.**
| Part | Record |
|---|---|
| Original scope | "fix 3: funding rows keep no exchange timestamp or source field" (`docs/checkpoints/claude_cowork_direction_20261028.md:25`, from `CODEX_HANDOFF_FIXES.md` addendum 2); queued for owner approval of code changes with fixes 1, 2 and 4 (same note, item 2). |
| Owner approvals found | 2026-10-29: "retaining unknown-interval raw observations outside normalized scoring/annualization" (work log 54650). PROJECT_STATE calls the whole item "Previously approved work". A single approval record for all of fix 3 was not located (searched the direction note, PROJECT_STATE and the work log, "fix 3" and "fixes 1-4"). |
| Delivered | OKX funding source contract (`okx_funding_contract_20261029.md`); archive views (`funding_archive_views_20261029.md`); context qualification (`funding_context_qualification_20261029.md`); cadence monitor (`okx_funding_cadence_20261029.md`); synthetic raw-observation store with 35 tests (54650–54652). In the live collector: the `raw_funding_observations` table holds 2,189 rows from 2026-10-29T19:49Z to 11-15, with payload, source and exchange times. The legacy `funding_snapshots` table stops 2026-10-29T14:34Z. |
| Outstanding (the docs' own words) | "source/native/effective-interval semantics and validated normalization, legacy collector and context-replay/model qualification, and any authorized raw-mode schema/capture/runtime proof" (`funding_archive_views_20261029.md:82–84`); "evidenced positive native/effective-interval/cash/crowding contract, collector/raw-mode operational authorization and runtime proof" (`funding_context_qualification_20261029.md:89–90`). |
| Suspension | Parked 2026-10-30 by the research Lead AI under a general approval (direction note line 82). No owner decision to park located. Conflicts with "No silent abandonment" (AGENTS.md:190–193). |
| Research consequence | OKX funding captured after 10-29 14:34Z exists only as raw observations, and by design these are "ineligible for normalized/annualized output until a separate formula contract exists" (54651). So the OKX funding series usable for research ends 2026-10-29. The collector stop on 11-15 ended raw capture as well. Funding research done since (E7, the 12-10 carry check) used the Binance archive instead. |
| Proposed PROJECT_STATE text | "Fix 3 (funding-rate provenance): partly delivered 10-29 (contract, views, qualification, raw store; raw capture live 10-29 to 11-15). Remaining: interval semantics and normalization contract; legacy collector and replay qualification; runtime proof. Parked 10-30 by the research Lead AI without an owner decision. Owner to choose: resume, close, or keep parked." |

**C3 (machine-readable corrections, originals preserved).**
- **New, separate index file** proposed: `research/verdict_corrections.csv`. Original files stay byte-unchanged. Columns:
  - `source_id` (the key already used in `result_labels.csv` and `trial_inventory.csv`);
  - `artifact`;
  - `original_verdict` (verbatim);
  - `original_record`;
  - `corrected_reading`;
  - `status_class` (the AGENTS.md:58–64 classes: untested hypothesis / invalid experiment / failed acceptance criterion / rejected under tested conditions / inconclusive);
  - `correction_record` (file and line, or a work-log stamp);
  - `correction_date`;
  - `corrected_by_role`;
  - `independently_checked` (yes/no plus record).
- **Initial rows** come only from corrections already recorded: `edge_map_20261013.md` corrections of 11-30 (funding extremes, es_daily_trend_v1, E9, carry scope, Monday) and 12-05 (reversal, top-10, hybrid, dynamic, E9 exposure, stress scope); plus the 448-search miscitation (C1) once its addendum exists.
- **Discoverability, both agents:** one pointer line in PROJECT_STATE (read at every session start under POP); a pointer in the READMEs of `result_labels_20261031`, `trial_ledger_reconciliation_20261015` and the edge map; and the same `source_id` keys, so scripts can join corrections to the original tables.
- No rulebook change.

---

# v1 text (unchanged, for reference)

# Consolidated correction proposal (2026-12-10)

Prepared by the Lead AI (research) for owner decision. Nothing here has been applied. No memory, repository or rulebook change is authorized by this document.

**Principles:**
- Work log and research reports stay append-only. They get dated notes, never edits.
- Superseded decisions are relabelled as historical, not deleted.
- No new restriction or rule is added. Proposed replacements remove or narrow wording; they add nothing new to obey.
- Every replacement names the owner record it relies on. Where none exists, it says so.

## A. Rulebook (AGENTS.md, the shared rulebook)
| # | Location | Exact current wording | Proposed | Owner authority | Research decisions affected |
|---|---|---|---|---|---|
| A1 | AGENTS.md:30 | "\"No viable system yet\" is an acceptable answer." | **Delete the line.** Lines 28–29 ("Build and validate the best risk-controlled multi-symbol trading system the evidence supports, and run it with real money only if it is worth running at the owner's capital and costs.") and the mission at line 34 stay. | Owner's original text: "Build a genuinely profitable system" (quoted at research document rev129:612); owner mission, AGENTS.md:34 ("sustainable net profitability through genuine, repeatable economic advantages"). The deleted clause came from my draft (`claude_cowork_pop_mandate_20261030.md:42`), installed under a general approval (work log 55064). | Closures framed as "no edge established" (L-17, U2-3) |
| A2 | AGENTS.md:172–174 | "If your queue is empty, or every remaining approved item waits on an owner decision, stop and ask. Do not start new work, and do not use the selection loop or the production baseline to create work. After an item is accepted, take the next queue item; do not expand into further hardening or cleanup." | Replace the first sentence with: "If your queue is empty, or every remaining approved item is blocked, follow the blocked-item rule above and 'No unjustified refusal' below; raise any new direction as a one-line proposal." Keep the rest. | Owner decision 2026-12-04 (AGENTS.md:166–168, blocked items); owner rule 2026-12-05 (AGENTS.md:195–206). "Stop and ask" wording predates me (commit b9470dbf9, 2026-03-27); my POP draft changed it (020beb69f). | Stalls and "waiting on owner" framing (Dec 9 bottleneck attribution, retracted) |
| A3 | AGENTS.md:207 | "**No reopening.** A closed item is reopened only with a one-line statement of the new evidence." | "…only with a one-line statement of the new evidence or of the methodological issue." | Owner clarification 2026-11-29 (work-log entry 2026-11-29T23:58:22Z, about lines 59872–59878): historical conclusions stay open to methodological review; restrictions on reopening "must not be used to avoid legitimate scrutiny". | Edge-map family dispositions, E9, result labels |

## B. Project state (docs/PROJECT_STATE.md); dated status corrections, not deletions
| # | Location | Exact current wording | Proposed | Authority / evidence | Affected |
|---|---|---|---|---|---|
| B1 | :2156 | "300-second collector keeps running." | "300-second collector: stopped about 2026-11-15T17:06Z (last database row; cause not recorded); not running; any restart needs owner approval." | Facts: `.cbp_state/data/crypto_edge_research.sqlite`, health file ts 2026-11-15T17:11:46Z (Ledger U6-3) | Data-availability claims; continuity planning |
| B2 | :109 | "- Recurring: tracker v2/v1 fallback, CMC daily log, weekly POP/status/scout and existing market-context collector." | "- Recurring: tracker v2 (halted 2026-12-07 on the Oct 18 anomaly); weekly status. Paused 2026-11-26 by the research Lead AI without an explicit owner 'go': v1 paper test, CMC daily log, scout. Market-context collector stopped about 2026-11-15." | `list_triggers`; chat turns 793, 797, 806, 807; work log 59327 (Ledger U2-1) | Scheduled-task status shown to the owner |
| B3 | :2186 (U-12), :2187 (U-13), :2195 (U-21) | "Held by the former research AI's 2026-10-28 direction note…" / "Held 2026-10-28…" | Replace "Held…" with: "Hold proposed by the research Lead AI on 2026-10-28; no owner decision; not in force. Next step unchanged." | No owner record located (R1, turn 1495); owner rule 2026-12-09 (AI-originated restrictions are not owner decisions) | Unlock avoidance, fresh-listing avoidance, E11 allocation |
| B4 | :2240 | "CTREND-OOS on hold." | "CTREND-OOS: not run. Blocker: its phase-0 gate needs at least 50 eligible coins, so it cannot run inside the 25-symbol first screen (D5); wider research inputs need a hypothesis-specific owner approval (D5). The 2026-10-28 wording 'parked by the operator's 25-symbol choice' was an AI inference." | Owner D5 "proceed" (work log 60298: "Wider research inputs are not approved; reconsider them only if a specific hypothesis needs them"); engineering Lead AI's 50-coin finding (my turn 1055) | Cross-sectional ML trend (with Cakici et al. evidence, Ledger U4) |
| B5 | :2160 | "- New strategy families outside the 25-symbol work, ML and sentiment research." | "- (Historical) Parked 2026-10-30 by the research Lead AI's operating-procedure draft under a general approval; superseded by the owner's 2026-12-04/05 initiative rules; not an active restriction." | Owner rules 2026-12-04/05 (AGENTS.md:195–212) | ML, sentiment and new families |
| B6 | :2113 | "…ON HOLD 2026-12-04T17:10Z … revisit only after its result…" | Append: "Hold condition met 2026-12-05T01:09:19Z (EUR screen DO_NOT_ADVANCE, work log 60638); returned for owner decision." | Its own condition | USD residual momentum |
| B7 | :2154–2156 (fix 3) | "Previously approved work, parked by the former research AI on 2026-10-30 … owner to confirm or move back." | No wording change beyond B1. Flag: parking an approved item without owner approval conflicts with "No silent abandonment" (AGENTS.md:190–193). | AGENTS.md:190–193 | Funding/basis data |

## C. Research documents; dated addenda only
| # | Document | Current wording | Proposed addendum | Authority |
|---|---|---|---|---|
| C1 | `edge_map_20261013.md:18` | "Altcoin event rules (Oct 8-9, 448 settings) \| No rule survived corrected rerun \| `altcoins_corrected_rerun_20261009.md`" | "Correction (date): the cited file does not cover the 448-setting search. Evidence: `strategy_search_20261009/search.json`; `corrected_research_decision_20261009.md:18–20`. Volume breakouts are INCONCLUSIVE (intervals include zero); continuous-account test segment trailed BTC (+7.8% vs +29.0%)." | MULTI_SYMBOL_MANDATE.md (owner, 2026-10-15): scope every negative finding |
| C2 | `edge_map_20261013.md:70` | "**Not worth more effort now:** more altcoin pump, dip, breakout or momentum variants…" | "Note (date): this line was the research AI's recommendation of 2026-10-13, not an owner decision, and is not an active restriction." | MULTI_SYMBOL_MANDATE; owner rule 2026-12-09 |
| C3 | `result_labels_20261031/README.md` (CSV unchanged) | — | Pointer list: rows ALT_EVENT_SEARCH, TOP10, HYBRID, REVERSAL_DIAGNOSTIC, FUNDING_SIGNALS, MONDAY_DIAGNOSTIC, ES_V1_PAPER, E9 and CARRY_FEASIBILITY carry verdicts later qualified in `edge_map_20261013.md` corrections of 2026-11-30 and 2026-12-05 | Owner result-status rule (AGENTS, 2026-11-29) |
| C4 | `trial_ledger_reconciliation_20261015/README.md` | `trial_inventory.csv:2` same wording as C1 | Same pointer as C1 | Same |
| C5 | `distress_1_20261205/DRAFT_r3_CHANGES.md:19` | "…Excluded only with a dated public notice on file; none is on file now…" | "Note (date): dated notices exist in `research_scout/reports/2026-10-21_1544Z_T10.md` #5, `2026-10-25_2343Z_T10.md` #1, `2026-11-02_1143Z_T10.md` #3 (13 coins; BADGER and STORJ with complete windows in the archive)." | Facts (Ledger U4) |
| C6 | `price_factors_inventory_20261108/README.md` §3 | "Do not add new market factors yet…" | "Note (date): this advice was a proposal with no owner decision; it is not an active restriction (owner rule 2026-12-09)." | Owner rule 2026-12-09 |

## D. Work log (append one correction entry; no edits)
- **D1:** line 60312 ("no broader universe, prospective observation, screening, backtesting, trading or portfolio work ahead of ED-002") overstated D5. D5 as recorded (60298) keeps the first screen within the 25 symbols and makes portfolio combination wait for ED-002.
- **D2:** the D4 "collection stays off" lines (60283, 60293, 60301, 60312) reflect the owner's Dec 2 position (chat turn 1050). D4 was never decided explicitly. No change proposed beyond saying this.
- **D3:** the 11-30 and 12-07 weekly-status entries described my 11-26 pause as unexplained "stoppages". The correction entry states the cause (work log 59327).

## E. Memory (`/areas/cryptkeep.md`); relabel as historical, keep the lines
| # | Exact current wording | Proposed | Authority |
|---|---|---|---|
| E1 | description: "CryptKeep automated crypto trading system — substrate hardening toward live-trading launch" | "CryptKeep multi-symbol opportunity-discovery and trading system — research toward sustainable net profitability" | Owner, Dec 2026 mission line (same file) and AGENTS.md:34 |
| E2 | "[stated] Nov 2026: complete the existing v3.3 BTC+ETH forward test under its established conditions before introducing new research initiatives; put a proposed re-audit of all past experiments on hold until after it…" | Prefix "(historical, Nov 2026)"; add "later owner approvals (Dec 4–10) started new research; the re-audit hold is recorded at work log 59868" | Owner approvals: A0/B0, PAYOFF-0, PAYOFF-ATTRIBUTION-1 (this chat) |
| E3 | "[stated] REMAINING_TASKS.md is the authoritative cross-session source of truth" | "(historical, before 2026-10-30) …; since POP, PROJECT_STATE.md is the single source of truth" | Work log 55072 |
| E4 | "[stated] Maker-vs-taker execution cost research deferred to backlog" | "(historical) … ; E1 approved and frozen 2026-12-01" | Work log 60139, 60198 |
| E5 | Sep 2026 MCB-1 direction line, and the line requiring the exit comparison to be closed "before MCB-1 proceeds" | "(historical, Sep 2026)"; MCB-1 not revived as scoped (owner, 2026-12-02) | Memory line "2026-12-02 … MCB-1 not to be revived as scoped" |
| E6 | "[stated] OKX is the validated data source for derivative signals; Binance derivatives are externally blocked" | "(historical) …; Binance public futures archives inventoried 2026-12-05" | `derivatives_data_note_20261205` |
| E7 | "Agreed sequencing: archive-first backtesting → funding_extreme wiring → …" and the early-audit framing "profit-measurement machine" | "(historical, Jul–Sep 2026)" | — |
Preferences (`/preferences.md`): no change proposed. The tension between "one-line proposals only" and "substantive research development" is resolved by the existing distinction: proposals in conversation are free; changes to agreed plans need approval.

## F. Operational (decision only; listed for completeness)
- **F1:** reactivating the v1 paper test, the CMC log and the scout (paused by me, Ledger U2-1) is the owner's call.
- **F2:** restarting the Mac collector is the owner's call.
- No change is proposed here.


---

# Final qualifications (v2.1, 2026-12-11). These amend the v2 items named; everything else stands.

**A2 (final).** Proposed first sentence of AGENTS.md:172:
> "If your queue is empty, or every remaining approved item is blocked: research development continues without approval — reading existing records, analysis that writes nothing to the repository, hypotheses, designs, and desk research in public sources (papers, documentation, public web pages read in place). Execution needs the owner's explicit authorization — repository or work-log writes, experiment runs, data collection, dataset acquisition (bulk or API downloads of market or other data, paid data, or any file saved into the project or its archives), spending, Git, scheduled-task, server or account changes."

Consistency edits in the surrounding rules, so they do not contradict it (minimal wording):
| Location | Exact current wording | Proposed |
|---|---|---|
| AGENTS.md:167 | "…and record the switch in the work log (owner decision 2026-12-04); never start unapproved work." | "…; never start unapproved execution (as defined under the empty-queue rule); research development needs no approval." |
| AGENTS.md:209 | "**Initiative.** Agents should discover, investigate within approved tasks, challenge assumptions and recommend new directions." | "**Initiative.** Agents should discover, investigate (research development needs no approval; execution does), challenge assumptions and recommend new directions." |
| AGENTS.md:169–170 | "use its selection step only to propose new items, never to start them" | No change: it concerns starting queue items (execution), which is consistent. |
Authority: owner 2026-12-05 (development in conversation without asking; repository, work log, runs, collection, spending and Git need authorization); owner 2026-12-11 (public-source desk research is distinct from dataset acquisition).

**B7 (final): what the raw funding observations can and cannot be used for.** 2,189 rows, 2026-10-29T19:49Z to 11-15, with payload, source and exchange times.
- **Usable now, no formula contract needed:** descriptive research on the values as the exchange reported them. Examples: observed settlement intervals and cadence; how reported current and next rates relate; data-quality and gap studies; cross-checks against the Binance funding archive for the same dates; event timing.
- **Not usable yet:** normalized or annualized funding (for example a carry yield per year). By the approved design, these outputs wait for the interval and normalization contract (work log 54650–54652).
- The rows are not invalid. They are research data with one stated restriction on the kind of output.

**C3 (final): verification status and provenance in `research/verdict_corrections.csv`.** Added columns:
- `proposed_by_role`;
- `owner_record` (approval reference, or "none");
- `verification_status` (UNVERIFIED / SELF_CHECKED / INDEPENDENTLY_VERIFIED / VERIFICATION_FAILED);
- `verifier_role`;
- `verification_record`;
- `verification_date`.

Rows are append-only. A changed reading is a new row with `supersedes_row`, never an edit, so earlier corrections and their verification history stay readable. Original verdict files remain byte-unchanged.

**D2 (final): asynchronous observation versus executable crossing.** The snapshots carry no exchange timestamps, and the two requests in a cycle are seconds apart.
- Every Coinbase/Kraken price difference is reported as an **asynchronous observed difference**.
- A **candidate crossing** is one present in two consecutive cycles and larger than both venues' taker fees plus a stated transfer or inventory cost.
- Even a candidate crossing is **not shown to be executable**. That would need synchronized quotes with depth on both venues, plus fills.
- Results describe how prices form. The account does not trade on Kraken.

**D3 (final): costs and outcomes of an entry delay after OI-based deleveraging.** For each event, compare immediate entry with delayed entry under a rule frozen in advance. The rule includes an abandonment condition: no entry if price moves beyond a stated level or the window expires. Report separately:
- (a) price improvement when the delayed entry executes;
- (b) **missed gains**: the return forgone when the delayed entry is abandoned or fills higher;
- (c) the **non-execution rate**;
- (d) **incremental costs**: any extra fees from order type (maker versus taker), cancels or partial fills, and idle-capital time;
- (e) the net difference including abandoned events, so skipped entries are not dropped from the comparison.
Matched non-event controls as in v2. BTC only. No liquidation claim.
