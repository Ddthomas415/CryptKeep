# Addendum 01 (2026-12-12): Branch V flow-cursor record corrected

The original records are unchanged: `docs/BRANCHV_DEPLOYMENT_20261211.md` and `docs/OUTSTANDING_AND_VIOLATIONS_20261212.md` (row D9). This addendum corrects them.

## Discrepancy
Row D9 of the violations list says the first two installed Branch V runs were "recorded as failed, cursor not advanced". That is **wrong for the second run**. The deployment record (validation table, rows 2 and 4) was correct.

## What the server evidence shows (SHOWN: `../branchv_deploy/server_evidence_20261211/var_lib_cryptkeep-branchv_20261211T1905Z.tar.gz`, each run's `manifest.json` and `evm_flows`)
| Run (UTC) | Flow range attempted | Saved | Cursor after the run |
|---|---|---|---|
| `run_184816Z` | from 26,601,605 (first run, no cursor yet: head − 7,199) | nothing: first 2,000-block window failed, `HTTP 429` | **no cursor file written** |
| `run_184931Z` | from 26,601,612 (still no cursor, so a fresh head − 7,199) | **first window 26,601,612–26,603,611 saved (116 logs)**; second window 26,603,612–26,605,611 failed, `HTTP 429` | **advanced to 26,603,612** |
| `run_185746Z` (scheduled, no SSH session) | 26,603,612 → 26,608,852 (3 windows, 247 logs) | all | 26,608,853 |
| `run_023000Z` 2026-12-12 (first production run) | 26,608,853 → 26,611,104 (120 logs) | all | 26,611,105 |

## Effect
- The second failed collection **saved its first flow window and advanced the cursor** before the rate-limit failure, as designed: completed windows are kept, and the next run resumes from the first unfinished block.
- The flow record is continuous from **block 26,601,612**. The first run's starting point (26,601,605) was never collected. Those 7 blocks lie **before** the record's first block, not inside it: the collection start was set by the first successful window, not by the failed attempt.
- No other record changes. The 2026-12-11 day stays COMPLETE (run `185746Z` has 0 failures), and the two partial runs stay in the record.

## Outstanding operational requirements (preserved, not started)
1. **Recovery testing:** catch-up after a server reboot (`Persistent=true`) is untested.
2. **Failure notification:** a failed day is visible only on the server (`check_status.json`, `systemctl --failed`); nothing reaches the owner.
3. **Labelled-address coverage:** treasury, vesting and fund balances are not collected; this needs a frozen label list for the Branch V universe.

## Other items carried unchanged
- Branch P failed gates; the EIGEN +98.27M and ZRO accounting differences; all 12 violations; the intermediate `pilot_logs_v2.py` version 6587553b… that was not kept; the Infura dashboard reconciliation (outstanding until the owner supplies the daily totals).
- **The revocable 2027-01-01 LDO vesting event** (48,934,690 LDO; scheduled transferability, selling pressure unknown) is preserved as recorded, **with no added monitoring and no collector coverage change.**
- Branch V continues on its existing schedule (collector 02:30 UTC, check 06:00 UTC), clear of E1's 00:00 UTC window.

## Package versions
- **v1:** `MANIFEST_SHA256_v1_20261212.txt` (sha256 bdbc471e…) and `branchp_evidence_core_v1_20261212.tar.gz` (sha256 a086f683…), kept as they were.
- **v2:** `MANIFEST_SHA256.txt` and `branchp_evidence_core.tar.gz`, adding this addendum; their hashes are in the delivery note.
