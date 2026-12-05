# E1 v5 public collector, Step 1 package (offline build)

Date: 2026-12-01. Author: Claude. Risk: HIGH (financial research methodology).
Bot relation: STANDALONE (public market data only; no bot, runner, order or account path).
Registration: `../PREREGISTRATION_v5_EUR_20261201.md`, frozen by the owner on 2026-12-01 at sha256
1c26104e4fe508e4a97be908b68e432c86c3d149788933ad982d8c6d207e1c9b.

**Status: Step 1 only, offline. Nothing installed, enabled or run against Coinbase.**
Owner, 2026-12-01: "Approved: proceed with Step 1 (offline build only) under defaults D1–D5, followed by an
independent review and a hashed package for my inspection." Step 2 (server install), Step 3 (live requests),
commits, pushes and 24-hour paper-run staging each need a separate authorization.

## Files
| File | Purpose |
|---|---|
| `e1_collector.py` | One UTC day for BTC-EUR, ETH-EUR, BTC-USD, ETH-USD. Stores every response body exactly as received, with a receipt (request/initiation and receipt times on the collector clock, HTTP status, selected headers, sha256). Decides nothing about qualification. |
| `e1_eval.py` | `validate`: validation days and data health (no costs or fills). `analyze`: the single end analysis over the 56 study days. Applies every v5 rule from the raw files; never trusts the collector's own notes. |
| `cryptkeep-e1-collector.service`, `.timer` | Daily start at 00:00:00 UTC (7:00 PM EST), `Type=exec`, DynamicUser, StateDirectory `cryptkeep-e1`, no catch-up. |
| `test_e1_collector.py`, `test_e1_eval.py` | 87 offline tests: virtual clock, simulated endpoints, localhost HTTP only. |
| `test_output_py312.txt`, `test_output_py313.txt` | Test runs on Python 3.12.3 (the server's version) and 3.13.18. |
| `SHA256SUMS` | Hashes of every file above. |

Standard library only (no new dependencies). `python3 -I` does not put the script's folder on the import path, so the
collector is a single file. Both scripts are deterministic and write output files only with exclusive create.

## How the v5 rules are implemented
| v5 rule | Where |
|---|---|
| Actual T0 = r0 - 0.5 s; within 120 s of 00:00:30 UTC (section 2) | Collector requests at 00:00:30.5, or at once if later; skips a product-day if past 00:02:30.5. `evaluate_product_day` recomputes T0 from the receipt and checks the tolerance and the collector's own record. |
| Arrival at A + 0.5 s, window [A, A + 1 s], response within 5 s, source time in [A - 1 s, A + 5 s] and not after receipt (section 4) | Collector requests at A + 0.5 s. `check_book` applies each condition. |
| T0 and T1 books, same policy with their own anchors (section 4a) | Collector requests at anchor + 0.5 s. `check_book` for each. |
| Clock synchronized at T0 and T1 (section 4, condition 5) | `clock_T0.json`, `clock_T1.json`; `check_clock`. Unknown status counts as a missing field in validation and excludes the product-day. |
| Product status, five flags, increments, min_market_funds at T0 and T1 (section 5) | Collector metadata thread; `check_meta`. A missing flag or a flag that is not exactly `false` excludes. |
| Coverage [T0, T1]: trade before actual T0, trade after T1, every ID between, no conflicting duplicates (section 5, change 2) | `check_coverage`. Also excludes a held trade timed inside [T0, T1] whose ID lies outside the boundary IDs. |
| Trade fetch: start T1 + 60 s, older pages by `after` cursor, newest page at most every 60 s, 3 attempts x 5 s, all received by T1 + 30 min (change 1) | Collector `Day.trades`; `check_coverage` re-checks start time, attempts and deadline from the receipts. |
| Book requests 0.5 s after their anchor (changes 3 and 4) | Collector `Day.books`. |
| Validation: section 4/4a fields, section 5 coverage, byte-identical replay (v5 section 7); complete books (v3 section 7) | `validate`: a day passes only if, for all four products, every section 4/4a field is present, coverage is complete, the T0, A and T1 books and the T0 and T1 metadata arrived complete and well formed (HTTP 200, parseable, non-empty, ordered, not crossed, right product and URL), receipt hashes match and the run ended without thread errors. It normalises each day twice from disk, compares bytes and reports the normalised sha256 and, per product, `would_qualify`. |
| Sizing, limits, rejection, taker walk, T1 fallback, depth exclusions (v3 section 5) | `event`. q = floor_to_base_increment(500 / mid0) on the T0 metadata. |
| Fill scenarios: strict trade-through (primary), queue-inferred, optimistic; prints strictly between A and T1 (v3 section 6) | `event`. Trade `side` = maker side (v5 section 5) is used only by the queue scenario. |
| Cost formula and fees: maker 25, taker 50 bps; 90 bps taker reporting sensitivity (v3 section 8, v5 section 3) | `cost_bps`, `event`. The 90 bps sensitivity changes every taker leg (baseline and T1 fallback); the maker fee is unchanged. |
| Day-block bootstrap: 10,000 resamples; blocks 7, 3, 14; seeds E 20261201, U 20261011; empty resample -> INCONCLUSIVE; -10 bps rule; >10% exclusions DEGRADED, cannot be MAKER SUPPORTED (v3 section 2, v5 section 6) | `bootstrap`, `analyze_panel`. |
| Reporting list (v5 section 6), fill envelope f = 0 / f = 1 (v3 section 8), Panel U Monday subset (v3 section 2) | `analyze_panel`, `monday_subset` (needs a ledger file; reported "NOT PROVIDED" otherwise). |

## Owner defaults applied
- D1: clock sync read from the kernel with a read-only `adjtimex` call (STA_UNSYNC clear and state not TIME_ERROR).
  `timedatectl` is recorded as secondary evidence only. The service sets neither `ProtectClock=` nor
  `SystemCallFilter=`, which could block the call.
- D2: analysis script built now (`e1_eval.py analyze`), to be hashed before study day 1.
- D3: the collector keeps running; the day after a mechanical validation pass is study day 1.
- D4: no alerting; a read-only status check after each validation day, then only weekly data-health counts.
- D5: 50 book levels per side.

## Implementation choices v5 leaves open (fixed here; changing any needs owner approval)
1. Book requests: one attempt each, no retry (a retry would usually fall outside the 1 s initiation window).
2. Metadata: requested at actual T0 + 0.5 s and T1 + 0.5 s; up to 3 attempts (5 s each, 1 s pause); qualifies only if the
   first good response was initiated within 60 s of its anchor.
3. "Failed request": any transport exception or timeout, a body shorter than its declared length, a response over
   5 s, HTTP status other than 200 (redirects are not followed; proxies are not used), a body over 8 MiB, or a body
   that is not a JSON list of trades each with an integer `trade_id`, a `Z` UTC time, a `buy`/`sell` side and string
   price and size. The evaluator additionally requires price and size to be positive decimals.
4. Trade pages: 1000 trades per page; at most 300 older pages per product-day (more stops the fetch and excludes).
5. Pacing: at most one Exchange-host request per 150 ms across all threads (Coinbase public limits are CLAIMED from
   documentation, not re-checked).
6. Pause between failed attempts: 1 s.
7. Validation "coverage works" is read strictly: every product-day of every validation day must have complete
   coverage; the run must end without thread errors. Under owner decision D6 every product-day must also fully qualify
   (below).
8. Bootstrap: Python `random.Random(seed)`; block starts uniform over the 56 days; each resample truncated to 56 days;
   95% interval = linear-interpolated 2.5th and 97.5th percentiles of non-empty resample means (v1-v5 do not name the
   interval method). Each block length uses a fresh generator with the panel seed.
9. Queue scenario: Q_A is the displayed same-side size at exactly the limit price in the arrival book (0 if the level is
   absent but within the displayed range); unavailable if the limit is beyond the 50 displayed levels.
10. (Registered by v3 section 4, not a choice:) post-only rejection forces f = 0 in all three scenarios.
11. A non-overlapping later newest page is not bridged by forward paging; the resulting gap excludes (accepted
    non-blocking note 2 of the v5 re-check).
12. Stricter than registered, fail-closed: a held trade timed inside [T0, T1] whose ID lies outside the boundary IDs
    excludes (`ORDER_ANOMALY`); a locked book (best bid = best ask) counts as crossed; a stored response whose URL is
    not the expected one for its product and kind excludes (`URL_MISMATCH`).
13. The T0 book request runs in its own thread, so a slow T0 response cannot delay the arrival request (A and T1 are
    scheduled from the T0 initiation time).

## Owner decision D6 (2026-12-01: "D6 = Yes")
A validation day passes only if all four product-days fully qualify under every product-day rule: the three books
(initiation window, 5 s response, source-time band, not after receipt, complete and well formed), clock synchronized at
T0 and T1, T0 within 120 s, metadata status, the five flags and the product rules at T0 and T1, receipt hashes, URLs
and complete [T0, T1] coverage. Not included: the per-order checks that need the order size q (q > 0,
min_market_funds, arrival and T1 depth for q, limit on quote_increment), because v5 section 7 computes no costs or
fills during validation. Validation therefore fails and restarts if, for example, the clock is never synchronized or the
arrival books are stale; thin EUR data may make that happen more often (accepted by the owner).

## Evidence classification
- SHOWN (this workspace): 87/87 tests on Python 3.12.3 and 3.13.18; `systemd-analyze verify` rc 0 on systemd 255;
  the read-only `adjtimex` call works unprivileged in the cloud container (it reports that unsynchronised container
  as not synchronized, as expected).
- UNVERIFIED until Step 2/3: `adjtimex` inside the server's DynamicUser sandbox; DNS/TLS from that sandbox to
  api.coinbase.com (the Monday observer only proved the Exchange host); real response shapes for the EUR products;
  the meaning of `pricebook.time` on EUR books; EUR trade-ID contiguity; real exclusion rates; whether Coinbase sends
  chunked responses; whether the kernel sync reading agrees with `timedatectl` on the server (the kernel flag can
  differ from systemd's NTPSynchronized, e.g. under chrony without rtcsync; the Step 2 precheck compares both).
- The tests use a simulated venue whose response shapes follow saved real responses (Advanced Trade
  `product_book` with `pricebook.time`, Exchange trades with `CB-AFTER`/`CB-BEFORE`); they do not prove live behaviour.

## Independent review (2026-12-01)
Verdict ACCEPT AFTER LISTED FIXES: B1 (an exception in the network call could end a worker thread, skipping retries
and the record of the attempt) and B2 (validation could pass with every book malformed or no metadata). Both fixed:
the transport records every exception and short body as a failed attempt, the collector converts any transport
exception into a recorded attempt, and validation requires complete books and metadata. Also fixed from the
non-blocking notes: slow T0 delaying the arrival request; trade/book/metadata URL identity; no redirects or proxies.
Owner, 2026-12-01: "accept the three minor README items as-is". Accepted as is (non-blocking): the analysis does not itself check that `--start` follows the validation pass or that
script hashes stayed constant (the hashes are in every run.json and report); an exit code of 2 leaves the unit
"failed" (the 24 h package's tolerance of that is UNVERIFIED); DNS has no separate time bound (fails closed).

## Step 2 (not authorized): install outline
Prechecks: `/usr/bin/python3` is 3.12.x; CA bundle; free space on /var above 5 GiB; unit names and `/opt/cryptkeep-e1`
absent; empty job queue; a transient unit with this service's sandbox runs the collector's own
`kernel_clock_state()` and must return `synchronized: true`, recorded beside `timedatectl`; a second transient unit
with the same sandbox resolves api.coinbase.com and api.exchange.coinbase.com and completes a verified TLS handshake
with each (no HTTP request is sent, so no market data is requested).
Install by hash: `/opt/cryptkeep-e1/e1_collector.py` and `e1_eval.py` (0644 root), both units in
`/etc/systemd/system` (0644 root), `systemd-analyze verify`, `daemon-reload`. The timer is not enabled in Step 2.

## Step 3 (not authorized): live collection
`systemctl enable --now cryptkeep-e1-collector.timer`; the first run is the next 00:00:00 UTC.
After each validation day (read-only):
`python3 -I -B /opt/cryptkeep-e1/e1_eval.py validate --root /var/lib/private/cryptkeep-e1 --day YYYY-MM-DD`.
Validation verdict over three consecutive days: pass `--day` three times. Replay evidence: run the same command in two
separate processes (and once more off the server on a copy) and compare each day's `normalized_sha256`.
Rollback: `systemctl disable --now cryptkeep-e1-collector.timer`; remove the units and `/opt/cryptkeep-e1` only with
approval. Collected data is never deleted without approval.
