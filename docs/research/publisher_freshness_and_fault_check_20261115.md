# Publisher freshness, fault path and log volume (queue Q33; 2026-11-15T20:0xZ; read-only)

Read: `system_status_publisher.py` 17, 123-231; `group_a_quote_publisher.py` 23-66; `paper_snapshot_quote.py` 12, 62;
`run_group_a_quote_publisher.py` 38-43; `group_a_observations.py` 175-177. Nothing run.

## 1. Correction to BA-57 (O-191, mine)
BA-57 (session 18) said the publisher "exits on the first unhandled fetch error … one transient HTTP or parse error ends
the process". Reading the whole of `fetch_status` (123-231): every `fetch_ticker` call is inside a per-symbol
`try/except Exception` (183-218) and the venue block is inside another (175-230); exceptions become
`venues[v] = {"ok": False, "error": …}` and the function returns normally. `project_snapshot` (23-51) never raises on
payload shape. What can escape `publish_once` is file I/O only: `NamedTemporaryFile`, `json.dump(allow_nan=False)`
(a non-finite value that passed `assess_paper_quote`, which it should not), `os.replace`. So: **an HTTP or exchange
error does not end the publisher; a disk/permission error does.** BA-57 severity: LOW (disk I/O; the same fault
class as F7 disk-full), unchanged for the watcher until its fetch path is read the same way. The draft test
`test_ba57_publisher_loop_survives_one_fetch_error` injects `OSError` into a stubbed `fetch_status`, which is the
file-I/O class, so its fail-before result stands, but its name and docstring overstate the trigger; both corrected.
Standard violated: "verify a consequence in the code before assigning it a severity" — I read the loop, not the fetch.

## 2. Freshness constants, cross-checked
| Constant | Value | Where |
|---|---|---|
| publisher poll | 2 s | `DEFAULT_POLL_INTERVAL_SEC` |
| quote max age (accounts and watcher) | 5,000 ms on both `snapshot_ts_ms` and received time | `paper_snapshot_quote.MAX_AGE_MS`, line 62 |
| per-poll work | sequential `fetch_ticker` for BTC, ETH, SOL with ccxt `enable_rate_limit=True`; ccxt's default HTTP timeout (10 s) applies; `make_exchange` + `close()` every poll | 176-229 |
Consequence (by reading): one slow or hung ticker call (> ~3 s) makes the whole snapshot older than 5 s for every
account at once (`stale_quote` → BUY refused, exits pending under R12) and the watcher raises nine `quote_stale`
findings (BA-61 delivery delay). Snapshot `ts_ms` is the fetch start, so three sequential fetches already consume part
of the 5 s budget. **BA-68 (LOW/MEDIUM at commissioning): the freshness budget (5 s) is tight against the publisher's
own worst case (3 sequential HTTP calls, 10 s timeout each, exchange object rebuilt every poll).** Options for Codex:
an explicit `timeout` ≤ 1,500 ms on the exchange, fetch the three tickers concurrently or via one `fetch_tickers`
call, reuse the exchange object across polls, or stamp `ts_ms` per tick (already present as `tick.ts_ms`; the reader
checks `snapshot_ts_ms` and `received`). F4's "cut the network for 10 min" will show the refusal side; a slow-but-up
venue is the untested case — add it to F4 as F4b.

## 3. Log volume — BA-67 (LOW; storage)
`fetch_status` prints, every poll: the venue header, the mapped symbol, the **raw ticker JSON with `indent=2`** per
symbol, and a success line (177-215). At 2 s polls that is roughly 2.3 KB per poll ≈ **100 MB/day of stdout per
publisher** into journald (estimate from a representative ccxt Coinbase ticker: 677 B indented × 3 + lines). journald's
default cap (10% of the filesystem, max 4 GB) bounds it but it churns the journal continuously and competes with the
decision journals' disk (BA-59). Fix: no prints under the Group A entrypoint (a `quiet` flag or logger at DEBUG), and
a `LogRateLimitIntervalSec`/`LogRateLimitBurst` line in the publisher's drop-in. Add to the BA-59 measurement task
(journald bytes per day).

## 4. Watcher half of BA-57 (queue Q34; 2026-11-15T20:0xZ)
The watcher has no network path: `observe_group_a_cycle` (`group_a_watch_cycle.py` 152-200) reads status files and
copies each account's `intent_queue.sqlite` read-only; `OSError` on the release root yields an empty observation
(178-179), an unusable queue reader is recorded per scope and skipped (191-193). A `fault` outcome comes only from
`group_a_summary_delivery` when the cursor image (the watcher's own SQLite ledger) cannot be opened/staged/
acknowledged (`fatal=True` on `ValueError/sqlite3.Error/OSError` around the cursor, 115-135); `run_cadence` then
returns 1, and also on `cursor_unavailable`/`cursor_capacity`. So the watcher exits on **its own cursor store's I/O
faults and on an invalid clock/roster**, never on an account's missing or locked state. Same LOW class as the
corrected publisher: local I/O, the F7 family, restart by R2 once built. BA-57 now reads: "publisher and watcher exit
on local file-I/O faults of their own stores; R2 restart is the recovery; no HTTP trigger."
