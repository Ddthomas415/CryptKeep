# E1 collector package v5.4 (amendment 2, revision 2: request admission lock)

Date: 2026-12-05. Author: former research AI. Risk: HIGH (background job on the host). Status: READY_FOR_INDEPENDENT_REVIEW. Built offline; nothing installed.
Bot relation: STANDALONE (public market data only).
Registration: `../PREREGISTRATION_v5_EUR_20261201.md` plus amendment 1 and amendment 2 (with its "Revision 1" and "Revision 2" sections).
`../collector_v5_3/` is kept unchanged as the record of the package that failed review (work log 2026-12-05T11:42:42Z).

Differences from `../collector_v5_3/` (diff to check):
- `e1_collector.py`: version e1-collector-v5-5; `Store.admit` lock; the trip sets `stopped` under it; `Day._get` holds it from the stop check until the transport's on_start (start time read, before network I/O) and always releases it (on_start or finally). Nothing else.
- `test_e1_collector.py`: version expectation e1-collector-v5-5; four new tests in `DiskGuardTests` (reviewer's thread order; reverse order; release when the transport fails before start; lock not held during a slow response or the caller's on_start).
- `e1_eval.py`, `test_e1_eval.py`, service, timer and `demo_review_findings.py`: byte-identical to v5.3.

Evidence: `test_output_py312.txt`, `test_output_py313.txt` (107 OK each; first line records Python version, file hashes and command; run in a clean copy with hash-identical files, about 40 s each there; allow several minutes on slower machines). `admission_tests_against_v5_4_collector.txt` (the four new tests run against the reviewed collector: 2 failures, 1 error). `admission_repeat_x50.txt` (200 runs, 0 failures). `demo_review_after_v5_5.txt` (the 10:56Z review scenarios, still fixed). Scratch folder paths in outputs are shortened to `<scratch>/`.

Check: `shasum -a 256 -c SHA256SUMS` (run inside this folder).
