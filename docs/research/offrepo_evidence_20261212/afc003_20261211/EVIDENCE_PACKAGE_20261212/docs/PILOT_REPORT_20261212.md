# AFC-003 Branch P — six-token pilot: final report (2026-12-12)

Scope: UNI, CRV, LDO, ENA, ZRO, EIGEN; Ethereum mainnet; deployment → block 26,531,541 (last block before 2026-12-01 00:00 UTC). Frozen plan: `PILOT_PLAN_20261211.md`. Stage 1 reported separately (`STAGE1_REPORT_20261211*.md`). Labels: SHOWN (from a saved file) / CLAIMED (third-party text) / INFERRED / UNVERIFIED. Nothing here has been independently verified.

## 1. Gate results (summary)

| Gate | Result | Evidence |
|---|---|---|
| Accounting: supply identity per token | **5 of 6 pass at gap 0; EIGEN fails as specified** (its `totalSupply` is bEIGEN's) | `stage1_multi/stage1_reconcile.json` |
| Accounting: EIGEN two-ledger | bEIGEN supply identity **0**; bEIGEN backing identity **0**; EIGEN outstanding vs backing **+98,273,584 EIGEN unexplained** | `beigen_v1/beigen_reconcile.json`, `unmatched_wrap_flows.json` |
| Accounting: balance identity per labelled address | **56 of 56 pass at gap 0** | `labelpass_v1/labelpass_reconcile.json` |
| Coverage (≥95% of allocation classified, ≥5 of 6 tokens) | **FAIL — preserved: 4 of 6** (UNI, LDO, CRV, ENA pass; ZRO 30.2% in two unverified contracts; EIGEN trace incomplete). Not relaxed, no substitution, no EIGEN discovery extension | `labels_v1.json`, `trace/classify_probes.json` |
| Request consumption (within one day's free quota, checked against the dashboard) | **Not demonstrated.** Estimated 2,668,020 credits over two UTC days under a self-imposed 1.4M/day cap; the free-tier quota (3M/day) is CLAIMED, and the provider's own figure is not available to me | §5 |

**Plan consequence:** the pilot fails a gate, so under the frozen plan there is **no expansion**.

## 2. What the labelled-flow measurement does and does not show (unfavourable finding)
"Gross unlock" = transfers out of the traced label set to any address outside it, excluding burns. It is an **upper bound**, not dilution:
- **Destinations are often unlabelled locked contracts.** CRV's four largest destinations received 200.2M each (likely individual vesting escrows — UNVERIFIED); ENA's two largest received 3,200M and 2,800M; LDO's include the 2025 revesting address twice (97.9M = 2 × 48.93M of still-vested tokens). Labelling only ≥1% recipients at the allocation stage is too shallow to separate unlocks from moves between locked holders.
- **Round trips inflate it.** ENA gross outflow is 17,012M against 15,000M supply; returns into the set total 2,015M.
- **Pre-transferability transfers are counted.** EIGEN's 363.2M "unlock" in 2023 Q4 happened while transfers were restricted.
- **LDO TokenManager vesting is invisible to the method.** Tokens assigned under TokenManager vesting move to the holder at assignment, so the method books them as unlocked at assignment, not at vesting.

Per token (millions; SHOWN): CRV gross out 1,297.5 / internal 1,303.0; UNI 650.1 / burn from set 100.05 / returns 12.6; LDO 1,033.7 / returns 335.6; ENA 17,012.4 / returns 2,014.6; ZRO 1,001.0 / returns 100.7; EIGEN 1,004.9 / returns 84.6. Quarterly series and top destinations are in the reconcile file.

## 3. Gross creation vs restoration vs re-lock vs dilutive issuance

| Token | Gross token creation (mint logs) | Restoration / conversion / bridge | Re-lock | Economically dilutive issuance after genesis |
|---|---|---|---|---|
| UNI | 1,000M (genesis) | — | — | **0** (114.8M sent to 0x…dead, including the 2025 100M treasury burn — retirement) |
| CRV | 2,441.05M | — | — | **1,138.0M emissions** after the 1,303.03M premine (gauge mints); 2.46M burned |
| LDO | 1,052.63M | **3.69M restoration** (2022) | **48.93M re-lock** (2025-12-25, revoked and re-vested 2026-01-01) | **0** |
| ENA | 15,000M (genesis) | — | — | **0** |
| ZRO (Ethereum ledger) | 1,043.15M | **43.2M bridge-in, 299.6M bridge-out** (OFT) | — | **not measurable** on one chain's ledger |
| EIGEN / bEIGEN | EIGEN 2,739.43M; bEIGEN 1,892.31M | EIGEN mints: 1,673.65M initial allocation + 1,065.79M wraps; bEIGEN 1,673.65M minted to back the initial EIGEN | — | **218.66M bEIGEN** minted to non-wrapper recipients 2024 Q3 → 2026 Q4 (16.7–30.6M a quarter); 24.25M bEIGEN burned (2026) |

## 4. LDO checks (completed)
- **2022 restoration:** the 1,017.757 frozen LDO is still at the compromised address at the end block — neither burned nor re-minted. The replacement vesting at 0xe15232f9… started 2022-03-23 (the burn date) and ended 2022-12-18, fully vested.
- **2025 revesting (new finding, contradicts the forum's terms in effect):** the 2025-12-25 entry (48,934,690.0011 LDO, cliff 2026-12-25, end 2027-12-25, revocable) was **revoked by a DAO vote on 2026-01-01** (`executeVote`, block 24,140,293). The same transaction returned the full amount to the TokenManager and **re-assigned it as ten new vestings** (10M, seven × 5M, 2M, 1,934,690.0011): start 2026-01-01, **cliff and end both 2027-01-01**, all balances intact at the end block. So the effective schedule is a **single 48.93M LDO unlock (≈4.9% of supply) on 2027-01-01**, not the 2-year / 1-year-cliff vesting the forum describes. CLAIMED vs SHOWN conflict preserved.
- **Still unverified:** the vote numbers (not decoded from the transaction input), and the identities behind the eleven recipient addresses.

## 5. API consumption reconciliation (estimates; discrepancies preserved)
Estimated at Infura's published per-method costs (`eth_getLogs` 255, others 80), every HTTP attempt counted, including failed and rate-limited ones:

| UTC day | Recorded in request files | Not recorded (ledger, lower bound) | Total |
|---|---|---|---|
| 2026-12-11 | 1,300,810 | 101,910 | **1,402,720** |
| 2026-12-12 (to 02:19Z) | 1,265,300 | 0 | **1,265,300** |
| **Pilot total** | | | **2,668,020** |

**Discrepancies:**
- Day 1 exceeds the 1.4M cap by 2,720: the budget check lets the attempt that crosses the cap complete, and ledger items were added after the fact.
- Three groups of attempts were never recorded (two killed prefetch chunks, the first one-token run, the first probe run). They're in the ledger as lower bounds; their failed and rate-limited attempts are unknown.
- Infura rate-limited 572 attempts across the pilot (counted). One defect wasted further calls: oversized-result errors on the same spans were re-asked on every resume. It's fixed with split markers (`pilot_logs_v2.py` sha f19b7c0c…), the earlier versions are kept, and there was no data effect, because a split always fetches both halves.
- **Provider records:** the only authoritative figure is your Infura dashboard. I have no access to it, and Infura's responses carry no usage headers (checked 2026-12-12). Until you supply that figure, the estimate can't be reconciled.

## 6. Unresolved limitations
1. **EIGEN +98.27M:** 163,864 transactions moved 133.90M bEIGEN out of the wrapper without a matching EIGEN burn, and 44,461 moved 35.62M in without a matching mint. The largest counterparty is EigenLayer's EigenStrategy (Sourcify exact match). My same-transaction matching rule or a pre-upgrade EIGEN implementation may explain it; neither is established.
2. **ZRO** can't be scored from Ethereum alone (bridge flows), and two contracts holding 302M are unverified.
3. **EIGEN** allocation tracing stops before transferability; not extended, per your instruction.
4. **Label depth:** see §2. Gross unlock is an upper bound.
5. **Off-chain locks** (UNI team and investor EOAs, custody wallets) are unobservable on-chain.

## 7. Evidence (Mac: `cryptkeep_data_archive/afc003_20261211/branchp_pilot/`)
- **Code:** `pilot_logs_v2.py` (current and earlier versions), `prefetch6.py`, `labelpass.py`, `beigen_pass.py`, `labelrec.py`, `beigen_rec.py`, `classify_probe.py`, `small_checks*.py`, run scripts.
- **Data and outputs:** span caches (`stage1_multi/`, `labelpass_v1/`, `beigen_v1/`, `ldo_governance/`), reconcile JSONs, request files, `usage_ledger_20261211.json`, `labels_v1.json`, LDO receipts and checks.
- **Checksums:** `SHA256SUMS_20261212_final.txt` and per-cache manifests.
- **Key exposure:** the key appears in no file (checked).
