# Negative readings in the October scout triage: affected decisions and recovered hypotheses (2026-12-06)

Lead AI (research). Desk work on saved records and public sources; nothing run, no frozen study changed.
Labels: SHOWN (read in the cited file or source), INFERRED, UNVERIFIED. "rev129" =
`docs/research/claude_research_document_20261020/research_document_rev129.md` (this agent's own October triage).
Lead keys are those of `docs/research/scout_lead_classification_20261206/`.

## 1. Where the October triage turned leads into "notes"

| Lead (key) | Earlier treatment (SHOWN) | Decision affected | Status now |
| --- | --- | --- | --- |
| NY Fed SR1153, DeFi hacks (2026-10-26_T11#1) | rev129:452 "Notes (44) ... Most are nulls or context ... none of which the BTC/ETH paper trackers hold". The paper is named nowhere in rev129. The report's own next step was a pre-registered defensive exit test. | U-33 (PROJECT_STATE:2202, hack-event screen, "low power", Not answered) never received this evidence. | Recovered as H1. |
| Garcia Seuma Part II (2026-10-26_T11#5) | rev129:452 notes; Part I (2026-10-21_T11#9) at rev129:285 as "a prior against crash overlays". | Crash-overlay work: the only test (E7) used funding as a predictor; its 2026-12-05 correction says it did not test other policies. | Recovered as H2. |
| Vol-managed portfolios (2026-10-22_T03#3) | rev129:285 notes ("mostly fail out of sample except momentum"). | Momentum designs (CTREND-OOS, XS momentum) never considered volatility management. | Recovered as H3. |
| Live momentum products (2026-10-22_T04#5) | rev129:420 notes, and rev129:422 "points one way ... lowers CTREND-OOS's prior further and weighs on the altcoin-focus decision". | CTREND-OOS prior; U-24 altcoin focus (PROJECT_STATE:2193, never answered). CTREND-OOS's recorded hold reason is the 25-symbol choice (`docs/checkpoints/..._direction_20261028.md`:47), so this reading is SHOWN as an input to the prior, not as the cause of the hold. | Evidence weight corrected below. |
| Altcoin OI flag repo (2026-10-26_T00#4) | rev129:452 notes ("nulls or context"); the repo's out-of-sample result has too few events to be a null. | U-34 (PROJECT_STATE:2203, forward OI flag, Not answered). | H6. |
| Developer-activity data (2026-10-20_T06#9) | rev129:281 desk check; absent from the done list at rev129:281. | U-22 (PROJECT_STATE:2191, value measures "never proposed or costed"). | H5. |
| Stablecoin issuance and supply (2026-10-22_T01#4, #5) | rev129:285 notes. | U-22. | H4 (economics below). |
| Extreme-funding fades (2026-10-21_T00#7) | rev129:285 bundled into "evidence against altcoin funding carry ... cite before any funding_extreme promotion". | A citation requirement only; no promotion was proposed (SHOWN by absence in PROJECT_STATE, not proof). It mixed signal nulls with carry, the conflation the owner corrected. | Kept as context. |

## 2. Recovered hypotheses and their economic evidence

**H1. Exit or avoid a protocol's token on public disclosure of a hack (loss avoidance).**
- SHOWN, Azar, Olivas & Sinha, NY Fed Staff Report 1153 (preliminary): 49 hacks, Sep 2020 to Mar 2024; the protocol's
  governance token only (collateral tokens collected, no results reported); minute CADLI prices; Table 2 cumulative
  abnormal return from the first public announcement: -9.9% at +3h (t = -2.03, 5% level), -15.0% at +6h (10%),
  -20.1% at +9h (10%), -20.6% at +12h (t = -1.66, 10% level), -20.8% at +15h and -19.4% at +24h (not significant).
  Weighted by value stolen over lagged market cap; unweighted results only in a figure; no equal-weighted or median
  table; the paper names no market benchmark for "abnormal". Sample tokens are not listed.
- CADLI uses each market's last trade, weighted by 23-hour volume, with a stale-price time penalty and outlier
  filtering (SHOWN, CADLI methodology). This rules out the 24-hour-VWAP smoothing artefact that the paper's own wording
  suggested, not every measurement artefact (thin markets right after a hack, outlier filtering during the move).
- Economics (INFERRED): for a holder, exiting by about +3h after disclosure would on these averages have avoided a
  further decline of roughly 10 percentage points by +12h, against one 0.55% exit (0.50% fee + 0.05% slippage) and a
  later re-entry. The weighting favours large hacks relative to market cap, so a typical event may be smaller.
- Exposure: `config/candidate_universe.yaml` holds the governance tokens UNI (tier2), JTO (watchlist; Jito liquid
  staking) and PYTH (watchlist), and L2 or chain tokens OP, ARB, INJ, SUI and APT (tier2) whose bridges or ecosystems
  can be exploited; the standard scan uses tier1 and coinbase_pairs only (lines 61-64). The 25-symbol comparison
  includes UNI, JTO, PYTH, OP, ARB, INJ, SUI and APT. How many hacks hit these tokens is not counted (UNVERIFIED).
- Status: untested in CryptKeep. Testing needs owner approval (U-33 is the existing item).

**H2. De-risk on observed liquidity withdrawal rather than on a crash forecast (loss avoidance).** Garcia Seuma Part II
(arXiv 2608.03616, as summarised by the scout; full text not re-read here) finds no pre-onset predictor but large,
fast observed changes (quoted impact up 3.2-9.1x, about 88% of forced selling within 30 minutes) and recommends an
observed spread/depth trigger. Untested; E7 tested only a funding predictor. Same author and the same seven cascades as
Part I: one research programme, so the two do not corroborate each other (annotation, not a trial count).

**H3. Volatility-managed momentum (return and drawdown).** Equity evidence (2026-10-22_T03#3, CLAIMED by the scout):
all 9 momentum strategies improved under real-time volatility management, unlike most other factors. Crypto evidence
found in this pass: one single-author vendor preprint (arXiv 2602.11708; vol-scaled time-series momentum Sharpe 1.83
vs 0.65, perps, cost treatment of benchmarks unstated): weak. Two repository copies (Univ. of Vaasa, Springer) were
blocked by bot protection. Untested for cross-sectional crypto momentum in CryptKeep.

**H4. Stablecoin issuance drift.** Ante, Fiedler & Strehle (CLAIMED by the scout, WP full text): +0.47% to +0.69%
CAR over 0-24h for BTC, ETH, XRP, LTC, one year, one venue; contested by several nulls. Gross effect below the 1.10%
round trip, so not a standalone trade at current fees; at most a timing input for trades already planned (INFERRED).
Low priority with that reason; reopen if fees fall or a larger effect appears.

**H5. Developer activity as a value or avoid screen.** Desk check never done; data source after the CoinGecko removal
(Electric Capital Open Dev Data) unverified. Evidence weak (code 1). Open.

**H6. Altcoin open-interest crowding flag.** The cited repo's null rests on too few events; U-34 (forward flag) is
unanswered. Open; needs derivatives data, so a venue question as well.

## 3. Evidence weight behind "points one way" (rev129:422)
The four items are distinct observations but not four independent tests: three measure the small-versus-large gap over
overlapping 2021-26 years (equal-weight index, size premium, index size gap) and the momentum products cover one
2023-26 regime. These are annotations of overlap, not an effective independent-trial count. The paragraph overstated how
much the batch should move the CTREND-OOS prior.

## 4. Blocked sources (access not exhausted)
- Guo, SSRN 6636258 (token dilution): SSRN refused direct fetches; the built-in browser reached a human-verification
  check, which was not completed by the agent; no working-paper or institutional copy found in three searches.
- Jia, Simkins, Yan, Zhang & Zhao, JBF 182 (2026) (52-week-high anchoring): abstract only (IDEAS); SSRN and
  ScienceDirect refused; no author or institutional copy found in two searches.
The owner can open either SSRN page in a normal browser session.

Sources: https://newyorkfed.org/medialibrary/media/research/staff_reports/sr1153.pdf ;
https://downloads.coindesk.com/cd3/CDI/CADLI-Methodology.pdf ; https://arxiv.org/pdf/2602.11708.pdf ;
https://ideas.repec.org/a/eee/jbfina/v182y2026ics0378426625002122.html

## Correction 2026-12-06T03:32Z
Section 4 search counts are wrong: Guo, five web searches (not three); Jia et al., four (not two). Text above unchanged.
