# Recovered record: EUR market-breadth filter screen (20261202)

Status: RECOVERED. Code rebuilt from the conversation records by the former research AI on 2026-12-05; the original result file was lost with its temporary folder and has been reproduced. Rerun 2026-12-05T13:42Z (owner: "do whats best" on the rerun decision) in the cloud workspace, Python 3.12.3, rebuilt code unchanged, original folder paths recreated, data `research/coinbase_eur_daily_20261202` (SHA256SUMS verified): `result.json` reproduced byte for byte; its SHA-256 equals the hash recorded at the time.

| Item | Value |
|---|---|
| Disposition (as reported at the time) | DO_NOT_ADVANCE |
| Run | one offline run at 2026-12-02T22:49:48Z on `research/coinbase_eur_daily_20261202` |
| Pre-run check | independent gate review spawned 22:48:40Z, closed 22:49:54Z (Lead AI subagent) |
| `result.json` | SHA-256 `b0958fcc43760971fc18c75e902018157e3d4304f789e6cd6e87a83b89efe96a`, equal to the hash recorded at the time (reproduced 2026-12-05) |
| `reconstructed/breadth_screen.py` | SHA-256 `08606dd42fb987b19142d3a83f01bd57c1ea836c3826df89711eb66a589b0c37`, equal to the hash recorded before the run |
| `reconstructed/test_breadth_screen.py` | SHA-256 `0bc2c9b75cbbbe2b76748623709d45caaee17ca574c26aba1a1d7b28cc7e9838`, equal to the hash recorded before the run |

Reconstruction: file contents rebuilt from the file-creation records and, where the code was edited before the run, by applying the recorded edits in order; the rebuilt bytes match the recorded hashes exactly. `record_extract.jsonl` holds every record that mentions the run folder (commands, outputs, file events, final replies), with tool-folder paths and product names masked as listed in `../../README.md`. Source: the Lead AI conversation record of 2026-10-12, line numbers in each extract row.

## Proposal (Lead AI reply, verbatim, masked)

2026-12-02T22:45:58Z:

The next task is **one offline run of the multi-symbol breadth screen**. It needs no new data, collector, or changes to the trading bot. I verified the archive identity and found existing fee-aware sizing code the screen can reuse.

Your earlier approval covered design only. **Do you authorize me to build and test one standalone runner, get it independently reviewed, then run it once on the saved Coinbase EUR archive if the review passes?** That single approval would cover the whole sequence. I’ll return the results and coverage for all 25 symbols, with no network requests, repo edits, tuning, or reruns. [Recorded scope](/Users/baitus/Downloads/crypto-bot-pro/docs/work_log/review_stabilized_work_log.md:60296)

**What do I know that could change the owner's decision that I have not yet said?** This run can show whether the breadth filter improved this specific historical rule after modeled costs. It cannot establish a live edge or rule out other opportunities.

## Owner messages in the approval window (verbatim)

- 2026-12-02T22:45:16Z: proceed
- 2026-12-02T22:46:08Z: caary forth

## Result (Lead AI reply, verbatim, masked)

2026-12-02T22:50:10Z:

**Result: do not advance this rule.** The breadth filter improved the historical result in both periods, but it still lost money under the predeclared stress costs in both. It did not meet the advancement rule.

| Period | Base: filter / no filter | Stress: filter / no filter | Trades taken / skipped |
|---|---:|---:|---:|
| 2022–2023 | +€196.82 / −€507.94 | −€123.48 / −€1,117.47 | 40 / 37 |
| 2024–Nov. 2026 | +€438.23 / −€1,101.71 | −€83.22 / −€2,049.15 | 65 / 55 |

These are sums across independent €1,000 weekly trials, not compounded account returns. Base costs were 0.50% fees plus 0.25% adverse price adjustment per side; stress used 0.90% fees plus the same adjustment. Operating costs were excluded.

The filter improved results **before costs** as well as after them, so the modeled benefit was not just fewer fees. But the test did not establish that the filter timed the market better than a simpler way to reduce exposure. The practical conclusion is narrower: **sitting out helped this rule in these periods, but not enough to clear the stress hurdle.**

The run covered 256 weeks with no unresolved entries or exits. All 25 symbols are accounted for in the [weekly results and coverage ledger](/private/tmp/cryptkeep-eur-breadth.6ZTqbnol/result.json); 14 had archived EUR products and 11 could not be evaluated. Eight synthetic tests passed, and the independent reviewer passed the [exact runner](/private/tmp/cryptkeep-eur-breadth.6ZTqbnol/breadth_screen.py) before the single execution. No downloads, tuning, reruns, or repo changes.

**What do I know that could change the owner's decision that I have not yet said?** The base-case gain makes execution costs material to this specific rule. It does not justify lowering the hurdle on a model assumption or rejecting the broader idea of testing when to stay out.

