# Simulation readiness audit (Claude, 2026-11-15; queue Q2 and Q15). Self-checked; Codex to verify the source claims.

Bot relation: BOT_RULES. Question: what is implemented, tested, never executed; what prevents a complete end-to-end
simulation; which integration tests are missing; whether it can run in a controlled environment without live
execution; what evidence validates a result; and the concrete route to the first complete, reproducible run.
Sources: the commissioning pack (receipts per R), audit sessions 12-20, `services/control/group_a_account_units.py`
40-120 (unit environment, read today), the unit-composition and provisioning receipts, the frozen spec sections 6-9.

## 1. Three-way status: exists / passed tests / executed
| Component | Code exists | Passed tests (synthetic, Codex-reported) | Ever executed as part of the simulation |
|---|---|---|---|
| Strategy runner with cooldown (R1), capture (R6/R9), cash sizing, Group B slot, 0067 path | yes | yes (R1 77+12; R6/R9 643; sizing 306; Group B 312; 0067 95) | no |
| Paper runner / engine / ledger: lifecycle (R8), stuck exits (R12), freshness (R4 repairs), currency fix | yes | yes (R8 356/93/546; R12 183+8; R4 480/483/241; currency 6 tests) | no |
| Quote publisher (`run_group_a_quote_publisher.py`) | yes | unit renders only | no |
| Market-rules provisioning (`refresh_market_rules.py --paper-state-dir`) | yes | 47 reviewer tests | no (never run against Coinbase) |
| Nine account profiles | yes (candidates) | 9 profile tests | not installed |
| systemd units for accounts (R2) | fragments render; **composition yields 0 units until a backup role exists** | render tests | no |
| R3 watcher | yes (session 18: all eleven conditions) | yes | no; never deployed, never sent an alert |
| R10 heartbeats/backups | pieces (bundle, acquisition, prefix) | yes | no; STOPPED; native run crashed (SIGABRT) |
| Evaluation (R7) | frozen rules + scoring script | 7 unit tests, dry run on replay | no live data yet |

Executed against market data: only replays on the frozen OKX archive (exit parity, exit variants, Codex's historical
comparison). The runner loop has never consumed live hourly candles under the simulation profiles.

## 2. What prevents a complete end-to-end run today (in dependency order)
1. **Market-rules cache per account, refreshed at least every 6 hours.** The sizer refuses every BUY once the cache is
   older than 6 h (`paper_cash_entry._cached_rules`, DEFAULT_TTL_S). The provisioning command is a one-shot foreground
   script; **no timer, service or loop exists to re-run it** (grep of `services/control/group_a_*`: no timer,
   OnCalendar or refresh reference). Codex's 05:15Z receipt lists "6-hour periodic cadence NOT DONE". Without it, a
   run longer than 6 hours makes no new entries and, per the latch, never retries. This is the first hidden
   dependency and it gates even a 24-hour smoke run. Nine accounts x one refresh each per cycle, 2 public GETs per
   coin.
2. **Release layout on a host.** Units assume `/srv/cryptkeep/releases/<release>` with a `.venv`, per-account
   `/srv/cryptkeep/state/<release>/<account>/{runtime/config/user.yaml,data/}` and a `support/publisher` root; the
   publisher refuses any other layout (session 17). A controlled run therefore needs that layout, on the server or on
   a machine with `/srv` created; the Mac in its current form does not qualify.
3. **Quote publisher running and its snapshots reachable by every account.** `read_paper_quote` reads
   `tick_reader.LATEST` under the account's own runtime dir; the composition routes quotes by bind ("config/quote
   binds", `group_a_quote_routing`). Not exercised anywhere.
4. **Profiles installed and a fresh account initialised** (currency fix accepted; first start writes cash/currency/origin).
5. **R2** so that a killed process comes back; today the publisher (BA-57, corrected O-191: file-I/O faults only) and watcher exit on a fault with nothing to
   restart them. For a smoke run this is a risk to accept; for commissioning it is a criterion.
6. **R3 deployed** with a credential mount for the webhook; **R10** per the spec (your decision).
7. Dedicated `cbp-ga-*` service users, root-owned cursor directory for the watcher, credentials under `/run/credentials`.
1a. **Spec for blocker #1 (2026-11-15T19:30Z):** `docs/research/market_rules_refresh_spec_20261115/README.md` (timer per release, fail-closed on time not on first transient error, status+watcher alerts, flock, seven-row failure matrix). HIGH priority; first checklist item.
8. **Disk (BA-59, added 19:1xZ):** the journal projection (56.5-57.8 GiB, nine accounts) exceeds the server's free space; a disk or journal-format decision precedes commissioning, and the smoke run must measure bytes per record.

## 3. Missing integration tests (none require the server; all synthetic)
| Gap | Test to write | Owner |
|---|---|---|
| BA-54 | one run: resolve_slot -> real accounting refresh -> real engine fill of the rotation sell -> consumer fence -> new-coin BUY | Codex (Claude drafts, Q9) |
| cache expiry | advance the clock 6 h 1 s with a fresh signal: sized BUY refused with `market_rules_stale_or_future`, status note recorded; then a refresh and the same signal: not retried (latch) or retried, whichever the spec wants stated | Claude drafts (Q9) |
| BA-57 | publisher loop with one failing fetch: process survives or exits with a recorded reason (decide which) | Claude drafts (Q9) |
| BA-58 | R2 one-stop reaches every account unit; dashboard stop does not (documented) | commissioning F10 |
| runner-publisher handshake | runner under a temp release layout reads a snapshot the publisher wrote; stale snapshot refuses a BUY, allows a sell | Claude drafts (Q9) |
| 0067 under ProtectSystem | first fill writes outcomes under the state dir with a read-only source tree | needs systemd: commissioning F2 |

## 4. Can it run in a controlled environment without live execution? Yes, with three things
- A host with the `/srv/cryptkeep` layout (server, or a Linux VM), one account (breakout-default-btc), the publisher,
  the runner, the paper runner, and a provisioning refresh every 4 hours by hand or by a temporary timer.
- No exchange account, no credentials, no orders: the paper engine fills against the publisher's public snapshot;
  `execution.live_enabled=false`, `live_execution.armed=false` in the profile. Public GETs only (candles, product
  list, quotes).
- Evidence to validate it: status file cadence (decisions each 15 s loop), decision-input archive present and replayable
  (R6), at least one BUY and one exit with ledger rows that reconcile to the cent, the sizing evidence on the intent,
  the quote identity on the fill, the outcomes file under the state dir, and the watcher's status (if deployed).
  Compared against: the spec table (section 3), the profile, and a replay of the archived decisions.

## 5. Route to the first complete, reproducible simulation
| Step | Deliverable | Owner | Depends on |
|---|---|---|---|
| 0 | Owner: R10 decision; approve profiles; approve provisioning runs (public GETs); approve a smoke run | owner | - |
| 1 | Refresh cadence: a timer or loop running the provisioning command per account every <= 4 h, fail-closed, logged | Codex (spec: Claude, Q9) | 0 |
| 2 | Release package on the host (`paper_delivery_review_bundle_20261114`, revision 2) and the `/srv` layout; one profile installed | Codex, server | 0 |
| 3 | 24-hour single-account smoke run: publisher + runner + paper runner + refresh; evidence per section 4 | Codex runs; Claude verifies | 1, 2 |
| 4 | R2 units (restart/stop roster) built and reviewed; R3 deployed with one real alert received | Codex | 3 |
| 5 | Nine accounts; 72-hour commissioning per the pack (F1-F10); independent review | Codex; Claude checks the pack | 4, R10 |
| 6 | Owner's written start approval; official 26-week window; weekly classification (tool ready) | owner; Claude | 5 |
Group B joins after BA-51's fix and the BA-54 test. Estimated: step 3 within 3-4 days of step 0; step 5 complete about
10 days after step 0 if nothing fails commissioning (any failure restarts the 72 hours).

## 5b. Route vs pack reconciliation (2026-11-15T19:34Z)
`route_vs_pack_reconciliation_20261115.md`: per-step gaps, six hidden dependencies (two stop rosters, freeze timing, R3 credential mount, refresh service identity, disk, profile-approval bundle), four written conflicts to resolve, F11 added to the pack.

## 6. Evidence that would validate the result (what "it works" means here)
Section 9's pass criteria, plus: the replay reproduces 100% of archived decisions; ledgers reconcile; fills carry
quote identity; sizing evidence matches the ledger cash; alerts were received for each injected failure; a backup was
restored (R10). A passing synthetic suite, a green status card or a running PID is not any of these.
