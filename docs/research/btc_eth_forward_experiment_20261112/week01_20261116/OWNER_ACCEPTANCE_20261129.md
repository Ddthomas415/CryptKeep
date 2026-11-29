# Owner acceptance of baseline A (BTC+ETH frozen criteria v3.3)

Accepted by the owner (Damian) in the Claude session on 2026-11-29. Recorded by Claude at **2026-11-29T22:12:33Z** (actual time of
recording; not backdated). Owner instruction: "Accept the November 16 baseline evidence, recording the actual
acceptance timestamp and full SHA-256 hashes. Preserve the original JSON, ledger contents, source identities and
historical timestamps. Do not backdate acceptance or modify frozen:false."

Basis: CRITERIA_DRAFT_V3_3.md section 3 ("Freeze the A baseline's wallet, units, mark, pending November 15 targets and
supporting ledger identities when those records become available ... recorded afterwards, not fabricated in advance").
The criteria themselves were frozen 2026-11-13T18:20:36Z, before A = 2026-11-16T00:00:00Z.

The baseline record was generated 2026-11-16T07:41:03.706899Z by freeze_baseline_a.py. That tool always writes
"frozen": false by design (line 106) and never freezes anything. **This acceptance record supersedes that field. The JSON is
unchanged.**

## Accepted evidence (SHA-256, verified 2026-11-29T22:12:33Z)
| File | SHA-256 |
|---|---|
| week01_20261116/baseline_a_20261116.json | 5d45d5e1e9c6c7c49cdad4ca5662b1625ed203f77575d9bd43af1d9eb5eb4d59 |
| week01_20261116/classify_20261116.json | 90e0a47058b5716b1e6e73a6cc988432a6ea1fa0abe43841c7ed7171c3ebf9e9 |
| week01_20261116/SHA256SUMS | b6a104d32d7bd8becbe2817af5f597cb79b992bc3751ca7fbc369e45d872bae1 |
| week01_20261116/STATE_SHA256SUMS_20261116T0741Z | 67f3167131d0e06decae0b4d7dea9b2176d3c474d5ac4dbc5f6d38bac7824db9 |

Ledger identities captured in the baseline (as of 2026-11-16T02:03:41Z), each confirmed at 2026-11-29T22:12:33Z to be an exact byte
prefix of the current append-only file:
| Ledger | Bytes at A record | SHA-256 of that prefix |
|---|---:|---|
| decisions.jsonl | 4233 | 5bb4888edf8461b976bfedde3ce4b4853e01daec327cc1030277965017cd6e07 |
| executions.jsonl | 5768 | 06a6ff6d4c02f6259aed4b1ff51a7c2dadb4cafbffe36e4d8e08623b32f33380 |
| marks.jsonl | 25712 | d34ad4602772c05327f0ffca5a863995564a7cfaef149581127319aad32349aa |
| state.json (derived view at that time) | 1829 | aca5006a9a65fc60935441b28aed158bc129794e7cab487e3f765606c8d0d9e4 |

Pinned source identities, unchanged at 2026-11-29T22:12:33Z:
- paper_btc_eth_trend_v2_20261012/tracker.py: 572118ad9e829e3df7f508814ee79697d273e3b988e571a33eef87ed9761e0e2
- scripts/research/corrected_research_math.py: d07ae7171e2293cbe60d15ae9bc0973d3ef8bd31b9c7b99105f928c029e29047
- btc_eth_forward_experiment_20261112/CRITERIA_DRAFT_V3_3.md: 8414bbcf00883f74e1cfa49c4c3161e4a742e19282b28235dc48a4a2ac1aaad6

Supporting tools committed with this record: freeze_baseline_a.py 5b9c40baab20c2c76d046cf7401d4abcc6590c7cb0197de664a86e3bd944c7b6,
classify_weeks.py 54c7cfb85ad9d462e6b831db8da2cbd421bb85a3254a94824e3272674cafaba0.
Tracker ledgers committed as they stand at 2026-11-29T22:12:33Z (through decision day 2026-11-22): decisions.jsonl 99df363e56c297dca22ca5ca028bc3044ab68d11300ec727b273c432960f8e35,
executions.jsonl a4813f89c6875865adc9e429db15ea705272c07b529f3d938fc4be7c5fc34da0, marks.jsonl ab523d262a85099ff9cd9486f65f921cb2d6cfab7e656790e98d4d58b0fe5cc8, state.json b5074cb9ba1063ad7ac805ef09d6339ccf1e76bc49395b7eb3c41267f9efeb5d.

Limits: this accepts the ledger-derived baseline. It is not a strategy replay, a source authentication or proof of actual
fills (the baseline's own qualification). The baseline and classify JSONs contain a local VM path
(/sessions/rcw-…/mnt/…); it is kept unchanged to preserve the hashes.
