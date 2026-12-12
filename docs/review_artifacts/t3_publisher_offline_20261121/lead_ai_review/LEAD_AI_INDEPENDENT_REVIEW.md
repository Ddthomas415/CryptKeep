# T3 paper quote publisher patch: independent review (Claude, Stream B)

**Verdict (source only): RETURNED for one required change (R1) for `t3.patch` sha256 fd91b0178196e9d6f64b040fa1eb6e57312448edfea3e1ae54d6648f7d2ecaa4.**
Everything else in the card is verified offline. Not host acceptance, merge or commissioning.
Review ran 2026-11-22T01:05Z to 01:12Z (UTC) in the disposable cloud Linux workspace (Python 3.12.3, pinned venv incl. ccxt 4.5.48, pytest 9.2.0),
as a non-root user. Fake exchanges only: no exchange calls, installs, host or service actions, implementation edits, merge or trading.

## Inputs verified (SHOWN)
- Packet `SHA256SUMS` 7/7 OK on the Mac and after transfer.
- Base: a fresh tree built from the 14,634 blobs of `git ls-tree -r a167d88c6`, each blob hash checked. All 6 modified files' pre-image
  blob ids match a167d88c6; the new `tests/test_t3_publisher_failures.py` is absent at base; `git apply --check` clean, then applied.

## Results (SHOWN; receipts in this folder)
| Check | Base | Patched |
|---|---|---|
| Codex's focused selection (7 regression modules, `test_t3_publisher_failures.py`, 3 drafts) | 142 passed, 3 drafts failed (new tests absent) | **152 passed**, matching `focused.xml` |
| New T3 tests copied onto base | 7 failed (4 on the missing session API, 3 on the base stub's missing `id`, not a stale-trade demonstration) | 7 passed |
| Drafts: BA-57 (renamed), T3 no-stdout, T3 bounded timeout | 3 failed (no timeout passed; stdout; exit on first I/O error) | 3 passed |
| Regression: every test file importing a touched module (30 files) | 677 passed | 677 passed; zero status changes |
| Isolation and freshness probe (`isolation_freshness_probe.py`, fake exchange) | see R1 | see R1 |

## R1 (MEDIUM, required change): one market's failed fallback blanks all markets (regression vs base)
In the per-symbol loop any exception runs `_discard(clients, v)` and `break`. Rows for later markets that the batch call already returned
are therefore never processed. Probe, with BTC absent from the batch and its single-symbol fetch failing:
| Case | Base a167d88c6 | Patched |
|---|---|---|
| A: BTC fallback raises `RequestTimeout` | ETH, SOL published | **nothing published**, venue error `RequestTimeout` |
| B: BTC fallback raises `BadSymbol` | ETH, SOL published | **nothing published**, venue error `BadSymbol` |
| C: full batch (control) | all three | all three, one batch call |
Consequence (by code, offline): `publish_once` replaces the whole snapshot each poll, so ETH and SOL accounts see a missing quote that poll.
If the failure persists (a market the batch keeps omitting whose single fetch keeps failing), all three markets stay dark, every account
refuses BUYs, and the client is rebuilt every poll. Fail-closed but an availability regression from a single-market fault.
Codex's tests cover only successful fallback and a malformed batch row (`continue`), not a failing fallback.
Suggested shape (Codex to decide): after a fallback exception, discard the client and issue no further single requests (keeps the
no-fan-out property), but still process the remaining rows already present in `batch`. Add a test for cases A and B.

## Task card, item by item
| Card item | Evidence | Status |
|---|---|---|
| (1) client once per process, rebuilt on error | `publisher_session` keeps one client per venue in a `ContextVar`; `_discard` on any error; standalone calls close their own client | SHOWN (tests + probe) |
| (1) timeout ≤ 1,500 ms | `make_exchange(..., timeout=1500)`; factory refuses non-int or ≤ 0 (bool refused) | SHOWN |
| (1) one `fetch_tickers` with per-symbol fallback | one batch call; `NotSupported` or missing rows fall back to single fetches | SHOWN, except the R1 isolation defect |
| (1) `close()` on shutdown | session `finally` closes all clients; SIGTERM mapped to `KeyboardInterrupt` → exit 0 | SHOWN (by code; test asserts close) |
| (1) snapshot `ts_ms` = earliest tick | `min(tick ts_ms)`; batch rows dated at request start, single fetches at their own start. Probe D: a 1.2 s batch shows 1.2 s age (base: 0, stamped after the call), so the patch is stricter | SHOWN |
| (2) quiet under the Group A entrypoint | prints removed from `fetch_status`; `publisher_session(quiet=True)`; no-stdout draft passes | SHOWN |
| (3) count `OSError`, log one line, exit 1 after 5 | 4 failures, success resets, 5 failures → 1 on call 10; one warning line per failure | SHOWN |
| (3) watcher cursor I/O | not changed; README gives the reason (would change unrelated failure policy). Card allows "else note" | NOTED, acceptable |
| (4) journald lines | `LogRateLimitIntervalSec=30s`, `LogRateLimitBurst=50` in the `[Service]` section of the publisher and watcher drop-ins only | SHOWN (rendered text) |

## Failure matrix
| Card failure | Evidence |
|---|---|
| One slow ticker | Slow batch or slow final single fetch → snapshot stale, `project_snapshot` publishes nothing (Codex test). A *failing* slow fallback triggers R1 |
| All tickers slow | Probe E: batch unsupported + 3 fallbacks of 1.4 s → snapshot 4.2 s old at write, still accepted (< 5 s), ~0.8 s left for readers. Fail-closed beyond that by the reader's 5 s rule; per-request timeout is not a poll deadline (README states this) |
| Exchange constructor fails | first poll empty, later polls rebuild and recover (Codex test) |
| Snapshot dir read-only | 4 failures continue, 5 exit 1 (Codex test + BA-57 draft) |
| Rate-limit 429 burst | failed batch → empty poll, no single-request fan-out (Codex test). No real 429 measured |

## Logging receipt
Reused, not contradicted: `logging.txt` (300 synthetic polls, 3 markets, 600 s: 183,600 bytes of stdout/stderr before, 0 after). The
author notes the measured candidate predates the final malformed-row-only edit; that branch is not reached with valid inputs, and the
no-stdout draft passes on the submitted patch. Synthetic process output only; journald volume not measured.

## Not verified (named)
Real Coinbase batch behaviour (whether `fetchTickers` returns all three markets, key format, real 429 handling); real latency; journald
volume; systemd behaviour. Integration with T1 and T2: all three patch the same `render_group_a_policy` function, so the drop-in text must
be re-checked after merge.
