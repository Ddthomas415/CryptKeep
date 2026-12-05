# Amendment A1 to SMOKE_STOP_AND_SUPERVISION_R1.md: automated supervision (single-account paper smoke)

Status: approach approved by the owner 2026-11-27. Effective once Codex's review of this implementation passes and
the owner authorizes the host step. It replaces R1's "named operator, backup operator…" bullet and its
"every five minutes… inspect all six by name" requirement. Everything else in R1, CUTOFF_REVIEW.md and the frozen
criteria stands. None of the six simulation units or the cutoff units change. Monday's drill does not install
these units; it uses only `emergency_stop.sh` (item E).

## 1. Components
| Unit | Runs as | Does |
|---|---|---|
| `cbp-health-<rel>.timer` → `.service` | `cbp-smoke-health`: own UID, no capabilities, no polkit rule, read-only filesystem except its log and stop-request folders | Checks every 5 minutes, logs `RUN.jsonl`, sends Slack alerts (existing reviewed sender) |
| `cbp-health-<rel>-critical-stop.path` | systemd | Starts the stop service when a request file appears in `stop-request/` |
| `cbp-health-<rel>-critical-stop.service` | `cbp-smoke-stop` (existing stop-only polkit grant) | Runs the cutoff's exact six-unit `systemctl stop`. Afterwards (`ExecStopPost`, as root) it moves the request to `stop-done/`, which the health user cannot read or change |

The names sit outside the `cbp-smoke-<rel>*` pattern that R3's pre-arm requires to be exactly eight units.
`health_stage.sh` stops the install unless:
- the critical-stop service's effective `User` is `cbp-smoke-stop`;
- its `ExecStart` is identical to the cutoff's;
- pkcheck denies the health user stop, start and restart on all 11 units (the six, cutoff timer and service,
  health timer, critical-stop path and service).

pkcheck exit 1 (not authorized) and exit 2 (authentication required, which a noninteractive service can never
satisfy) count as denied; any other exit stops the install. The health user's only effect on the simulation is
creating a stop request, which can only stop the six units. Nothing in A1 can start or restart anything.

## 2. Severity
| Class | Conditions | Action |
|---|---|---|
| **Critical** | Any long-running unit failed, inactive or restarted, or not loaded; a status file not rewritten for 30 min, or missing 15 min after start; cutoff timer disarmed or its time changed; disk under 5% free; units still running 75 s after the cutoff; cutoff service or critical stop failed | **Immediate automatic stop request** plus a Slack alert. Re-requested at each following check (every 5 min) while any unit is still active |
| **Warning** | Status file 15–30 min stale; rules refresh not fresh, failing or unreadable; a failed rules-refresh run (it fails closed); disk 5–10%; missed or failing health checks; anything before the target starts; a unit that failed after the cutoff | Slack alert, repeated every 30 min. The operator investigates within 30 min. A warning that worsens becomes critical (staleness reaches 30 min) |
| **Normal cutoff** | Cutoff timer at anchor + 23 h 58 min | Not an alert. The checker records it. It is critical only if late or failed |

A critical failure therefore never waits for a human. If the automatic stop itself fails (it uses the same
identity as the cutoff), the alert says so and the operator runs `emergency_stop.sh`. Every unit is `Restart=no`
with no `[Install]` section, so nothing restarts.

## 3. What the checker reads
It reads unit properties via `systemctl show` (any user may). It reads the status files of the strategy, paper engine
and publisher by `stat()` only, never their contents. They remain `0600`; it has search permission on three
directories. The only state file it opens is `runtime/status/rules_refresh.json`: account, release, symbols,
timestamps, ok flag and failure count, readable by the release reader group by design. An strace of a real check
shows exactly that (`rehearsal_critical_stop_output.txt`, C7). It has no access to balances, orders, fills or
profiles.

## 4. Emergency stop (item E)
`emergency_stop.sh <rel>` (root) stops the six, then checks quiescence twice, 5 s apart: inactive or failed, no
queued jobs, and empty cgroups (recursive). On drill day it runs once against live processes before the cutoff
test. Only QUIESCENT_CLEAN allows restarting the target for the drill; anything else is STOPPED_AFTER_FAILURE.

## 5. Order and rollback
1. R3 pre-arm and arming (they require no queued jobs).
2. `systemctl start` the critical-stop path and the health timer.
3. The target.
4. After the post-run review, stop the health timer and the path.
Rollback: `health_rollback.sh` before R3 `rollback_all.sh`, because R3 fingerprints directory modes.

## 6. Limits
- **No dead-man alarm.** Accepted for this paper-only run: no live credentials, no real money, no automatic
  restarts. Recorded as a limitation, not a control.
- **Undetected until the operator looks or the cutoff is evaluated:** the host down or frozen; systemd or D-Bus
  down; the health timer stopped; Slack or the network down.
- An errored check alerts from the second failure; missed checks alert at the next run; an undelivered alert retries
  every 5 minutes.

## 7. Assumptions (resolve before the 24 h run; Monday's drill does not depend on them)
| # | Assumption | Status |
|---|---|---|
| 1 | systemd's timer next-elapse format | Code accepts both `@epoch` and `Day YYYY-MM-DD HH:MM:SS UTC` (tested). Confirmed on the host by the first health check: no `cutoff_time_changed` |
| 2 | R3 cutoff-proof quiescence ignores other units' jobs | **Resolved:** `matching_jobs()` keeps only the six plus the cutoff timer and service (`cutoff_proof.py`, lines 107–115) |
| 3 | Services end the cutoff with Result=success | **Resolved for the three long-running services:** on SIGTERM the publisher exits 0, and the strategy and paper engine die by SIGTERM. Under systemd 255 that is clean for every type except oneshot. Edge: rules refresh is a oneshot, so a cutoff during a refresh marks it failed (classed as a warning). The drill's journals show the real Result |
| 4 | A Slack webhook exists, and delivery works | **Open, owner:** encrypt the webhook as `/etc/cryptkeep/smoke/<rel>/slack-webhook.cred` (root, 0600), then send the test alert and confirm receipt |

## 8. The 24 h run needs its own release
CUTOFF_REVIEW.md: one frozen anchor, release ID and rendered bytes per window, and an elapsed window is never reused.
The drill's window (sm261129d01, cutoff 2026-11-30 11:58 UTC) ends with the drill. Reused unchanged: the code
(same digest), wheels, profile and all scripts. New work:
1. **Parameterize R3.** Today it hard-codes `REL=sm261129d01` and the drill's dates (`drill_lib.sh`,
   `stage3_prearm.sh`, `cutoff_proof.py`). They become arguments taken from one frozen run record. This is a small
   code change and its review.
2. **Accounts.** R3 stage 1 refuses existing users, and the drill leaves `cbp-ga-paper` and `cbp-smoke-stop` in
   place (they own the drill's state). Owner decision D4:
   - (a) copy the drill evidence to the Mac, then remove the drill release, state and accounts. No code change;
     needs your approval because it deletes drill state from the host.
   - (b) let stage 1 reuse those two accounts only if their UID/GID match the drill ledger. A code change.
3. **Render and stage.** Render the 14 units for the new release and anchor (byte-checked like the inactive
   manifest). Stage 1 and 2 for the new release (new reader group and stop rule). A1 install, Slack credential,
   test alert. Pre-arm and arm, start the path and health timer, then the target. 24 h. Cutoff. Review.
