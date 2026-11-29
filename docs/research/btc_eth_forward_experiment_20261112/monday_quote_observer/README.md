# v3.3 section 4a Monday quote observer (offline candidate; NOT installed)

Owner authorization PE-02 B (2026-11-29): minimal Monday mode plus one independent review. First target boundary
2026-12-07T00:00:00Z. Installation and timer activation stay conditional on the review PASS, the completed drill and
the existing host authorization. No cost evaluator (out of scope).

## What it is
- `scripts/research/capture_candidate_execution_diagnostic.py --monday-quote --output-root DIR` (sha256 87e142686fed692c4e9bb3e0460daec6e427a043c4b3eae3963563e53cf755ea).
  It reuses the diagnostic's public transport: TLS, explicit CA bundle, no proxy, no redirects, no auth headers, URL allowlist.
- Exactly two GETs per run: `/products/BTC-USD/book?level=1` and `/products/ETH-USD/book?level=1` (a separate allowlist;
  the existing diagnostic's URLs and `capture()` are byte-unchanged). No retries, no private endpoints, no orders.
- The CA bundle is certifi if importable, otherwise `/etc/ssl/certs/ca-certificates.crt`; the basis is recorded.

## Section 4a checks (per asset, per boundary E)
- E = the most recent Monday 00:00:00 UTC at or before start.
- The request must be initiated in [E, E+60 s] and received by E+60 s. The timeout is min(5 s, time left in the window).
  A request that would start after E+60 s is not sent and is recorded as missing.
- One request per asset, so the only response is the first response. One folder per E, created exclusively:
  a second run for the same E refuses before any request. Files are opened exclusive-create, never overwritten.
- Valid HTTP 200, a complete untruncated body, and parseable JSON with top bid and ask finite and positive, ask >= bid
  (a locked book qualifies).
- Source `time` absent: may qualify, with freshness UNKNOWN. Present but malformed or without a UTC designator,
  later than receipt, or more than 10 s older than receipt: does not qualify.
- Records m=(ask+bid)/2, h=(ask-bid)/(2m) and 100h (percent), plus sequence and auction mode.
- Rejected and missing observations are written with their reasons. Minimum coverage (8 distinct weeks per asset) and
  the quote-based sensitivity are judged later from the preserved evidence, not by this tool.

## Evidence per boundary (`<root>/<YYYYMMDDT000000Z>/`, mode 0700)
`NN_intent.json` (written before the request), `NN_raw.bin`, `NN_receipt.json` (exact request and receipt UTC,
monotonic duration, status, allowlisted headers, byte count, SHA-256, freshness diagnostics) and `observation.json`
(verdicts, clock synchronization from `timedatectl` and the timesyncd flag, Python version, source SHA-256,
CA basis, orders_submitted=false, retries=0). Under 10 KB per week.
Exit status: 0 both eligible; 1 evidence written but at least one asset ineligible (SuccessExitStatus); 2 evidence-write
failure; 3 refused (boundary already observed, or Python < 3.11).

## Host deployment (after the drill, the review PASS and host authorization; Hetzner ubuntu-4gb-nbg1-3)
1. Read-only prechecks: /usr/bin/python3 >= 3.11 (3.12.3 observed), certifi importable or system bundle present,
   NTPSynchronized=yes, unit names absent.
2. Install the script to /opt/cryptkeep-monday-quote/ (root:root, dir 0755, file 0644) and verify sha256 87e142686fed692c4e9bb3e0460daec6e427a043c4b3eae3963563e53cf755ea.
3. Install the two unit files, new names only, to /etc/systemd/system (root 0644). Run `systemd-analyze verify`,
   `daemon-reload`, `systemctl enable --now cryptkeep-monday-quote.timer`. Verify NextElapse is the next Monday
   00:00:00 UTC. No manual or test run (a run creates that week's folder).
4. Identity and storage: DynamicUser (transient non-root UID, no NSS account) and StateDirectory
   /var/lib/private/cryptkeep-monday-quote (0700). Nothing is shared with the smoke release, state or polkit policy.
5. Retrieval: copy each week's folder (hash-verified, read-only) into
   `docs/research/btc_eth_forward_experiment_20261112/monday_quotes/`. Last eligible boundary 2027-05-10; copy no
   later than T+48 h = 2027-05-19T00:00Z.
6. Rollback: `systemctl disable --now cryptkeep-monday-quote.timer`, remove the two unit files and /opt copy,
   daemon-reload. The evidence is retained.

## Coexistence with commissioning
Names are outside `cbp-smoke-*` and `cbp-group-a-*`. The run lasts about 1 s at Monday 00:00:00 UTC; the timer-quiet
staging wrapper already waits for any timer due within 420 s. The 2026-11-30 drill is unaffected (installed only after it).

Incremental operating expense: $0 recorded (existing server, 2 public requests a week, no API key). The server's own
cost is UNKNOWN until invoices are supplied.
