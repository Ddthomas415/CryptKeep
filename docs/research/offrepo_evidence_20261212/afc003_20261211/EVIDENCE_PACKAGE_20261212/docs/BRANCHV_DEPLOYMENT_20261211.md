# Branch V forward collector — deployment record, 2026-12-11

Server: the existing CryptKeep server (`ubuntu-4gb-nbg1-3`, reached with the pinned SSH method; access confirmed 1:36 PM, 18:36Z).
Separate from Branch P and from E1: own code directory, state directory, units and schedule. Labels: SHOWN / INFERRED / UNVERIFIED.

## What is installed
| Item | Path / value |
|---|---|
| Code | `/opt/cryptkeep-branchv/branchv_collector.py` (v1.3, sha256 f78beadb…), `branchv_check.py` (684b7363…), `SHA256SUMS` |
| Data | `/var/lib/cryptkeep-branchv/` (systemd `StateDirectory`, mode 0700, `DynamicUser`) |
| Collector | `cryptkeep-branchv-collector.service` + `.timer`: daily **02:30 UTC** (9:30 PM New York), `Persistent=true` |
| Check | `cryptkeep-branchv-check.service` + `.timer`: daily **06:00 UTC** (1:00 AM New York), `Persistent=true`, local files only |
| Hardening | same as the E1 unit: `DynamicUser`, `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp`, `NoNewPrivileges`, no capabilities; the check unit has no network (AF_UNIX only) |
| Previous versions kept | `/opt/cryptkeep-branchv/branchv_collector_v1_1.py.bak`, `_v1_2.py.bak`; on the Mac in `branchv_deploy/` |

**Deviation from the spec, flagged:** the spec said 00:30 UTC. That falls inside E1's daily collection window (00:00 UTC start, about 92 minutes), so the collector runs at 02:30 UTC instead to keep E1's measurement undisturbed. No other change to the approved content.

## What each run records (SHOWN in the validated runs)
- DefiLlama fee, revenue and holders-revenue overviews (all protocols; 3,453 / 3,061 / 1,416 protocols in the first run).
- Coinbase `/products` (847) and `/currencies` (517): eligibility snapshots.
- Coinbase daily candle for the previous UTC day for every USD/EUR product of the 8 RA-1 tokens (12 products).
- CoinGecko market snapshot (vendor supply, market cap, FDV) for the 8 tokens — the second supply source.
- Hyperliquid HYPE `tokenDetails` and the Assistance Fund's `spotClearinghouseState` (50.22M HYPE, cost basis $1,520.95M — consistent with RA-1).
- Solana `getTokenSupply` for JTO and PUMP.
- EVM state at head − 64 blocks: `totalSupply` and 0x0 / 0x…dead balances for UNI, AAVE, CRV, SKY.
- EVM gross flows: mint and burn `Transfer` logs for the four ERC-20s, cursor-based from the last completed block (immutable history, so catching up is not backfilling); ETH base fee and gas-used ratio per block (`eth_feeHistory`) for ETH burn.
- Identity register (append-only): a row per universe currency whenever its status, default network or contract addresses change.
- Every raw response gzipped with retrieval UTC, source, HTTP status, raw SHA-256 and stored-file SHA-256 in `manifest.json`.

**Not yet included (needs the frozen, sourced label list from Branch P):** balances and outflows of labelled treasury, vesting and AF-type addresses. Program registry rows (R_irr / R_gov / P_ctl / P_held / D) are a weekly manual review, not part of the automated job.

## Validation
| Check | Result |
|---|---|
| Manual test run in `/tmp` (outside the state dir) | 24 entries, 0 failures, 14 s |
| First run under the installed unit (18:48Z) | **flows failed**: `getLogs … HTTP 429` (both keyless endpoints rate-limited after my test bursts). Failure recorded, cursor not advanced, unit exit 1 — the intended behaviour |
| Fixes | v1.2: retry 429 with back-off before skipping an endpoint; v1.3: 2 s pacing between `getLogs` calls and 10/20/30/40 s back-off on 429 |
| Second run (18:49Z) | first flow window saved, cursor advanced; second window 429 → recorded as failed, run exit 1 |
| **Scheduled run with no SSH session** | SSH closed 18:50:46Z; transient timer fired the installed service at **18:57:46Z**; run finished 19:01:42Z with **24 entries, 0 failures**; flows resumed from the saved cursor (26,603,612 → 26,608,852, 247 logs), no block gap |
| Integrity check | 2026-12-11 COMPLETE, 0 integrity errors (re-hash, decompress, parse of every stored file) |
| Endpoints | publicnode: `getLogs` up to 5,000 blocks, recent state only (403 beyond); drpc: 100-block cap and rate-limited from this server; both keyless |

## Monitoring and recovery
- **Missing or partial days** are appended once to `registers/gaps.jsonl` and never backfilled. The check unit exits non-zero when yesterday is not COMPLETE or any file fails its hash, so it shows in `systemctl --failed`. A weekly gap report is written on Mondays.
- **Not in place:** nothing pushes a failure to the owner. A failed day is visible only on the server (`check_status.json`, `systemctl --failed`) until someone looks. Last November's collector loss happened exactly this way.
- **Not tested:** catch-up after a reboot (`Persistent=true`); I didn't reboot the E1 server.
- Two partial runs from the 429 test remain in the record for 2026-12-11; they are evidence, not deleted.
