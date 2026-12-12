# Outstanding items, failed gates and operational violations (preserved, 2026-12-12)

## A. Failed gates (preserved; thresholds not relaxed)
1. **Coverage: FAIL (4 of 6; at least 5 required).** ZRO has 302.3M (30.2%) in two unverified contracts (0x637ca60d…, 0xd59ef7fe…). EIGEN's allocation trace ends before transferability and was not extended.
2. **Accounting:** EIGEN fails the single-ledger supply identity by design (its `totalSupply` is bEIGEN's). The two-ledger check leaves +98,273,584 EIGEN outstanding over its bEIGEN backing, unexplained (C1).
3. **Request consumption: not demonstrated.** See B.

## B. Outstanding: provider reconciliation (owner records required)
- **Estimate:** 2,668,020 credits (Dec 11: 1,402,720; Dec 12 to 02:19Z: 1,265,300), at Infura's published per-method costs, counting every HTTP attempt.
- **Lower bounds included:** attempts never written to a request file, in `usage_ledger_20261211.json`.
- **What's needed from the owner:** the Infura dashboard's daily credit and request totals for 2026-12-11 and 2026-12-12 (UTC). Infura responses carry no usage headers (checked). **Open until supplied.**

## C. Unresolved accounting and evidence items
1. **EIGEN +98.27M:** 163,864 transactions moved 133.90M bEIGEN out of the EIGEN wrapper without a matching EIGEN burn; 44,461 moved 35.62M in without a matching mint. The largest counterparty is EigenStrategy (Sourcify exact match). Possible causes, neither established: my same-transaction matching rule, or an earlier EIGEN implementation (its implementation history before block 20,850,921 was not checked).
2. **ZRO:** the Ethereum ledger holds bridge flows (43.2M in, 299.6M out). Dilution can't be measured on one chain.
3. **Label depth:** gross unlock is an upper bound. Large flows go to unlabelled addresses that may be locked: CRV 4 × 200.2M; ENA 3,200M and 2,800M; LDO's revesting address twice.
4. **LDO:** vote numbers not decoded; identities of the 11 vesting recipients unknown; the forum's terms (2-year, 1-year cliff) conflict with the on-chain re-vestings (single cliff = end, 2027-01-01).
5. **Off-chain locks** (UNI team and investor EOAs, custodians) are unobservable on-chain.
6. **Branch V gaps:** no push alert to the owner on a failed day; catch-up after a server reboot not tested; labelled treasury, vesting and fund balances not collected (needs a frozen label list for the Branch V universe; not authorized now).

## D. Operational violations and defects (mine)
| # | What happened | Effect | Status |
|---|---|---|---|
| 1 | Ran discovery queries against the same key while the owner's Mac runner was the single runner (2026-12-11 ~11:45 AM–12:09 PM) | The owner's runner aborted on six consecutive 429s | I was the sole runner from 12:20 PM |
| 2 | The time-limit signal was swallowed by the retry logic | Two prefetch chunks wrote no request counts (≥162 successful queries unrecorded) | Fixed 11:05 AM; ledger lower bound |
| 3 | Earlier one-token run killed before writing counts | ≥126 queries unrecorded | Ledger lower bound |
| 4 | Address probe first run had no stop handler | ~121 attempts unrecorded | Fixed; ledger estimate |
| 5 | Day-1 cap overshoot | 1,402,720 against 1,400,000 (+2,720): the budget check lets the crossing attempt complete, and ledger items were added afterwards | Disclosed |
| 6 | Rate-limit and oversized-result handling | Oversized spans re-asked on each resume (wasted calls, no data effect); JSON-body rate limits could have been misread as oversized results | Fixed with split markers and explicit rate-limit handling; prior versions kept |
| 7 | File transfer to the Mac silently kept old versions (twice) | A stale collector v1.0 reached the server staging area during testing (`/tmp`, not production) | Worked around with new file names; verified by hash before install |
| 8 | Branch V schedule deviation | 02:30 UTC instead of the spec's 00:30 UTC, to avoid E1's collection window | Flagged at deployment |
| 9 | First two installed Branch V runs | Flows failed on 429 (my test bursts); recorded as failed, cursor not advanced | Fixed (v1.2–1.3); kept in the record |
| 10 | Test artifact on the server | `branchv_check.py` run once against `/tmp/bvcheck_dryrun_nonexistent` | Left in place; production untouched |
| 11 | Earlier wrong claim | "Total supply / balance differences measure gross flows" | Corrected by the owner; accepted |
| 12 | One intermediate `pilot_logs_v2.py` version was not kept as a file | Version sha 6587553b… (JSON rate-limit handling, before split markers) was edited in place. It ran only label-pass chunks 00:42–00:45Z on 2026-12-12. The versions before (7605afe7…, kept) and after (f19b7c0c…, current) are preserved; the change between them is described in D6 | Disclosed; the hash is recorded only here |
