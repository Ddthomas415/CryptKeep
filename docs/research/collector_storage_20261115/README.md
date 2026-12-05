# Market-context collector storage: measured growth and retention recommendation (Claude, 2026-11-15; queue Q1)

Bot relation: STANDALONE (research collector; the simulation does not read this store). Method: `sqlite3` online backup
of `.cbp_state/data/crypto_edge_research.sqlite` to a scratch copy outside the repo at 18:5xZ (the live writer was not
touched), then `dbstat`, row counts, per-day sums of column lengths and duplicate checks on the copy. Numbers in
`measurements.json`. No data was deleted, pruned or changed. Owner's question: tables, duplication, indexes, what must be
kept, archiving, retention without losing replay, 26-week capacity.

## Correction first
On 2026-11-15T05:2xZ Claude reported "about 50 MB per day" from a 51-minute file-size delta. That was wrong: the delta
straddled a WAL checkpoint. Measured properly below: about 1.3 MB/day of row data, 1.9 MB/day with SQLite overhead,
and at most 4.8 MB/day on the file (42.76 MB at 04:27Z to 45.29 MB at 17:11Z, 12.7 h, including index growth and page
slack). Registered as O-189 (Claude; reporting; figure stated from an unsuitable measurement window).

## What is in the file (45.3 MB, 11,060 pages of 4 KB, freelist 0)
| Table | Rows | Table bytes | Index bytes | Rows/day now | Data bytes/day |
|---|---|---|---|---|---|
| raw_funding_observations | 2,190 | 8.99 MB | 0.53 MB | 271-279 | ~1.0 MB (76% of growth) |
| quote_snapshots | 38,179 | 6.82 MB | 4.10 MB | 542-558 | 0.09 MB |
| order_book_snapshots | 15,486 | 6.37 MB | 1.71 MB | 271-279 | 0.11 MB |
| basis_snapshots | 18,818 | 4.11 MB | 1.97 MB | 271-279 | 0.06 MB |
| open_interest_snapshots | 15,485 | 3.74 MB | 1.76 MB | 271-279 | 0.07 MB |
| funding_snapshots | 16,631 | 3.39 MB | 1.79 MB | 0 (last capture 2026-10-29) | 0 |
Indexes total 11.9 MB = 26% of the file; two per table (capture_ts, snapshot_id). Capture range 2026-03-18 to now;
279 cycles/day (one every 5.2 min, matching the 300 s poll). Symbols: 3 per venue on coinbase and kraken for quotes.

## Duplication
- No duplicate (symbol, venue, capture_ts) keys anywhere; each cycle is distinct.
- Identical payloads across rows: quotes 0.4% since the 2026-11-12 restart (expected when a quote does not move);
  the old `funding_snapshots` 17% (a funding rate changes every 8 h but was captured every 5 min).
- `raw_funding_observations` (since the 11-12 restart): 2,190 rows, all distinct, all with `funding_rate: null`,
  `rate_kind: unknown`, `interval_issue: interval_unknown`. Each row stores the OKX responses base64-encoded
  (`raw_payload.responses.current.body_base64`, ~3.5 KB per row). This is the paired "raw journal" mode by design: the
  collector journals raw responses and withholds normalisation until the formula and interval are verified (fields
  `formula_version: unverified`, `rate_kind_verified: false`). Checked before labelling: not a defect; a research
  prerequisite (verify OKX's funding formula/interval) that nobody owns in the queues. Noted as INFO.

## Capacity over 26 weeks (182 days) at today's plan
Row data 1.3 MB/day x 182 = 0.24 GB; with the measured 1.47 overhead about 0.35 GB; using the file-level upper bound of
4.8 MB/day, 0.87 GB. On the Mac this is immaterial. On the server (33.4 GB free at the 2026-11-14 preflight) the
simulation's own stores dominate, not this one; the commissioning criterion "projected disk for 26 weeks under 60%"
is about the account stores (R6 capacity model), handled in Q8.

## What must be retained
- For the simulation and its audit: nothing from this store. Group A/B read candles and the snapshot quote publisher,
  not this database. Replay of simulation decisions depends on the R6 decision-input archive, not on this file.
- For research (crypto-edge studies, E1 cost work): the raw rows are the only primary evidence; summaries can be
  recomputed from them. Keep raw rows; never rewrite them.

## Retention recommendation (proposal; no action taken)
1. No pruning is needed for capacity at this growth. Do not delete anything.
2. If size ever matters: the raw funding journal is 76% of growth and is base64 JSON that compresses about 5x; a
   content-addressed compressed archive of `raw_payload` per month, leaving the row and its hash in place, would cut
   growth to about 0.5 MB/day without losing a byte of evidence. Design only; needs a reviewed migration.
3. Monthly archive files (one SQLite per calendar month, created by `backup`, read-only, hashed) would keep the live
   file small and make replay reproducible by month; the live file keeps the current and previous month. Design only.
4. Add a weekly size and row-rate line to the status task so growth is observed rather than estimated.
5. Decide who owns verifying the OKX funding formula/interval so the raw journal becomes usable rates (research item).
Owner decisions: adopt 1 now; 2-5 are proposals for the queue.

# Part 2 (queue Q8): retention across all state stores, and the simulation's own disk projection

## The simulation's decision journal does not fit the server as designed (new finding, BA-59)
**Measured comparison of the alternatives (2026-11-15T19:32Z): `ba59_alternatives_20261115.md` — option C (layout → prefix reference, the spec's own design) 54 → 25 GiB measured; C+B 9.5 GiB.**
Codex's R6 capacity model (`paper_simulation_r6r9_20261103/capacity_model.corrected.json`, README lines 43-46,
accepted with risk 2026-11-03) scales the measured per-record journal size (about 6.5 KB per decision record with
`public_ohlcv_1h`, CAS excluded) to a 15-second loop over 182 days: **9,434,880 records and 56.5-57.8 GiB for nine
accounts; 113-116 GiB for eighteen**, journals only, excluding CAS, ledgers, logs, backups and filesystem overhead.
The server had **33.46 GB available** at the 2026-11-14 preflight. The commissioning pass criterion is "projected
disk use for 26 weeks under 60%". The projection therefore fails the criterion by about 3x for Group A alone and
about 6x with Group B, before the other stores. The model is labelled "not a host forecast" and nothing in
PROJECT_STATE item 2, the commissioning pack or the readiness route carried it forward as a blocker. Registered as
BA-59 (MEDIUM: blocks commissioning as specified; no runtime effect today).
Options, for the owner and Codex (none chosen here): (a) a larger disk or volume on the server (about 150 GB for 18
accounts with margin); (b) compress journal records at write time (JSON of candle windows compresses roughly 8-10x;
needs a reviewed change to the capture writer and the replay reader); (c) write the full window only when the
completed-candle set changes and a small delta record per loop (the spec's own wording, section R6: "keep the
completed candles once per change ... and the forming candle per loop"; the measured 6.5 KB/record suggests the
per-loop record still carries more than the forming candle, to be checked by Codex); (d) retention: keep per-loop
records for the last N days and monthly compressed archives, with replay proven over an archived month. (c) is the
cheapest if the measurement confirms the per-loop record is oversized; (a) is the only one with no code change.

## Local state stores on the Mac (`.cbp_state/data`, 1.7 GB; read-only inspection, `immutable=1` where opened)
| Store | Size | Last write | Note |
|---|---|---|---|
| ops_intel.sqlite | 1,550 MB | 2026-05-14 | one table `ops_raw_signal_snapshots` 1,357 MB + 194 MB index; raw signal snapshots from the May ops-intel work; dormant since May; no consumer in the current queues |
| crypto_edge_research.sqlite | 45 MB | live | part 1 above |
| paper_trading.sqlite | 39 MB | 2026-10-29 | local paper ledger (default strategies March-April, ES) |
| market_raw.sqlite | 4.8 MB | 2026-08-13 | dormant |
| lifecycle_events, evidence_signals, execution, strategy_state, intent_queue, execution_report, trade_journal, order_manager, live_intent_queue, market_ws | 45 KB - 2.4 MB | 2026-07 to 10 | small |
Retention proposals (no action): archive `ops_intel.sqlite` to the cryptkeep_data_archive folder with its hash and
remove it from the live data directory only on the owner's explicit approval (it is 91% of local state and nothing
reads it); everything else is immaterial. The simulation accounts will live on the server in their own state
directories, not here.

## Retention policy proposal (hygiene item 23), for decision
**Prior record (added 2026-11-16, O-193):** `docs/RETENTION_POLICY.md` (2026-07-03) already fixes Must Keep (decision records, trade journals, work log, gate checkpoints, archive manifests), May Rotate (90-day minimum for rotated logs), Must Not Keep (secrets) and a pruning rule (dry run + operator approval per artifact family) plus the server-migration requirement (disk limit, backup schedule, restore drill). Points 1-5 below are additions within that policy, not a replacement: monthly compressed archives for primary evidence, 90 days for derived stores (matches), collector monthly archives, dormant-store archive on approval, and the simulation disk projection as a commissioning input.
1. Primary evidence (ledgers, decision journals, fills, receipts): never deleted; archived by month, compressed,
   hashed, restore-tested (ties to R10's "backup restored").
2. Derived stores (status, health, summaries): keep 90 days.
3. Research collectors: raw rows kept; monthly archive files; a weekly size line in the status task.
4. Dormant stores: archive and remove from live directories on approval (ops_intel is the one that matters).
5. The simulation's disk projection becomes a commissioning input, recomputed from the smoke run's measured
   bytes per record, not from the synthetic model.
