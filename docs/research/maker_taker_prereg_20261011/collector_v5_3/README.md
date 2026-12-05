# E1 collector package v5.3 (amendment 2, revision 1: disk guard repair)

Date: 2026-12-05. Author: former research AI. Risk: HIGH (background job on the host). Status: READY_FOR_INDEPENDENT_REVIEW. Built offline; nothing installed.
Bot relation: STANDALONE (public market data only).
Registration: `../PREREGISTRATION_v5_EUR_20261201.md` plus amendment 1 and amendment 2 (with its "Revision 1" section).
`../collector_v5_2/` is kept unchanged as the record of the package that failed review (work log 2026-12-05T10:56:08Z).

Differences from `../collector_v5_2/` (diff to check):
- `e1_collector.py`: version e1-collector-v5-4; ordinary-write reserve DISK_RESERVE + FINAL_ALLOWANCE, final-write reserve DISK_RESERVE; one charging path `Store._charged_write` for every write including the stop record; `Store.run_end()` writes `run_end.json.partial` and renames it to `run_end.json` only after a complete save; `Day._get` raises DiskGuardStop before sending once the guard has tripped; `run()` uses `store.run_end`.
- `test_e1_collector.py`: five new tests in `DiskGuardTests` (failed final save at open, write, fsync and rename never publishes run_end.json; successful save leaves no partial file; partial stop record charged; final records never below the reserve; no request after a trip at two points); two existing tests tightened to the new reserve.
- `e1_eval.py`, `test_e1_eval.py`, service and timer: byte-identical to v5.2, v5.1 and v5.

Evidence: `test_output_py312.txt`, `test_output_py313.txt` (103 OK each; first line records Python version, file hashes and command; run in a clean copy with hash-identical files). The full suite took about 40 s per Python version there; allow several minutes on slower machines (the 56-day synthetic fixture is the slow part). `demo_review_findings.py` with `demo_review_before_v5_3.txt` (v5.2 package collector) and `demo_review_after_v5_4.txt`; `guardtests_against_v5_3_collector.txt` (new tests against the reviewed collector; scratch folder paths in its tracebacks shortened to `<scratch>/`, nothing else changed). Run the demo from a folder holding the collector under test, `e1_eval.py` and this test module.

Check: `shasum -a 256 -c SHA256SUMS` (run inside this folder).
