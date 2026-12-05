# BA-62: who watches the watcher — liveness design for the task card (Stream C, queue Q49; 2026-11-16T00:4xZ)

Constraint found first: a cloud scheduled task cannot reach the server (no SSH, no credentials in the cloud session);
the existing host-health scripts (`scripts/check_hetzner_paper_host_health.py`, `hetzner_paper_host_preflight.py`) run
from the Mac with the owner's SSH and were never run by an agent. So "the cloud task checks the status-file age" is
not available. Three options remain:

| Option | Mechanism | Detects | Needs | Cost |
|---|---|---|---|---|
| A. Dead-man heartbeat (spec section 8, R10's own design) | the watcher's 30 s cycle (`run_cadence`) issues one HTTPS GET to a dead-man URL every cycle that completed with `idle`/`slack_accepted`; the provider pages the owner (email + SMS, second channel → also closes continuity 4) when no ping arrives for N minutes | watcher dead, host dead, network dead, cursor fault (no ping on `fault`) | provider account (owner), URL as a `/run/credentials` file like the Slack webhook, ~30 lines in the supervisor behind the same worker pattern as Slack (one GET, timeout, no retry) | provider free tier typically; one task (T9) |
| B. Mac launchd job running `check_hetzner_paper_host_health.py` hourly over SSH | reads status ages from the server and alerts locally | the same, hourly, only while the Mac is up | owner's SSH key on the Mac (exists), launchd plist | no server change; weak (the Mac is the single operator's laptop — continuity #1 again) |
| C. systemd `WatchdogSec=` on the watcher unit + `OnFailure` hook | systemd restarts a hung watcher and the failure hook stops the target | a hung watcher process only; not a dead host | `sd_notify` call in the cycle, drop-in line | cheap; complements A, does not replace it |

Recommendation for the owner: A (+C). It is what the frozen spec already asks for under R10 (independent heartbeat
provider), it is the only option that survives the Mac being off, and it gives the second alert channel. It does not
require resuming the rest of R10 (backups); the task card can be scoped to "heartbeat only" if R10 stays stopped for
backups. Thresholds: ping every 30 s; grace 5 min (10 missed cycles); escalation to SMS at 15 min. Test (offline):
the supervisor emits exactly one GET per completed cycle and none on `fault`; the GET uses the credential-file URL
only; a provider timeout does not change the cycle result. Commissioning: stop the watcher for 6 min → page received
(adds a row to the pack as F12). Owner decisions: provider choice and account (digest row 16).

## Provider requirements and owner setup (owner decision 7, 2026-11-16T08:4xZ; prepared, not configured)
What the design needs from a dead-man provider (any that meets all five qualifies; the owner picks and creates the
account — no agent creates accounts or holds credentials):
1. A per-check **ping URL** (HTTPS GET or POST, no body required) accepted at ≥ 1 ping per 30 s without rate-limiting
   a 30 s cadence; the URL is the only secret and is stored as a systemd credential file for the watcher unit
   (`/run/credentials/<watcher unit>/deadman-url`, read-only mount, ≤ 512 bytes — same checks as the Slack webhook).
2. **Grace period** configurable to 5 min (10 missed pings) and a separate **escalation** at 15 min.
3. **Email and SMS** notifications on "down" and on "recovered", to at least two recipients (continuity decision 4).
4. A **status page or API** to read the last-ping time, so the weekly replay ritual can record it.
5. Nothing else: no agent install, no inbound access to the server, no API key beyond the ping URL.
Owner setup steps (≈ 15 minutes): create the account; create one check named `cryptkeep-group-a-<release>-watcher`
with period 30 s, grace 5 min; add email + SMS contacts; copy the ping URL into the credential file on the server
(owner's SSH; agents never see it); tell Claude the check name and the grace/escalation values so F12 can be written
with exact numbers. Until then F12 stays "NOT RUN (T9 not built)".
Implementation (T9 card, after T1-T4): ≤ 40 lines in `group_a_supervisor.run_cadence` — one GET per cycle whose
result is `idle`/`slack_accepted`, via the same isolated worker pattern as `group_a_slack._post` (literal host from the
URL, 2 s timeout, no retry, no logging of the URL); unit drop-in `WatchdogSec=90s` on the watcher (option C) with
`sd_notify` in the cycle. Tests: one GET per completed cycle, none on `fault`; URL only from the credential file; a
provider timeout leaves the cycle result unchanged.
