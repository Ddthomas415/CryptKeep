# Amendment 2 to the E1 v5 registration (2026-12-05): enforced disk bound

Status: READY_FOR_INDEPENDENT_REVIEW. Built offline only. Nothing installed on the host; E1 timer stays disabled.
Owner approval: "approve" (Fri 2026-12-04, evening New York), in reply to: build the disk guard "offline only. Nothing goes onto the server, and restarting E1 comes back to you as a separate decision." Re-arming E1 is NOT approved by this amendment.
Base: `PREREGISTRATION_v5_EUR_20261201.md` (1c26104e4fe508e4a97be908b68e432c86c3d149788933ad982d8c6d207e1c9b) plus amendment 1 (`PREREGISTRATION_v5_AMENDMENT_1_20261205.md`, aa27c2768dd27bb8b9f3793e92eac64300ed9dc86d46cc4c7e2f9e9eafdccfc4). Every rule in them stands except the addition below.

## Why (work log 2026-12-05T02:06:02Z and 02:08:32Z)
- Independent review of amendment 1 (Lead AI): FAIL for re-arm. With PAGE_CAP 2,000 the only write limit is 2,000 pages x 3 stored attempts x 8 MiB per response per product (62.5 GiB across four products before retries and overhead): capacity exposure, not a forecast.
- Host check SHOWN (read-only, 02:07:56Z): one ext4 filesystem, 30 GB free, no quota, no systemd state-directory quota, LimitFSIZE infinity, shared with `cbp-crypto-edge-collector.service`. Observed E1 use: 5.5, 16 and 45 MB on 2026-12-03..05.

## The change (package `collector_v5_2/`, collector version `e1-collector-v5-3`)
Design: the Lead AI's recommendation (one serialized guard, run-wide byte budget, stop all writers, tests for simultaneous writes and disk-write failure) plus three additions from the former research AI (final allowance for the stop record and run_end.json, injectable free-space reader for tests, fail-safe start).
1. One guard on the single write path `Store._create`, used by every E1 thread. The check and the write happen under one lock, so no two writers act on the same free-space reading.
2. `RUN_BYTE_BUDGET` = 2 GiB per run: every file counts, including bodies of failed attempts and writes that fail part-way.
3. `DISK_RESERVE` = 10 GiB: a write is refused if free space (statvfs `f_bavail x f_frsize`, the unprivileged figure) minus its size would fall below the reserve. Checked before each write, so E1 never writes past it.
4. On the first refusal the guard trips: it writes `disk_guard_stop.json` (reason, sizes, free bytes) and every later write by any thread raises `DiskGuardStop`, which each thread records as a thread error.
5. `FINAL_ALLOWANCE` = 64 KiB held back from both limits so the stop record and `run_end.json` can still be written. `run_end.json` gains a `disk_guard` field (stopped reason, bytes written).
6. If the guard trips on `run.json`, no thread starts and no request is sent. If `run_end.json` itself cannot be written, the process exits with code 3 and the day has no end record.
7. `run.json` records the three new parameters.

## Effect on results
- Validation days: a trip leaves thread errors (or no run_end.json), so `e1_eval.py validate` fails the day under the existing rule (owner decision D6). Evaluator unchanged: 3a37287ee5e533d1d13543138b0ba361f9760b61c231ceb8b1a1262224520b8c.
- Study days (INFERRED from the unchanged evaluator, not tested here): data cut short by a trip fails the existing coverage and book rules (section 3, line 135: incomplete coverage by T1 + 30 min excludes that product's events), so it is excluded, not filled in. This amendment adds no new exclusion rule.
- Sizing: 2 GiB is more than 40 times the largest observed day (45 MB on 2026-12-05). Whether a future busy day stays under it is not known; if it does not, the day stops and is excluded, it does not fill the disk.

## What the guard does NOT do
- It cannot stop other programs (including `cbp-crypto-edge-collector.service`) from filling the disk; it limits what E1 writes and makes E1 stop when free space is below 10 GiB.
- The free-space reading is taken under E1's lock but another program can write between the check and E1's write; the 10 GiB reserve is the margin for that.
- Not a quota. A host-level quota or separate volume would be a separate owner decision.

## Evidence (in `collector_v5_2/`)
- Fail before / pass after, zero free space reported (`demo_zero_free.py`): v5.2 collector writes 86 files, 1,067,524 bytes, rc 0, no stop; v5.3 writes 0 bytes, rc 3, no request sent.
- Fail before / pass after, byte limit at half a normal run (`demo_half_budget.py`): v5.2 writes 1,067,524 bytes against a 599,298-byte limit (over); v5.3 writes 437,996 bytes against 599,377, records disk_guard_stop.json, rc 2.
- Tests: 98 OK on Python 3.12.3 (the host's version) and 3.13 (`test_output_py312.txt`, `test_output_py313.txt`, each with file hashes). Ten new tests in `DiskGuardTests`: defaults; untripped run still passes validation; budget trip stops every writer and fails the day with accounting equal to bytes on disk; reserve trip via injected free space; 16 simultaneous writers (all stop, one stop record, nothing written after it, total within budget); disk-write failure mid-run fails the day; write failure including run_end.json fails the day; trip before start writes nothing; trip before start records the stop when the allowance fits; real statvfs reading.

## Not changed and not authorized
Products, panels, times, tolerances, coverage rules, fees, analysis, decision rule, sample length, data source, PAGE_CAP 2,000, evaluator, service and timer files. No host change.

## Before install (separate owner decision)
1. Independent review PASS by a reviewer who did not write the change (AGENTS.md Trust rule).
2. Package hashes in `collector_v5_2/SHA256SUMS` re-checked on the host after copying.
3. Owner approval to install and re-arm. Install replaces only `/opt/cryptkeep-e1/e1_collector.py`; the three validation days restart with the first collection afterwards (amendment 1, "Validation restarts").

## Revision 1 (2026-12-05T11:31:46Z, after the independent review FAIL at 2026-12-05T10:56:08Z)
Owner approval: "approve" (Sat 2026-12-05 morning New York) to the narrow repair proposed in the work log at 2026-12-05T11:09:10Z. Offline only; re-arming is still a separate owner decision. Package: `collector_v5_3/` (collector version `e1-collector-v5-4`). `collector_v5_2/` is kept unchanged as the review-FAIL record. Pagination, evaluator, validation rules and service/timer files unchanged.
Corrections to the text above (the original lines stay as written):
- Item 3: ordinary writes are now refused if they would leave less than DISK_RESERVE + FINAL_ALLOWANCE free (10 GiB + 64 KiB). Final records (stop record, run_end.json) may use the 64 KiB but never take free space below 10 GiB. The original version let final records go up to 64 KiB below 10 GiB, contradicting "E1 never writes past it".
- Item 4 and the owner report of 2026-12-05T02:23Z: in the original version a trip stopped writes only; a thread kept sleeping and sending requests until its next write (O-228). Now no new request is sent after a trip: the request path checks the guard first and ends the thread. A thread that is asleep at the trip ends at its next scheduled step without sending anything; a request already in flight completes and its data is refused.
- Item 5 and 6: run_end.json is written as run_end.json.partial and renamed only after the write, flush and fsync all succeeded. A failure at any step leaves no run_end.json, so validation fails. In the original version an fsync failure left a readable run_end.json that passed validation (reproduced by the review and again by the author).
- Accounting: every write, the stop record included, goes through one charging path that counts the full size even if the write fails part-way, so the count is never below the bytes on disk (it may be above). A failed stop-record save no longer hides the stop: the guard still refuses later writes.
Evidence (in `collector_v5_3/`): `demo_review_findings.py` replays the review's four scenarios. Against the reviewed v5.3 collector (`demo_review_before_v5_3.txt`): fsync failure rc 3 but day_pass true; count 2,048 vs 2,112 bytes on disk; final record written with free space 1 byte below 10 GiB; 3 requests sent after the trip in this fixture (the review's fixture showed 8, the last 3,657.95 s later). Against v5.4 (`demo_review_after_v5_4.txt`): no run_end.json and day_pass false; count 2,244 vs 2,112 on disk; final record refused; 0 requests after the trip. Full suites 103 OK on Python 3.12.3 and 3.13 (`test_output_py312.txt`, `test_output_py313.txt`). Five new tests; the new guard tests run against the v5.3 collector give 9 failures and 4 errors (`guardtests_against_v5_3_collector.txt`).

## Revision 2 (2026-12-05T11:54:10Z, after the independent review FAIL at 2026-12-05T11:42:42Z)
Owner approval: "a" (Sat 2026-12-05 morning New York), choosing option A in the work log entry of 2026-12-05T11:47:06Z: close the race with a lock, add a deterministic test of the reviewer's thread order and its reverse, then one final review of this change only. Offline only; re-arming is still a separate owner decision. Package: `collector_v5_4/` (collector version `e1-collector-v5-5`). `collector_v5_3/` is kept unchanged as the review-FAIL record. The three fixes verified at 11:42Z, pagination, evaluator, validation rules and service/timer files are unchanged.
Correction to Revision 1 (O-229): "no new request is sent after a trip" was not true in revision 1. The stop check and the request start were not under one lock, so a request that passed the check could start after the trip.
The change: `Store.admit`, a lock taken (a) by the trip when it sets the stop flag, and (b) by each request from its stop check until the transport has read the request's start time (the transport's on_start call, made before any network I/O). The trip therefore falls either before the check (the request is refused, no transport call) or after the start time is read (the request counts as in flight; it may complete, and its data is refused). The lock is never held during network or disk I/O and is released before the caller's own on_start runs. Lock order: the write lock, then the admission lock; requests never take the write lock while holding the admission lock.
The guarantee, as tested: no request whose start time is read after the trip. A request whose start time was read before the trip may complete.
Evidence (in `collector_v5_4/`): four new tests. The reviewer's order (worker paused after the stop check, trip from another thread) now makes the trip wait until the request has started; the reverse order refuses the request without calling the transport; the lock is released when the transport fails before its start time; the lock is not held during a slow response or the caller's on_start. Against the reviewed v5.4 collector, three of the four fail (`admission_tests_against_v5_4_collector.txt`; the refused-after-trip case already passed there). The four tests repeated 50 times: 200 runs, 0 failures (`admission_repeat_x50.txt`). Full suites 107 OK on Python 3.12.3 and 3.13 (`test_output_py312.txt`, `test_output_py313.txt`). The four review scenarios of 10:56Z still give the fixed results (`demo_review_after_v5_5.txt`).
