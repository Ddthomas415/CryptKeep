# H7: what the records show about the omissions, comparable cases, and the cost table (2026-12-06)

Lead AI (research). Desk work on session records, the paper and the scout reports; nothing run; no market data.
Labels: SHOWN (in a record or source), INFERRED, UNVERIFIED. Records used:
- `h7_fetch_records_20261206.json` (this folder): verbatim call and result of both fetches of the JFQA PDF, excerpted
  from the session record file (that file's SHA-256 at excerpt time is inside the JSON). Earlier turns of this
  session exist only as the conversation history (tool calls and replies, not tool results); turn numbers below
  refer to it.
- The paper: jfqa.org PDF, SHA-256 f7461214a6b8e1dde093740f598caf088f7c9f4facf515b78478f1c829bf3f7d.

## 1. What was accessible and inspected before the first H7 assessment (03:35-03:37Z)
- SHOWN: one fetch. The fetch tool converted the PDF and a summarising step answered my prompt over characters 0 to
  100,000 of 163,626; the result ended "Next offset: 100000". I saw only that answer, never the paper's text.
- My prompt asked for leg returns, the spread, size results, decay and costs. It did not ask for leg alphas,
  sub-periods, the return-only variant or turnover.
- INFERRED (position of each table in a whitespace-collapsed text of the same PDF, 162,379 characters, close to
  the tool's 163,626): Table 3 (about character 80,000) and Table 9 (about 91,600) lay inside the part processed;
  Internet Appendix B (about 128,000), the cost section IE1 (about 148,000) and the sample split IE3 (about
  156,500) lay outside it.
- So: the leg alphas (Table 3) were in text the tool processed but were not in the answer I received; the appendix
  findings were never retrieved. No finding was retrieved by me and then left out. The answer did say the cost
  appendix was "not included in the page", which matched the truncation, and I did not read on.

## 2. What shaped the exclusions
Documented:
- The tool's instruction: read on with the offset if the result lacks what the task needs; otherwise say that only
  part of the page was read. Costs were part of my prompt and were missing; I did not read on.
- My reply (03:37Z) said "I read it directly" and the addendum called it a "primary read". Both overstate what
  happened (a summarised 61% of the text). The reply did say the cost appendix was unread.
- My stated selection criteria in the first opportunity ranking (conversation turn 1433, 02:32Z) were evidence grade,
  long-only capture, effect size against cost, data feasibility, distinctness and design status. No criterion asked
  for risk (drawdown, Sharpe), factor-adjusted returns, sub-period stability or raw-versus-abnormal returns.
- The owner's correction at turn 1436 named the pattern ("extracting favorable headline statistics without examining
  the complete economic result"). Nothing in the records shows that correction turned into a check before the next
  assessments; the same pattern recurred within about an hour (section 4).
Not documented (retrospective only): why I did not read on. The same turn also built the 44-lead holdings trace,
and breadth may have taken priority; the records do not establish this.

## 3. Why outside intervention was needed
Documented: no step in my process required reading a source's tables in full, or checking legs, alphas, sub-periods
and costs, before characterising a result. The truncation notice was the only signal, and it was not acted on.
The appendix was examined only after the owner cited its pages.

## 4. Comparable omissions in other assessments this session
| Assessment | What was omitted or misread | Source actually used | Record |
| --- | --- | --- | --- |
| Staking carry, ranked 1st | 93.013% drawdown, Sharpe 0.283 | Scout summary only (it gave returns, not risk) | Turn 1433 tool calls read scout reports only; corrected after turn 1436 |
| Fičura momentum, ranked 3rd | "52-week high" (the paper's k = 1 week); "long-only described as feasible", while the scout text says the author calls long-only for large coins not reliable | Scout summary, merged in one row with the adjacent Jia (52-week) lead | Turn 1433 row 3 vs lead 2026-10-29_T04#4 text |
| Carry trade | In-sample, gross of fees and margin | Scout summary | Turn 1433; corrected after turn 1436 |
| Stablecoin issuance | Abnormal returns read as gross trading returns; issuer differences | Scout summary, which itself warned the mean benchmark "can manufacture drift" | NOTE.md (03:31Z); corrected in the addendum |
| Hack exit | Difference of two cumulative estimates presented as avoided loss; weighting; applicability | Summarised fetches of SR1153 | Reply 03:31Z; corrected in the addendum |
| H7 | Leg alphas, sub-periods, cost appendix | One summarised, truncated fetch | Section 1 |
Common features (SHOWN in these records): the assessment rested on a secondary text (the scout's summary or a
summarised fetch) that answered only the questions asked; the questions asked for headline returns and effect size;
and each result was reported more strongly than that text supported.

## 5. The cost table: the authors' orientation matters (revises section 3 of H7_MFD_20261206.md)
My earlier statement that Table IE1 is "not reproducible from IF.1 under either sign" assumed costs shrink the
spread with the long leg in Low. It is incomplete. INFERRED fit to the printed numbers:
- Suppose the implementation is the printed IF.1, with the "long" leg = High and the "short" leg = Low (the text
  describes buying high-MFD and shorting low-MFD coins, which matches the reported High minus Low). Then the net
  spread is the gross spread minus tc_l x turnover(High) plus tc_s x turnover(Low).
- With weekly turnovers (sum of absolute weight changes) of about 1.21 for High and 1.26 for Low (value-weighted),
  this reproduces all three value-weighted figures: fitted -1.8792, -1.8737, -1.8682 against printed -1.879, -1.874, -1.868.
  Equal-weighted, turnovers of about 1.00 (High) and 1.10 (Low) give fitted -1.0848, -1.0753, -1.0658 against
  printed -1.085, -1.075, -1.066.
- Two unknowns fitted by least squares to three points per weighting; every residual is under 0.001. This supports, but does not
  prove, that the costs were implemented as printed: the Low leg's costs added to the spread rather than deducted.
- If those turnovers are right, a correctly costed long-Low, short-High spread at the paper's 30/40 bps would be
  about 2.022 - (0.30 x 1.26 + 0.40 x 1.21) = 1.16% a week value-weighted before factor adjustment, 0.66% at
  50/60 bps; equal-weighted about 0.49% and 0.07%.
  At CryptKeep's 0.55% per side, the long leg alone would pay about 0.69% a week (1.26 x 0.55%) against a
  full-sample excess return of 1.456%, a 2022-24 excess return of 0.136% and a three-factor alpha of 0.395%.
  These are estimates conditional on an inferred turnover, not tested results, and they do not show that
  long-only use is unprofitable; turnover in a CryptKeep variant would also differ (rebalancing rules, bands).
- Still unresolved: the authors' turnover figures, their leg orientation in code and whether costs enter as
  printed. Settling it needs their code or a reply from them.

## 6. H7 status
OPEN. Both applications stay untested: return generation (holding low-disagreement coins) and loss avoidance
(excluding high-disagreement coins). Statistically insignificant long-leg returns are not evidence of no
profitability. The cost question bears on both and remains unresolved.
