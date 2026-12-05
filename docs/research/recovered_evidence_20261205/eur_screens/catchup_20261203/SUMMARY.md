# Recovered record: EUR 14-day catch-up (laggard) screen (20261203)

Status: RECOVERED. Code rebuilt from the conversation records by the former research AI on 2026-12-05; the original result file was lost with its temporary folder and has been reproduced. Rerun 2026-12-05T13:42Z (owner: "do whats best" on the rerun decision) in the cloud workspace, Python 3.12.3, rebuilt code unchanged, original folder paths recreated, data `research/coinbase_eur_daily_20261202` (SHA256SUMS verified): `result.json` reproduced byte for byte; its SHA-256 equals the hash recorded at the time.

| Item | Value |
|---|---|
| Disposition (as reported at the time) | INCOMPLETE (Lead AI reply: inconclusive, do not advance this version) |
| Run | one offline run at 2026-12-03T23:08:01Z on `research/coinbase_eur_daily_20261202` |
| Pre-run check | independent gate review spawned 23:06:29Z, one delta re-review, closed 23:08:08Z (Lead AI subagent) |
| `result.json` | SHA-256 `49c5c919cfb7224788e1783f76b34baa6359a5ef35c3213683543da0cdecdb7e`, equal to the hash recorded at the time (reproduced 2026-12-05) |
| `reconstructed/catchup.py` | SHA-256 `553feb37cff552aca6ff9ca73b5c22bca9c88696cea9749da7feb9858210f671`, equal to the hash recorded before the run |
| `reconstructed/test_catchup.py` | SHA-256 `871e3884376799c4ae49ac857eb903fcf35fa73f597e6288d9ae034ca54c0898`, equal to the hash recorded before the run |

Reconstruction: file contents rebuilt from the file-creation records and, where the code was edited before the run, by applying the recorded edits in order; the rebuilt bytes match the recorded hashes exactly. `record_extract.jsonl` holds every record that mentions the run folder (commands, outputs, file events, final replies), with tool-folder paths and product names masked as listed in `../../README.md`. Source: the Lead AI conversation record of 2026-10-12, line numbers in each extract row.

## Proposal (Lead AI reply, verbatim, masked)

2026-12-03T22:54:24Z:

**Next proposal: test whether a rally in the most liquid Coinbase EUR markets is followed by a delayed catch-up in the less-liquid markets.**

**Why this one:** The Monday rule lost to Wednesday even before costs. The breadth filter improved results but still lost under stress. Neither result justifies trying more weekdays or adjusting the same filter. This proposal asks a different question: **does what happens in one group of coins help predict what happens next in another?** The [25-symbol study](/Users/baitus/Downloads/crypto-bot-pro/docs/research/universe25_explainer_20261030/README.md:63) found substantial co-movement, but it did not establish which assets move first or whether any delay is exploitable.

**The proposed test**
- Split eligible EUR products by trailing turnover, using only information available at the decision time. No coin gets designated the leader by default.
- On fixed, non-overlapping dates, look for a positive seven-day move in the more-liquid group while the less-liquid group is flat or down. Test a **14-day hold** of the two biggest laggards against an equal-weight basket of the same less-liquid group, on the **same dates and at the same modeled costs**.
- Require both **positive net profit and an advantage over that basket under stress in each historical period**. If events are too sparse, call it **inconclusive**. Don’t loosen the trigger or try other horizons after seeing results.

A round trip costs roughly **2.3%** in the existing stress model. A 14-day hold gives the hypothesized move time to develop without adding another round trip; it does not guarantee the move is big enough. The [saved daily EUR archive](/Users/baitus/Downloads/crypto-bot-pro/research/coinbase_eur_daily_20261202/REPORT.md:43) can answer this historical question without new data or infrastructure. **Nothing has been run.**

**What do I know that could change the owner's decision that I have not yet said?** If both the laggards and their comparison basket rise, that alone isn’t a discovery. The useful result is whether **selecting the laggards adds value beyond simply buying the basket**. If it doesn’t, stop there.

## Owner messages in the approval window (verbatim)

- 2026-12-03T22:53:37Z: whats the next recommended proposal with justifiable reason as you why
- 2026-12-03T23:04:06Z: carry on

## Result (Lead AI reply, verbatim, masked)

2026-12-03T23:08:19Z:

**Inconclusive. Don’t advance this version.** The 14-day catch-up signal triggered only **9 times across 128 windows**. We required at least 10 usable events **in each period** before judging it.

| Period | Usable events | Stress P&L: two laggards | Stress P&L: full follower basket |
|---|---:|---:|---:|
| 2022–2023 | 2 | +€152.38 | +€108.56 |
| 2024–Nov. 2026 | 7 | −€143.68 | −€13.50 |

These are modeled totals across independent €1,000 trials, not account returns. The early advantage depended on one event: without it, the laggards trailed the basket by **€32.03**. In the later period, the laggards trailed by **€133.22 before costs**, so cheaper execution alone would not have rescued that comparison.

Eight synthetic tests passed, the reviewer cleared the runner, and the archive was evaluated once. All 25 symbols are accounted for; 14 qualified at least once and there were no unresolved trades. [Full results and coverage](/private/tmp/cryptkeep-eur-catchup.ZB1J0YGg/result.json). No downloads, tuning, reruns, or repo changes.

**What do I know that could change the owner's decision that I have not yet said?** The broad idea of cross-asset prediction remains open. This particular trigger was too rare, and the later observations favored buying the whole follower basket over picking its two biggest laggards. That’s not a case for loosening the trigger and trying again on the same history.

