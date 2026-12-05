# classify_weeks.py: read-only weekly classification for the frozen forward test (Claude, 2026-11-15)

Bot relation: STANDALONE; runtime configuration not checked.

**2026-11-15T13:53Z source-repair update (Codex): READY_FOR_INDEPENDENT_REVIEW.** Owner continued the exact
two-helper-only repair offer.50focused cases pass, including strict time/identity/NAV checks, captured-byte
provenance and exclusive output. Originals and original rejection evidence preserved; source acceptance pending.
Current baseline export always frozen=False and is not strategy replay/source authentication/study activation.
Use `tracker_support_repair_20261115/README.md` under review_artifacts for exact API/limits, not old claims below.
No tracker/criteria/primary-ledger/schedule/operation changed.

**Dated independent correction2026-11-15T12:43Z (Codex): both helpers REJECTED for evidence certification.**
The original "implements section6 as written", "infers nothing" and complete/freeze claims below are too broad.
Independent27-case review reproduced15counterexample observations across7bug classes: false-valid timing/identity,
false-complete baseline values/holdings, hash-versus-parsed-byte races, unsafe output collisions, CLI parsing and UTC
validation. The saved October examples DO reproduce; that does not validate other input paths. No reviewed script,
tracker, primary ledger, criterion or schedule changed. Do not use complete/VALID_DATA_QUALITY as certification
until a bounded repair and independent review. Review/probes: `../../review_artifacts/tracker_support_review_20261115/`.
This is not a stop of the existing tracker or an invalidation of a future authentic observation.

Implements criteria v3.3 section 6 as written: for each of the 26 included decision days from 2026-11-15, the worst
`recorded_lag_hours` across the required accounts rule, rule_band10 and mix_25_25_50 (hold_btc not required) gives
ON_TIME (<= 24 h), RECONSTRUCTED (24-48 h) or MISSING (> 48 h, a required row absent after E + 48 h, or a row appended
after the deadline). Before E + 48 h with no row: PENDING; before E: FUTURE. Verdict: INVALID on any MISSING or more
than three RECONSTRUCTED; otherwise OPEN until all 26 are classified. It also records the ledger files' SHA256, size and
mtime at the time of the check (the section 2 baseline freeze uses these at start A). It changes nothing; `--json`
writes a report file where told.

Checks run 2026-11-15T12:10Z (SHOWN):
- A = 2026-11-16: 26 FUTURE, verdict OPEN (correct before the start).
- Simulated 2026-11-17T01:00Z with no new rows: week 1 PENDING (inside the 48-hour window).
- Simulated 2026-11-18T01:00Z with no new rows: week 1 MISSING, verdict INVALID.
- Self-check against the October ledger with A = 2026-10-19: 2026-10-18 MISSING (lag 168.87 h), 2026-10-25 ON_TIME
  (0.87 h), 2026-11-01 and 11-08 MISSING (no rows): matches the recorded history.

Not a deadline observer or notification; it classifies retrospectively from preserved recording times, as section 6
allows. The frozen criteria and the tracker are unchanged.

## freeze_baseline_a.py (added 2026-11-15T12:2xZ)
Section 2 baseline record: per account the mark on the day before A, the wallet (cash and units after the last
execution on or before that day), the pending targets for the decision day before A, and the ledger files' hashes.
Reports absent items; infers nothing. Dry run on the October state with A = 2026-10-26: complete, marks
985.377232 / 985.377232 / 970.834486 / 982.953517 / 1000.0, wallets from the 2026-10-19 executions, mix target
BTC 0.25 / ETH 0.25, rule targets {} (flat) (SHOWN 2026-11-15). Run for A = 2026-11-16 today: incomplete, as expected
before the Nov 15 rows exist. On Monday: `python3 -I freeze_baseline_a.py <state> 2026-11-16T00:00:00Z --json
<experiment folder>/BASELINE_A_<utc>.json` after classify_weeks.py shows week 1 recorded.
