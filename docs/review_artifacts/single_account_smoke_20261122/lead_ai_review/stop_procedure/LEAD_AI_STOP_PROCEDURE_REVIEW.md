# Smoke stop and supervision procedure: independent review (Claude, Stream B)

**Verdict (offline): RETURNED for one required change (G1) for `SMOKE_STOP_AND_SUPERVISION.md` sha256
cd6f904e32cc3cf6959ffd91cb02f7472f61a5f8c78d9e94084d32768d235282.** Everything else checks against the accepted renderer
(`smoke.patch` f4ef67d5) and closes F1-F4 procedurally, with the low items below. F1 still needs the owner's acceptance of a manual stop.
Review 2026-11-23T07:28Z to 07:32Z (UTC). The procedure's five Bash blocks were extracted verbatim and run against a mock `systemctl`
(`mock_systemctl.py`) in the disposable workspace. No host access, real systemctl, scheduling, starts, stops, deployment or edits.

## Mocked checks (SHOWN against the mock; `harness_output.txt`)
| Check | Result |
|---|---|
| Release check `^[a-z0-9]{8,40}$` | identical to `render_group_a_policy`'s rule; `smoke-01`, `SMOKE001`, `short`, 41 chars, `smoke001;rm`, `*` all exit 1 before anything else runs |
| Six names | exactly `render_smoke`'s six units |
| Supervision block | one `show` naming all six units with `Id,LoadState,ActiveState,SubState,Result,NRestarts` |
| Stop block | one `systemctl --system stop -- <six>`; normal → 0; manager hangs 70 s → 124 (recorded, verification still required); denied → 4 |
| `smoke_quiet`: all loaded+inactive, no jobs (also with "No jobs running." text) | 0 |
| unit `deactivating`; unit `not-found`; pending stop job; pending start job (timer fired); manager unreachable | 1 (shutdown unverified), as the procedure intends |
| job on an unrelated full-group unit only | 0 (correctly not blocked) |
| **a unit `failed` (crashed strategy with `Restart=no`, or the last refresh exited 1)** | **1, permanently** (see G1) |
| Journal block | six exact `-u` filters with a bounded `--since/--until` window |

## Findings
- **G1 (MEDIUM, required): a failed unit can never verify.** `smoke_quiet` accepts only `ActiveState=inactive`. With `Restart=no`, a
  component that crashed during the run, or a refresh whose last run exited 1 (for example `receipt_failed`), sits in `failed`. The
  procedure forbids clearing failure state and allows final ledger copies "only after verified quiescence", so in the most likely failure
  case the run can never be closed and its evidence never collected. (The predicate is SHOWN on the mock. That `systemctl stop` leaves a
  `failed` unit `failed` is systemd behaviour, not host-verified.) A clean stop does reach `inactive`: the strategy runner and paper engine
  die by SIGTERM (no handler; systemd counts that as clean) and the publisher maps SIGTERM to exit 0. Suggested shape (author to
  decide): treat `inactive` or `failed` as stopped when no job is listed and the unit's cgroup has no processes; record each `Result`
  before any `reset-failed`.
- **G2 (LOW, wording):** "Submit one transaction". `systemctl stop` with several units enqueues one stop job per unit (systemd behaviour,
  not host-verified). Harmless: verification is independent of the stop result.
- **G3 (LOW):** "confirm no remaining processes in the six units' cgroups" and "check other Group A accounts against the inactive pre-run
  baseline" are the only steps without an exact command; the operator must improvise (for example `systemctl show -p ControlGroup` and the
  cgroup's `cgroup.procs`, and a stored pre-run `show` of the full-group names).
- **G4 (LOW):** `journalctl --since "$START_UTC"` with `--utc`: `--utc` changes output; whether `--since` parses as UTC depends on the
  string (documentation reading, not host-verified). Specify the format with an explicit ` UTC` suffix.
- **G5 (owner acceptance):** there is no automatic deadline stop (stated). If both operators lose access the smoke runs on until access
  returns (paper only; disk growth). The procedure's guard is "do not start unless supervision and timely stop are assured".
- **G6 (LOW):** the procedure forbids `op.py stop-everything` but does not say what happens if someone presses it (or the dashboard
  button) during the smoke: it reports `stop_failed` for the smoke release and does not stop the smoke (F1). One line would make that
  result expected and point to the six-name stop.

## F1-F4 disposition
F1: exact six-name stop, not stop-everything (owner to accept the manual stop). F2: watcher/alert evidence marked NOT COLLECTED; 5-minute
`ActiveState` and progress supervision; no automatic restart or silent extension. F3: exact smoke names and journal filters given (the
evidence template's `list-units 'cbp-group-a-*'` line is not restated). F4: unused release ID checked in both namespaces before provisioning.

## Not verified
Real systemd job semantics, polkit privileges, cgroup contents, journald parsing, and any host behaviour.
