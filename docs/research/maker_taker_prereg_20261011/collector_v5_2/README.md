# E1 collector package v5.2 (amendment 2: disk guard)

Date: 2026-12-05. Author: former research AI. Risk: HIGH (background job on the host). Status: READY_FOR_INDEPENDENT_REVIEW. Built offline; nothing installed.
Bot relation: STANDALONE (public market data only).
Registration: `../PREREGISTRATION_v5_EUR_20261201.md` plus amendments 1 and 2 in the same folder.
`../collector_v5_1/` is kept unchanged as the record of the package that failed review (work log 2026-12-05T02:06:02Z).

Differences from `../collector_v5_1/` (diff to check):
- `e1_collector.py`: version e1-collector-v5-3; constants DISK_RESERVE, RUN_BYTE_BUDGET, FINAL_ALLOWANCE; `DiskGuardStop`; `free_bytes()`; `Store._create` guarded under one lock (write moved to `Store._write`); `Store.json(..., final=False)`; `run()` writes run.json through `_write_run_json` and stops before any thread if the guard trips there; run_end.json written with `final=True` and a `disk_guard` field; exit code 3 when run_end.json cannot be written.
- `test_e1_collector.py`: module sets `C.free_bytes` to a very large figure for all tests (test machines may have less than 10 GiB free); new class `DiskGuardTests` (10 tests).
- `e1_eval.py`, `test_e1_eval.py`, service and timer: byte-identical to v5.1 (and v5).

Evidence files: `test_output_py312.txt`, `test_output_py313.txt` (98 OK each; first line records Python version and file hashes; command `python3.X -B -m unittest -v test_e1_collector test_e1_eval`, run in a clean copy with hash-identical files); `demo_zero_free.py` and `demo_half_budget.py` with results `demo_before_v5_2.txt` (v5.1 package collector) and `demo_after_v5_3.txt`. Run each demo from a folder holding the collector under test plus this test module.

Check: `shasum -a 256 -c SHA256SUMS`.
