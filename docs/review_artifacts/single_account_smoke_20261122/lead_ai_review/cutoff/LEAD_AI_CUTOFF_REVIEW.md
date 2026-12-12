# Smoke cutoff overlay: independent review (Claude, Stream B)

**Verdict (source only): ACCEPTED_WITH_RISK for `cutoff.patch` sha256 2b871457e7cb2b7a86ce52edc03d694ee239627e37efcfda81c710706e3d2f2f
on 109177b0d + accepted `smoke.patch` f4ef67d5.** Stop scope, absolute UTC timing and the arming precondition are correct as rendered.
Authorization and failure visibility depend on host evidence and owner acceptance (C1, C2). Not host acceptance; no grant given.
Review 2026-11-23T11:03Z (packet staged) to 11:09Z (UTC), disposable cloud Linux workspace. Offline only: rendering, `systemd-analyze calendar` and
`systemd-analyze verify` on files in a temporary directory (both parse files; no manager calls). No host, installation, services,
policy or implementation changes.

## Inputs (SHOWN)
`cutoff.patch` hash matches; additive only (two new files). The accepted smoke files on the tree are the smoke patch's post-image blobs.
Applies cleanly. Tests: `test_smoke_cutoff` + smoke + periodic-refresh = 13 passed, 1 opt-in root skip, matching `cutoff.xml`; the 6
new tests fail on the smoke-only tree (module absent).

## Rendered overlay (`cutoff_probe_output.txt`)
| Item | Result |
|---|---|
| Stop scope | `ExecStart=/usr/bin/systemctl --system --no-ask-password stop --` + exactly the six smoke units; neither cutoff unit is in the list |
| Arming | each of the six gets `.d/80-cutoff.conf` with `Requisite=` and `After=` the cutoff timer; no other unit gets one |
| Cutoff units | no `PartOf`, `Requisite`, `WantedBy` or `[Install]`, so stopping the smoke cannot cancel the cutoff, and nothing starts it at boot |
| Timer | `OnCalendar=<anchor + 23 h 58 min> UTC`, `AccuracySec=1s`, `RandomizedDelaySec=0`, `Persistent=true`, `RemainAfterElapse=no`; no `OnActiveSec`/`OnBootSec` |
| Action | oneshot, `RefuseManualStart=yes`, `User=<service_user>`, `NoNewPrivileges`, empty capability set, `Restart=no`, `TimeoutStartSec=75s`, output to the journal |
| UTC arithmetic | correct across a year end, a leap year and a European DST date |
| `systemd-analyze calendar` | normalizes to the same instant (`2026-11-25 11:58:00 UTC` for anchor 2026-11-24 12:00 UTC) |
| `systemd-analyze verify`, all 6 + 8 files | exit 0, no messages. A negative copy (unknown key, bad calendar, missing `Requisite=` unit) produced each expected error, so the clean result is meaningful |
| Anchor checks | naive and non-UTC offsets refused; `ZoneInfo("UTC")` refused (fails closed); `timezone(timedelta(0))` accepted (it is the UTC singleton); a past anchor is accepted |

## Timer state before and after expiry (systemd documentation; not host-verified)
- Before: the six units' `Requisite=` makes any start of them fail immediately unless the cutoff timer is already active; `Requisite=`
  does not pull it in, so the timer must be started first (as the review note says). An explicit stop of the timer before expiry very likely
  stops the six too (`Requisite=` is "similar to `Requires=`", whose explicit-stop propagation is documented); that direction is fail-safe.
- At expiry: the action stops the six; the timer, with `RemainAfterElapse=no`, is unloaded once the action deactivates. Natural
  deactivation does not propagate to dependents. With a single past `OnCalendar` time there is nothing left to elapse, so a later start of
  the six fails on `Requisite=`. The documentation also says a timer unloaded this way "can be started again"; whether it then stays active
  long enough to satisfy `Requisite=` is host behaviour.
- `Persistent=true` mostly adds nothing here: no unit is enabled at boot, and calendar timers catch up after suspend regardless. It leaves
  a stamp file to remove with `systemctl clean --what=state` before uninstalling.

## Findings
- **C1 (MEDIUM, before launch):** authorization. The action runs `systemctl stop` over D-Bus as `service_user` with no capabilities, so
  it needs a polkit grant for verb `stop` on exactly these six units. CUTOFF_REVIEW.md calls it a "dedicated service identity", but the renderer
  takes the same `service_user` parameter the smoke units use; passing the smoke user makes the trading processes' own identity holders of
  that grant (limited to stopping their own six units). Record which identity is used in the frozen inputs. The T2 operator grant does
  not cover it (correctly stated).
- **C2 (MEDIUM, owner acceptance):** failure visibility. A denied, timed-out (75 s) or late cutoff leaves `cutoff.service` failed and a
  journal entry, nothing more: no `OnFailure`, no watcher, no alert, and the smoke keeps running. Supervision stays the only control
  (stated in the note; same class as G5).
- **C3 (LOW):** deadline definitions differ: R1 sets the deadline at actual start + 24 h, the cutoff fires at anchor + 23 h 58 min, earlier
  whenever the start is late. With the cutoff armed, the R1 shutdown plan must use the cutoff time.
- **C4 (LOW):** a past anchor is accepted by the renderer; only the host check "NextElapse in the future" catches it.
- **C5 (LOW, procedure):** the arming can be bypassed by `systemctl start --job-mode=ignore-requirements`, or by starting before the
  drop-ins are loaded. After an early manual stop the smoke can be started again inside the window, because the timer is still armed. No
  code here can prevent these; the procedure must forbid them.
- **C6 (LOW):** the R1 `smoke_quiet` check covers only the six units; the cutoff timer and action must be read and kept separately (stated).
- Clock: realtime timer, ordered after `time-sync.target` automatically. A forward clock jump fires early (fail-safe), a backward jump
  delays it (stated in the note).

## Not verified
Polkit and the noninteractive stop, real `Requisite=` propagation, timer unload and re-start behaviour, clock sync, suspend, and journal
content. All of these are the separately authorized host test the note requires before launch.
