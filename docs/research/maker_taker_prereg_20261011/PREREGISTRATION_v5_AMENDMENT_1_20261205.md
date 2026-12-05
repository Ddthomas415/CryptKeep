# Amendment 1 to the E1 v5 registration (2026-12-05)

Status: READY_FOR_INDEPENDENT_REVIEW. Nothing installed on the host.
Owner approval: "approve" (Fri 2026-12-04, about 8:55 PM New York), directly after the decision review that recommended option B: "Raise the page limit: amend the registration, raise the cap, review and hash, then 3 new validation days."
Base registration: `PREREGISTRATION_v5_EUR_20261201.md`, SHA-256 1c26104e4fe508e4a97be908b68e432c86c3d149788933ad982d8c6d207e1c9b. Every rule in it stands except the one change below.

## Why (SHOWN on the host, work log 2026-12-05T01:53:00Z)
- Validation Day 3 (2026-12-05) failed: BTC-USD trade coverage incomplete (`trades:NO_TRADE_BEFORE_T0`). Its `trades_summary.json` records `stop: PAGE_CAP` at 300 older pages: 301 requests in 95.7 s, holding trades from actual T0 + 1,174 s to T1 + 59 s. Covering back to T0 needed about 444 older pages (INFERRED from that span).
- BTC-USD needed 34 older pages on Day 1 and 104 on Day 2. The other three products passed all three days.

## The change
- Collector constant `PAGE_CAP`: 300 -> 2,000 older-page requests per product-day; version label `e1-collector-v5-1` -> `e1-collector-v5-2`. No other collector change.
- Evaluator `e1_eval.py` unchanged (3a37287ee5e533d1d13543138b0ba361f9760b61c231ceb8b1a1262224520b8c); it does not pin the collector's hash or version. Service and timer files unchanged.
- The binding limit stays the registered deadline: coverage must be complete by T1 + 30 min, otherwise that product's events of the day are excluded (section 3). At the measured 0.32 s per page, 2,000 pages take about 10.6 minutes. Disk at the cap: about 120 KB per page, so at most about 240 MB per product-day; the host has 30 GB free.

## Validation restarts
The three validation days 2026-12-03 to 2026-12-05 are discarded; they computed no costs or fills. Three new consecutive validation days start with the first collection after the reviewed package is installed. Study day 1 is the first UTC day after they pass (section 7 unchanged).

## Not changed and not authorized
Products, panels, times, tolerances, coverage rules, fees, analysis, decision rule, sample length and data source. No other code, host or schedule change.

## Before install
1. Independent review PASS by a reviewer who did not write the change (AGENTS.md "Trust rule": background jobs are high risk).
2. Package hashes in `collector_v5_1/SHA256SUMS` re-checked on the host after copying.
3. Install replaces only `/opt/cryptkeep-e1/e1_collector.py`, then re-enables the timer. Next scheduled collection: Sun 2026-12-06 00:00 UTC (Sat 7:00 PM New York).

## Correction (2026-12-05T02:10Z, after the independent review FAIL at 02:06Z)
"At most about 240 MB per product-day" above is wrong: it is an estimate from observed page sizes (about 120 KB), not an enforced limit. The enforced ceiling is 2,000 older pages x up to 3 stored attempts x up to 8 MiB per response, per product, which exceeds the host's free space. The 30-minute deadline limits which data count, not disk use. Host check 2026-12-05T02:07:56Z (read-only): one ext4 filesystem `/dev/sda1`, 30 GB free, no quota, systemd 255 (no state-directory quota), LimitFSIZE infinity, shared with `cbp-crypto-edge-collector.service`. Observed E1 usage: 5.5 MB, 16 MB and 45 MB on 2026-12-03..05. Re-arming is blocked until an enforced disk bound is approved and reviewed.
