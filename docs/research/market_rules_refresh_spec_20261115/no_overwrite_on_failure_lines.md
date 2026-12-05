# "No overwrite on failure": exact lines and test seams (queue Q36; 2026-11-15T20:1xZ; read-only)

## Where the overwrite happens
- `services/markets/rules.py` 43-47: on any exception from `fetch_rules`, `fetch_and_cache` builds
  `MarketRules(v, cs, native, False, meta={"error": "FETCH_FAILED", ...})` and **always** calls `cache_upsert(exec_db, r)`.
- `services/markets/cache_sqlite.py` 46-54: `upsert` is `INSERT … ON CONFLICT DO UPDATE SET updated_ts, rules_json` with
  `updated_ts = time.time()` — the failure row replaces a valid row and resets its timestamp.
- Consumer: `paper_cash_entry._cached_rules` 95-101 refuses `active is not True` → every sized BUY refuses from the
  failed refresh onward, not from TTL expiry. (Live path consumers: `rules.get_rules` 50-57 and `validate` 91+ use the
  same cache; out of scope for this change.)

## Minimal change (paper path only; keeps live behaviour)
1. `rules.py`: `fetch_and_cache(..., *, paper_coinbase_precision=False, keep_valid_on_failure=False)`. When
   `keep_valid_on_failure` is true and the fetch raised: do **not** upsert; return the failure `MarketRules` so the
   caller can report it; record the attempt in `market_rules_refresh_status` (new table, `cache_sqlite.py`: `venue,
   canonical_symbol, attempted_ts REAL, ok INTEGER, reason_code TEXT, consecutive_failures INTEGER`) via a new
   `record_refresh_attempt(exec_db, venue, cs, ok, reason_code)`. On success: upsert as today and reset
   `consecutive_failures` to 0.
2. `scripts/refresh_market_rules.py` 115: pass `keep_valid_on_failure=True` in `--paper-state-dir` mode only; the
   result row already distinguishes `ok` false; add `consecutive_failures` and `last_success_ts` to the JSON output
   so the refresh service can write `rules_refresh.json` from it.
3. No change to `_cached_rules`, `is_fresh`, `get_rules`, `validate`.
Reason codes stay a fixed vocabulary (`fetch_failed`, `unsupported_venue`, `precision_scope`); provider text is never
stored (the existing `meta.detail` on the inactive row already leaks `f"{type(e).__name__}:{e}"` into the cache in
the legacy path — note for the live-path hygiene list, not changed here).

## Test seams (existing fixtures reused)
- `tests/test_refresh_paper_market_rules.py` already parametrises an `inactive` result (`replace(result, active=False,
  meta={"error": "FETCH_FAILED"})`, lines 135-150) by monkeypatching the fetch; the new tests sit beside it:
  (a) valid row present, fetch raises → row unchanged (same `updated_ts`, same `rules_json` hash), status row
  `ok=0, consecutive_failures=1`; sizer still sizes while within TTL (`prepare()` from `test_paper_cash_entry.py`);
  (b) no row present, fetch raises → still no usable row (`market_rules_missing_or_ambiguous`), status row written;
  (c) two failures then success → `consecutive_failures` 2 then 0, `updated_ts` advanced;
  (d) legacy mode (`keep_valid_on_failure` default False) unchanged: inactive row written (existing test keeps
  passing — the fail-before/pass-after split is on the flag).
- Fail-before: (a) fails today because the row is overwritten (assert on `updated_ts` equality).
- `tests/test_market_rules_validation.py::test_validate_blocks_inactive` guards the live path and must not change.

## Error vocabulary from the fetch path (queue Q42; 2026-11-15T20:3xZ; `fetch_coinbase_ccxt.py` 7-80 read whole)
`fetch_rules` **returns** an inactive `MarketRules` (never raises) for: `CCXT_NOT_AVAILABLE` (import), `NOT_FOUND`
(symbol absent after a successful `load_markets`), `PRODUCT_IDENTITY_MISMATCH`, `UNSUPPORTED_PRECISION_MODE`,
`INVALID_PRODUCT_INCREMENT`; and an active/inactive record reflecting Coinbase's own `status`/`trading_disabled`
otherwise. The only **exception** path is `ex.load_markets()` (line 15: network/HTTP/parse), which `fetch_and_cache`
turns into the `FETCH_FAILED` inactive row.
Therefore the "keep the valid row" rule applies to the **exception** path only (transport). A returned inactive
record is Coinbase's or the adapter's statement about the product and must be written (fail closed), including
`NOT_FOUND` and `INVALID_PRODUCT_INCREMENT` — they are not transient. Status reason codes: `transport_failed`
(exception class name only), else the `meta.error` value, else `product_inactive`, else `ok`.
Two more facts for the task card: `load_markets()` downloads the whole Coinbase market list for every symbol call
(three to nine full loads per refresh cycle — acceptable at 2 h, wasteful; one load per cycle shared across symbols
is a cheap improvement), and the ccxt instance has no explicit `timeout` and is never `close()`d; the refresh service
should set `timeout` (ms) and close it, as the publisher does.
