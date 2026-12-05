# Recovered record: EUR Monday-open calendar screen (20261203)

Status: RECOVERED. Code rebuilt from the conversation records by the former research AI on 2026-12-05; the original result file was lost with its temporary folder and has been reproduced. Rerun 2026-12-05T13:42Z (owner: "do whats best" on the rerun decision) in the cloud workspace, Python 3.12.3, rebuilt code unchanged, original folder paths recreated, data `research/coinbase_eur_daily_20261202` (SHA256SUMS verified): `result.json` reproduced byte for byte; its SHA-256 equals the hash recorded at the time.

| Item | Value |
|---|---|
| Disposition (as reported at the time) | DO_NOT_ADVANCE |
| Run | one offline run at 2026-12-03T22:34:40Z on `research/coinbase_eur_daily_20261202` |
| Pre-run check | independent gate review spawned 22:31:17Z, two delta re-reviews, closed 22:34:48Z (Lead AI subagent) |
| `result.json` | SHA-256 `49d991a0dd2607de7d3f6eb35ecea00944683758b6d32353202f176e861f6fd8`, equal to the hash recorded at the time (reproduced 2026-12-05) |
| `reconstructed/calendar_screen.py` | SHA-256 `1611f09068d446cc29f9856836e21f01ca36aff1abca754e98203361c7d9f389`, equal to the hash recorded before the run |
| `reconstructed/test_calendar_screen.py` | SHA-256 `7a028e64cd80fcb96e85ed9f37f55d31f53a7621745342fcc59bd55bd96d9d53`, equal to the hash recorded before the run |

Reconstruction: file contents rebuilt from the file-creation records and, where the code was edited before the run, by applying the recorded edits in order; the rebuilt bytes match the recorded hashes exactly. `record_extract.jsonl` holds every record that mentions the run folder (commands, outputs, file events, final replies), with tool-folder paths and product names masked as listed in `../../README.md`. Source: the Lead AI conversation record of 2026-10-12, line numbers in each extract row.

## Proposal (Lead AI reply, verbatim, masked)

2026-12-03T22:28:34Z:

**I’d test one calendar hypothesis next: does buying at Monday’s UTC open and selling at Tuesday’s open outperform an equivalent midweek trade after costs?** It is materially different from the breadth and momentum screen, answers a question you raised, and needs no new data or infrastructure. It is the cheapest credible test I found, not the opportunity with the highest expected return.

The [earlier Monday diagnostic](/Users/baitus/Downloads/crypto-bot-pro/docs/research/monday_market_diagnostic_20261012.md:11) examined only 26 Mondays on nine selected USD markets. GTC’s positive average turned negative when its single largest Monday was removed. That was useful exploration, but it did not settle the broader question.

**Proposed test**
- **Compare like with like.** For each week, compare Monday-to-Tuesday with Wednesday-to-Thursday on the same EUR products, using eligibility fixed before Monday. Same holding time, sizing, and costs. No selecting the best weekday, coin, or threshold afterward.
- **Keep the coverage visible.** Use the [saved EUR archive](/Users/baitus/Downloads/crypto-bot-pro/research/coinbase_eur_daily_20261202/REPORT.md:13): 14 of 25 symbols have archived products. Retain all 25 in the report. Missing or zero-volume prices are not fills.
- **Decide in advance.** Report gross and net results separately for 2022–23 and 2024–Nov. 2026. Advance only if Monday is **net positive and beats the midweek control in both periods** under the same stress costs used for the breadth screen. Show concentration separately so one coin or one exceptional week can’t carry the interpretation.

I’d **park execution-speed lead–lag** for now: daily candles can test a daily relationship, but they cannot tell us whether a move can be captured around a particular market opening. I’d also leave the failed breadth rule closed rather than tune it.

Nothing was run or changed. **The next decision is whether to authorize this one offline historical screen.**

**What do I know that could change the owner's decision that I have not yet said?** This tests the **UTC Monday session**, not the New York stock-market open or an intraday spike. If that narrower answer would not change what you do next, skip the test.

## Owner messages in the approval window (verbatim)

- 2026-12-03T22:29:13Z: carry on i need results

## Result (Lead AI reply, verbatim, masked)

2026-12-03T22:35:00Z:

**Do not advance the Monday rule.** Buying at Monday’s UTC open and selling at Tuesday’s open lost money after modeled costs in both periods. It also trailed the matched Wednesday trade **before costs** in both periods. Fees weren’t the only problem.

| Period | Before costs: Monday / Wednesday | Base costs | Stress costs |
|---|---:|---:|---:|
| 2022–2023 | −€373 / −€276 | −€1,916 / −€1,821 | −€2,729 / −€2,635 |
| 2024–Nov. 2026 | +€253 / +€621 | −€2,014 / −€1,651 | −€3,209 / −€2,849 |

These are sums of independent €1,000 weekly trials, not compounded account returns. The test covered **256 weeks and 2,781 matched asset pairs**, with no unresolved entries or exits. Fourteen mandate symbols qualified at least once; the other eleven had no EUR data in the archive.

The independently reviewed runner passed 12 synthetic tests and ran once. [Full results and symbol coverage](/private/tmp/cryptkeep-eur-calendar.Jl7iCrBc/result.json). No downloads, tuning, or repo changes.

**What do I know that could change the owner's decision that I have not yet said?** This is a reason to drop the unconditional **Monday UTC** rule, not to search the same history for a winning weekday. It does not answer your separate question about spikes around the New York market open; daily candles cannot test that window.

