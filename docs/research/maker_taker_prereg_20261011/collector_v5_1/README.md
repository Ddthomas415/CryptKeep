# E1 collector package v5.1 (amendment 1)

Date: 2026-12-05. Author: former research AI. Risk: HIGH (background job on the host). Status: READY_FOR_INDEPENDENT_REVIEW.
Bot relation: STANDALONE (public market data only).
Registration: `../PREREGISTRATION_v5_EUR_20261201.md` plus `../PREREGISTRATION_v5_AMENDMENT_1_20261205.md`.

Differences from `../collector_v5/` (diff it to check):
- `e1_collector.py`: `PAGE_CAP` 300 -> 2000 and `VERSION` e1-collector-v5-1 -> e1-collector-v5-2. Nothing else.
- `test_e1_collector.py`: the fake venue caches parsed trade times and has an adjustable `page_size` (default 1000, the exchange maximum); new test `test_page_cap_allows_busy_day` (5-trade pages, about 366 older pages needed; must end BOUNDARIES_HELD with more than 300 older pages).
- `e1_eval.py`, `test_e1_eval.py`, service and timer: byte-identical to v5.

Evidence:
- Fail before: the new busy-day scenario run against the v5 collector stops with `PAGE_CAP` at 300 older pages (reproduces the 2026-12-05 failure mode).
- Pass after: 88 tests OK on Python 3.12.3 (the host's version) and 3.13.18: `test_output_py312.txt`, `test_output_py313.txt` (each records the file hashes and command).
