# R2 stop roster vs unit composition; what BA-58's fix needs (queue Q30; 2026-11-15T19:5xZ; read-only)

Read: `services/control/group_a_systemd_policy.py` 7-100, `group_a_unit_composition.py` 34-174,
`group_a_account_units.py`, `scripts/op.py` 245-284. Nothing run.

## Roster
`render_group_a_policy(release)` → target `cbp-group-a-<release>.target`; services = 3 strategies × 3 assets × 2
components (18 account units) + publisher, watcher, backup (3 support) = 21; failure instances `…-failed@<unit>.service`
= 21; `stop_argv = systemctl --system stop -- <target> <21 services> <21 failure instances>`. Drop-ins give every service
`PartOf=<target>`, `OnFailure`, `Restart=on-failure` (burst 4 per 300 s, 2-12 s backoff), `KillMode=control-group`,
`TimeoutStopSec=20s`, `SendSIGKILL=yes`; target `JobTimeoutSec=50s`.
- Coverage: complete for Group A as frozen. The R2 criterion "one stop command stops everything in 1 minute" is
  satisfiable by `stop_argv` (50 s job timeout + 20 s per-unit stop timeout; worst case ~70 s, over the 60 s criterion
  only if the target job times out — note for F10).
- Restart policy answers BA-57 operationally (publisher restarts up to 4 times per 5 min) but not BA-57's own exit
  cause; after the burst the unit stays failed and the failure hook stops the whole target (`OnFailureJobMode=fail`
  with the hook's `PartOf`) — a single flapping publisher takes the nine accounts down with it. **New, BA-65 (LOW/MEDIUM
  at commissioning):** verify in F5b that this is the intended behaviour (it is fail-closed, but it converts one
  support fault into a full stop; the pack expects "publisher survives or R2 restarts it").
- **Group B is not in the roster**: `_STRATEGIES`/`_ASSETS` are fixed to the nine Group A accounts; no Group B
  policy, units or stop entries exist anywhere under `services/control/` (grep `group_b` → none). Group B activation
  therefore needs its own policy/roster before any of R2/R3/F10 applies to it. **BA-66 (INFO until Group B is
  approved; MEDIUM then).**
- No script executes `stop_argv`: `scripts/` contains no Group A control entrypoint (grep `stop_argv|cbp-group-a` →
  none). The roster is review metadata only; the operator's one-stop command does not exist as a file.

## What BA-58's fix needs (shape, for the task card; no code here)
1. A reviewed entrypoint `scripts/run_group_a_ctl.py stop <release>` that executes exactly `policy.stop_argv` (argv from
   the renderer, never typed) and reports per-unit results; refuse unless the release string validates.
2. `op.py _stop_everything` gains a step after the system guard: call that entrypoint for each release found under
   `/srv/cryptkeep/state/` (or a configured list), and add it to `precedence`; the dashboard's "stop everything"
   then reaches the accounts through the same path (F10).
3. Privilege: `systemctl --system stop` needs root or a polkit rule for the dashboard/operator user scoped to
   `cbp-group-a-*` units only — an owner/server decision (security), and the reason the step cannot be "just added".
4. Tests: the BA-58 draft (fail-before) plus a unit test that the new step's argv equals `render_group_a_policy(
   release).stop_argv`; F10 at commissioning for the operations half.

## BA-65 decision brief (queue Q50; 2026-11-16T00:4xZ) — digest row 14
**Option 1, as composed today: whole-target stop.** When the publisher (or watcher, or backup) fails more than four
times in 300 s, its failure instance runs; the hook is `PartOf` the target with `OnFailureJobMode=fail`, so the stop
propagates to all 21 units. Consequence for the nine accounts: they stop cleanly (no fills, no decisions) until the
operator restarts the target; pending exits are not retried while stopped (R12 resumes on restart); the watcher is
stopped too, so the only signal is the heartbeat (BA-62) or the owner noticing. Fail-closed and simple; the cost is
that a support-unit fault converts a data gap into a full outage, and nothing alerts after the stop.
**Option 2: support units exempt from the target-wide hook (their failure instance logs and alerts, does not stop
the target).** Accounts keep looping on a stale or empty snapshot: BUYs refused (`stale_quote`/`missing_quote`),
protective exits stay pending and retry every loop (R12), decision journals keep recording the refusals (R6 evidence
of the gap), the watcher keeps raising `quote_stale` and `publisher_status_stale` and the alerter keeps sending.
Nothing trades. Cost: one drop-in change per support unit (`OnFailure=` to a non-propagating instance) and a pack row
stating that a flapping publisher is an alerting condition, not a stop condition.
**Recommendation:** option 2 for publisher and watcher (they are observers, and R4/R12 already make the accounts
safe without them), option 1 kept for the account units themselves and for the backup unit only if a failed backup
should halt the test (spec R10 says alert, not stop → option 2 there too). The decisive argument is observability:
under option 1 the system goes dark exactly when it is failing.

## Two stop planes and two heartbeat notions (queue Q55; 2026-11-16T01:0xZ; read-only)
Read: `docs/WATCHDOG.md`, `docs/BOT_CONTROL.md`, `services/execution/kill_switch.py`, `services/admin/master_read_only.py`,
imports of `strategy_runner.py`, `paper_runner.py`, `paper_engine.py`.
- **Legacy plane** (dashboard/op.py): system guard HALTING, `kill_switch.json`, watchdog on `data/bot_heartbeat.json`
  / managed-service status (`watchdog_ctl.py`: writes a crash snapshot, turns the kill switch ON, optionally stops the
  bot). **None of the three simulation processes imports the kill switch or the system guard** (grep: no
  `kill_switch`/`system_guard` import in `strategy_runner.py`, `paper_runner.py`, `paper_engine.py`). So the legacy
  stop and the legacy watchdog are invisible to Group A — consistent with BA-58 and with R2 being the authority.
- **The one lever the paper engine does honour:** `is_master_read_only()` → `safety.read_only_mode` in the account's
  own `user.yaml` (`paper_engine.py` 198-201: every order refused with `master_read_only`), and an unreadable profile
  counts as read-only. This is a per-account **soft stop that keeps the processes and journals running**: set
  `safety.read_only_mode: true` in the profile (the unit mounts it read-only, so the operator edits it on the host) and
  the account stops ordering at its next intent without a restart. Worth a pack note as the "freeze orders, keep
  observing" option, distinct from F10's process stop; test: existing BA-04 tests + one F10 variant.
- **Heartbeats:** the legacy `bot_heartbeat.json` is not written by the Group A processes; the R3 watcher reads status
  file ages instead (`*_status_stale` > 600 s). The dead-man heartbeat proposed for BA-62 is a third notion, external.
  No conflict as long as the pack says which one is authoritative for Group A (R3 status ages; external dead-man for
  the watcher itself); the legacy watchdog should simply not be enabled on the server for the release.
No new BA row: this confirms BA-58's premise and adds one operational option; recorded in the register's stop table.

Correction, 2026-11-21 09:49 UTC (Codex, T2 offline source inspection at a167d88c6): the BA-65 brief above did not establish that the composed support failure handler stops the target. The renderer configures OnFailure and PartOf; services/control/group_a_alert_units.py launches run_group_a_alert.py terminal, whose terminal branch calls deliver_terminal_alert and dispatches an alert. No target-stop command was found on that path. The explicit stop roster is a different operation. Actual host drop-ins and systemd state were not inspected. Keep the owner's chosen support-failure behavior; do not add or remove a stopping mechanism on the assumption this one exists. Test support-fault propagation separately from an operator-directed stop.
