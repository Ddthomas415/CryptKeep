# Branch V — first regular production run (2026-12-12)

- **Collector:** the timer started the service at 02:30:00 UTC (9:30 PM New York). There was no SSH session at the time: my last session closed 02:28:05Z and the next opened 02:32:45Z. Finished 02:34:52Z: **24 entries, 0 failures**, run `raw/2026-12-12/run_023000Z`.
- **Flow cursor continuity:** the run started at block 26,608,853 (the cursor saved by the 2026-12-11 19:01Z run) and finished at 26,611,104, with 120 logs and no backlog. The new cursor is 26,611,105, so there is no block gap.
- **Identity register:** no changes (0 rows added).
- **Next runs:** integrity check 2026-12-12 06:00 UTC; collector 2026-12-13 02:30 UTC.
- **Not yet verified:** the first timer-driven integrity check (06:00 UTC). The 2026-12-11 check was started by hand. A read-only verification is scheduled for 06:15 UTC.
- **Test artifact:** I ran `branchv_check.py` once against an empty scratch root, `/tmp/bvcheck_dryrun_nonexistent`, on the server. That created a small `check_status.json` and an empty `registers/gaps.jsonl` there. Production data was not touched, and the files are left in place.

## Addendum: first timer-driven integrity check (verified 2026-12-12 06:15Z)
- **Run:** the timer started `cryptkeep-branchv-check.service` at 06:00:00 UTC; it finished at 06:00:02 and the unit is not in a failed state.
- **Result:** 2026-12-11 COMPLETE (yesterday); 2026-12-12 COMPLETE so far; 2 of 2 days complete; **0 integrity errors** (every stored file re-hashed, decompressed and parsed).
- **Gaps:** `registers/gaps.jsonl` has no entries.
- **Next runs:** collector 2026-12-13 02:30 UTC, check 06:00 UTC.
