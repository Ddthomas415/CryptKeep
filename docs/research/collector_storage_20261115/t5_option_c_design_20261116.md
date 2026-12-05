# T5 / BA-59 option C: schema change, migration, replay-compatibility tests, rollback (owner condition, 2026-11-16)

Owner decision (08:4xZ): option C provisionally approved; nothing implemented until this document is reviewed;
no rewrite or deletion of historical journals; 26-week audit and replay preserved. Source read: `signal_input_capture.py`
`_bar_layout` 450-469, capture 664-690, `replay_runner_decision` 744-790 (whole functions).

## 1. Current record (v2 layout)
`payload.ohlcv` = list of 65 slots: `{"complete": true, "timestamp": ts, "index": i}` for each completed bar (i indexes
`completed_prefix.bar_refs`, whose objects hold the rows) and `{"complete": false, "timestamp": ts, "row": [...]}` for
the forming bar. Replay (762-787) rebuilds `rows` from the prefix object + indexes, re-projects the record, re-renders
the layout and requires `layout == payload["ohlcv"]` byte-equal. Measured 3,597 B of 6,172 B per record.

## 2. Schema change (record version 3; additive, old records untouched)
`payload.ohlcv` becomes an object:
```
{"v": 3, "completed_count": 64, "first_timestamp": <ts of bar 0>, "bar_step_ms": 3600000,
 "forming": [{"timestamp": ts, "row": [...]}]            # 0 or 1 entries
}
```
Everything else unchanged. `completed_prefix_sha256` already names the ordered bar list, so the 64 index slots are
derivable: slot i has `timestamp = first_timestamp + i*bar_step_ms` and `index = i`. Invariant written by the capture
side and checked by replay: the prefix object's `bar_refs` length equals `completed_count`, and the dereferenced bar
rows' timestamps equal the arithmetic sequence (this is stricter than v2, which only checked per-slot timestamps).
Gaps in completed candles (a missing hour) are **not representable** by the arithmetic form → the writer falls back to
the v2 list layout for that record (`v` absent) and increments a `layout_fallback` counter in the status file. Replay
accepts both.
Envelope `sha256` stays over the plaintext payload; CAS objects unchanged; `replay_matches` semantics unchanged.
Measured on the demo stream: 2,811 B per v3 record (−54%); 9 accounts × 26 weeks: 24.6 GiB journals (vs 54-58).

## 3. Code change (small; T5 card)
- Writer (`signal_input_capture` 679): after `_bar_layout`, if the completed slots form one arithmetic sequence,
  emit the v3 object; else emit the v2 list. Flag: `CBP_RUNNER_DECISION_LAYOUT=v3` (default v2 until the smoke run
  verifies; the profile/unit env turns it on) — so the change is opt-in and reversible per account.
- Reader (`replay_runner_decision` 765-787): if `payload["ohlcv"]` is a dict with `v == 3`, expand it to the v2 slot
  list before the existing loop; keep the existing `layout != payload["ohlcv"]` check by comparing against the
  expanded form. v2 records take the existing path unchanged.
- `iter_runner_records`, CAS, hashing: no change.

## 4. Migration plan
None for data: historical journals stay v2 and remain readable forever (reader accepts both). Operationally: enable
`v3` on the smoke-run account only; after the smoke run's replay passes 100% on a mixed v2/v3 journal (the account
starts in v2 for the first hour, then v3 — deliberately, to prove mixed reading), enable for the nine accounts at the
version freeze. No backfill, no rewrite.

## 5. Replay-compatibility tests (fail-before / pass-after)
(a) v2 demo journal replays 100% unchanged (regression; `corrected_synthetic_hours` 366/366 and the 3-record demo).
(b) a v3 record built from the demo's rows replays 100% and its expanded layout equals the v2 layout byte-for-byte.
(c) mixed journal (v2 then v3) replays 100%; `iter_runner_records` order and hashes unchanged.
(d) tamper: change `completed_count` by one / `first_timestamp` by one bar → `bar_layout_mismatch` or `invalid_bar_index`.
(e) gap: remove one completed bar from the rows → writer emits v2 fallback, counter increments, replay 100%.
(f) size: v3 record ≤ 2,900 B on the demo stream (`test_t5_prefix_reference_record_replays_and_is_small` draft; its
    assertion on the dict keys must be updated to the schema above — Claude's change, before verification).
(g) rollback: with the flag off after a v3 period, new records are v2 and the mixed journal still replays 100%.

## 6. Rollback procedure
Set `CBP_RUNNER_DECISION_LAYOUT` back to v2 (unit env) and restart the account unit (R2); no data change; the reader
keeps reading both. If the reader change itself must be reverted, v3 records written meanwhile become unreadable by
the old reader → the reader revert is only allowed after confirming no v3 record exists in any journal still needed
for replay (query: any record whose `ohlcv` is a dict). This is the one irreversible edge; it is why the writer flag
is per-account and off by default.

## 7. What the smoke run must measure before "final" (owner condition)
bytes per record v2 vs v3 on the same account-hour; CAS bytes; journald bytes; `df` delta per day; then the 26-week
projection for 9 and 18 accounts; decision on B (per-record compression) or a larger volume follows from those numbers.
