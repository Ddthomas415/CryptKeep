# F2 evidence report: Coinbase EUR daily candles for the 25-symbol mandate (read-only)

Date: 2026-12-02. Author: Claude. Owner exception F2 (one-time D2/D4 exception, daily only, at most 500 requests).
Data only: no returns, screening, backtest or trading. Nothing here is economic evidence.

## Acquisition
- Code: `scripts/research/fetch_coinbase_listing_dates.py` sha256 8c1479279059a2a23d5d9216c3cd1bfcfbd2213ab70b12507fad8d242ed3c5a5 (ENTR-CB-1 Step B plus an additive `full-history` mode; lines 1-268 unchanged). Independent review: ACCEPT AFTER LISTED FIXES (B1: no repeat of the products request on resume), fix re-checked: ACCEPT. Tests: 44/44 (28 existing + 16 new).
- Universe: `config/candidate_universe.yaml` sha256 2ae33fcbea648ee55315ebbe10cb312cb4a058aa675bce0de80aa59be9a07bd6 (25 bases: tier1, tier2, watchlist).
- Run: 2026-12-02 14:14:48Z to 14:16:01Z (9:14-9:16 AM EST), one uninterrupted invocation from the owner's Mac VM, Python 3.10.12.
- Requests: 211 logged (1 products list + 210 candle requests = 14 products x 15 windows); all HTTP 200; no retries, failures, unlogged files or interruptions; minimum gap between request starts 0.34 s; 2,067,691 raw bytes; 211/211 raw-file hashes match `requests.jsonl`. The count covers logged requests; a request interrupted in flight would leave no record (none occurred).
- Window: 300-day windows from 2015-01-01 to 2026-12-01 (last completed UTC day), daily granularity only.

## Eligible EUR products (one /products snapshot, 2026-12-02: 847 products, 87 EUR)
14 of the 25 mandate bases have a Coinbase EUR product:

| Product | Status today | First candle | Last traded day | Candle days | Traded days | Zero-volume runs (no trades) |
|---|---|---|---|---|---|---|
| BTC-EUR | online | 2015-04-23 | 2026-12-01 | 4,241 | 4,238 | 2015-04-25..26; 2016-07-12 |
| LTC-EUR | online | 2017-05-22 | 2026-12-01 | 3,481 | 3,477 | 2017-05-26..29 |
| ETH-EUR | online | 2017-05-23 | 2026-12-01 | 3,480 | 3,478 | 2017-05-27..28 |
| XRP-EUR | online | 2019-02-26 | 2026-12-01 | 2,836 | 1,932 | 2021-01-20..2023-07-12 (904 days) |
| LINK-EUR | online | 2020-07-21 | 2026-12-01 | 2,325 | 2,325 | none |
| FIL-EUR | online | 2020-12-09 | 2026-12-01 | 2,184 | 2,184 | none |
| MATIC-EUR | delisted, trading_disabled | 2021-03-11 | 2025-10-14 | 2,092 | 1,679 | 2025-10-15..2026-12-01 (413 days, after delisting) |
| ADA-EUR | online | 2021-03-18 | 2026-12-01 | 2,085 | 2,085 | none |
| DOGE-EUR | online | 2021-06-03 | 2026-12-01 | 2,008 | 2,008 | none |
| DOT-EUR | online | 2021-06-16 | 2026-12-01 | 1,995 | 1,995 | none |
| SOL-EUR | online | 2021-06-17 | 2026-12-01 | 1,994 | 1,994 | none |
| AVAX-EUR | online | 2021-09-30 | 2026-12-01 | 1,889 | 1,889 | none |
| ATOM-EUR | online | 2021-11-03 | 2026-12-01 | 1,855 | 1,855 | none |
| UNI-EUR | online | 2021-11-03 | 2026-12-01 | 1,855 | 1,855 | none |

Today's flags for the 13 online products: trading_disabled, cancel_only, post_only, limit_only and auction_mode all false; min_market_funds 0.84 EUR (XRP-EUR: 1 EUR).

**No EUR product (11):** APT, ARB, BNB, BONK, INJ, JTO, OP, PEPE, PYTH, SUI, WIF.
POL-EUR (the mandate's noted MATIC successor) was not fetched: POL is not in the universe file; mapping it is an owner decision.

## Missing periods and timestamp integrity
- No calendar day is missing between any product's first and last candle: Coinbase returns a candle for every day.
- Days without trades are returned as flat zero-volume candles (open = high = low = close). They are listed above and are not tradable prices (Research Brief rule 4: no price filling).
- Every candle time is exactly 00:00:00 UTC; no duplicate days; every candle lies inside its requested window; low <= open, close <= high on every candle.

## Completeness
- Daily candles only; no hourly data (not authorized).
- Common fully-traded history: the 12 online products other than XRP-EUR overlap with trades on every day from 2021-11-03 to 2026-12-01 (1,855 days). XRP-EUR has trades in that span only from 2023-07-13; MATIC-EUR ends 2025-10-14.

## Historical eligibility limitations
- One /products snapshot shows today's listing and flags only. It did return delisted MATIC-EUR, but an EUR product removed from /products entirely would be invisible (UNVERIFIED whether any exists).
- Historical status flags (limit-only, cancel-only, post-only, disabled) are not recoverable from candles; zero-volume runs show no trading, not the reason. XRP-EUR's 904-day run matches the mandate's recorded 904-day XRP suspension gap; MATIC-EUR's last trade matches its recorded delisting (2025-10-14).
- Candles do not show spread, depth or executable size; F3's 0.90%-per-side stress remains a modelled hurdle, not execution evidence.

## Files
`requests.jsonl` (append-only log), `raw/` (211 response bodies), `state.json`, `results.json`, this report, `SHA256SUMS`.
Nothing else was requested, computed or changed.
