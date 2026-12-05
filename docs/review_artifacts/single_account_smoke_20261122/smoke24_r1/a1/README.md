# 24 h smoke assignment, items 1-4 (and the A1 side of item 5): A1 health checker (offline, self-checked)

Claude, 2026-11-30. Implements items 1-4 of `../../ASSIGNMENT_24H_PROPOSAL_20261129.md`, which is accepted in principle
and authoritative. The owner instructed on 2026-11-30: "DO NOT USE The Monday drill AS AN EXCUSE TO STOP DEVELOMENT".
Offline only: no host access, no change to the staged drill packet (R4 b207ac4e), item E r2 or the original A1 folder
`../../automated_supervision_a1/` (its SHA256SUMS still verifies). The package overview and the status of items 5-6
are in `../README.md`. Not committed. Not reviewed yet: the proposal requires one independent review of items 1-6
and their integration.

## Files
| File | Status vs original A1 |
|---|---|
| `smoke_health.py` | changed: items 1, 2 and 4; reads the pinned run record |
| `render_health_units.py` | rewritten for item 4: every name and path from the record; bytes otherwise identical to the original's output (tested) |
| `health_stage.sh`, `health_rollback.sh` | ported to the record (item 4). `emergency_stop.sh` is no longer installed: item E r2 is the emergency stop (owner, 2026-11-29). Item 6: the health account is created by the release Stage 1 (`../r5/stage1_reuse.sh`) through R4's identity gate; `health_stage.sh` now requires it to equal its Stage 1 ledger receipts (and the reader group), and `health_rollback.sh` keeps it |
| `supervision_order.sh` | new (item 3), reads the record |
| `run_record.py` | new (item 5): the one canonical copy; health_stage.sh installs it with the record beside the checker |
| `test_*.py`, `test_a1_install_rehearsal.sh` | tests; `*_output.txt` are their outputs from this run |
| `test_smoke_health.py` | unchanged copy of the original suite |

## Item 1: Result is judged only for unit types that define it
- **Defect (SHOWN by test against the original):** `evaluate()` required `Result=success` for all six operands. The
  target is one of them, and a systemd 255 Target has no `Result` property, so a healthy running release reports
  `unit_failed.<target>`. That condition is critical, so the first health check of the 24 h run would have requested
  an automatic stop.
- **Change:** `Result` is checked only for `.service .timer .path .socket .mount .swap .automount .scope`.
  LoadState, ActiveState and NRestarts checks are unchanged for every unit, including the target.
- **Proof:** a healthy target with no `Result` gives no condition; a failed service is still critical; a target not
  loaded or inactive while running is still critical; a service missing `Result` is still judged.

## Item 2: the critical stop request does not depend on free space or on evidence
- **Defects (SHOWN on real full tmpfs mounts against the original):**
  - The request was a JSON temp file plus rename. On a full disk the write failed with ENOSPC and left an empty
    `.tmp-*` file in `stop-request/`. The path unit would fire on that leftover file, but `ExecStopPost` moves only
    `REQUEST-*`, so it would stay there.
  - The ENOSPC then crashed the check before any alert was sent, and the later evidence writes raised too.
  - A truncated `state.json` crashed every check before evaluation, so no request or alert could happen at all.
- **Change:**
  - **Request first.** The request is a zero-byte `O_CREAT|O_EXCL|O_NOFOLLOW` entry named `REQUEST-<ts>-<pid>`. It
    needs an inode and a directory entry, but no data block. Nothing writes before it.
  - **Request failure is critical.** If the request itself fails (for example no inode left), the new critical
    condition `critical_stop_request_failed` is alerted as `critical-manual-stop-needed`: the operator runs item E.
    The request is retried at the next check.
  - **Evidence second, best effort.** `state.json` and `RUN.jsonl` writes report failures; they never raise. The
    failure is printed to the journal line, sent as `warning.evidence_write_failed`, and the exit code is 1.
  - **Unreadable state.** An unreadable `state.json` is reported (`state_unreadable`, a warning) and the check
    continues.
  - **Unknown free space.** If free space cannot be read, it is treated as `disk_critical` within the same run.
- **Proof (root, real tmpfs):**
  - With data blocks exhausted (a probe write gets ENOSPC), exactly one zero-byte `REQUEST-*` is created, no
    leftover file remains, the ENOSPC is reported, and the critical alert and the evidence warning are both sent.
  - With inodes exhausted, no request can be made, and the manual-stop critical alert is sent.
  - The same suite against the original code fails 10 of 22 cases (`test_a1_items_1_2_against_original_output.txt`).
- **Not proven offline (operational phase, on the host):**
  - That systemd 255 `DirectoryNotEmpty=` fires on a zero-byte entry.
  - That the root `ExecStopPost` move into `stop-done/` works on a full ext4 filesystem.
  - The path unit's trigger-limit behaviour if a request cannot be moved.

## Item 3: enforced order: pre-arm, arm, Slack test, owner confirmation, supervision, target
- **`supervision_order.sh RECORD SHA256 STEP`** has four steps (the R3 ledger path comes from the record):
  - `test-alert` runs the health check once with the test-alert flag, and records `TEST_ALERT_SENT` only if the run
    reports a delivered alert;
  - `confirm-test-alert '<who, where>'` records the owner's confirmation of receipt;
  - `start-supervision` starts the critical-stop path and the health timer;
  - `start-target` starts the target.
- **Each step refuses (exit 3) unless:**
  - every earlier step is recorded, in time order: `ARMED` in the R3 ledger, then the notes in the A1 ledger;
  - its own step has not run before;
  - the cutoff timer is active and waiting;
  - the target has never started;
  - before the path starts, the `stop-request/` folder is empty, so the path cannot fire on a leftover;
  - the units the step expects inactive are inactive.
- **Scope:** it starts only what the step names and never stops anything.
- **Rehearsal mode** (`ORDER_REHEARSAL_DIR`) uses a fake systemctl and never touches real units.
- **Proof:** 23 sequence cases, covering:
  - every out-of-order or repeated step;
  - an undelivered test alert;
  - a leftover request;
  - a target that has already started;
  - a ledger whose recorded order is broken;
  - a mismatched run-record hash.

  The exact start sequence is: health run, then path and timer together, then target, with no other verb.
- **R3 pre-arm stays first.** `stage3_prearm.sh` ARM=1 re-runs the pre-arm checks before arming and ledgers `ARMED`.

## Item 4: A1 ported to the R4 isolated layout, driven by the run record
- **Before:** the original hard-coded `/srv/cryptkeep/{releases,state,smoke-health}`, the account names and the
  release name.
- **After:**
  - Every path, name and the R3 ledger come from the pinned record (`../run_record_sm261129d01.json` for the
    drill's values).
  - The installed checker runs `smoke_health.py check <health_base>/bin/run_record.json <sha256>`, and refuses a
    record whose bytes differ from the pin.
  - `frozen_plan` also refuses installed cutoff units whose time or six operands differ from the record.
- **Install checks.** `health_stage.sh` checks, before writing anything:
  - that `/srv` and the smoke root are root-owned and not group- or other-writable (O-204);
  - that the installed cutoff timer's `OnCalendar` equals the record's;
  - the record's bytes.

  It then installs the checker, `run_record.py` and the record, all root-owned 0644, and ledgers each one.
- **Proof:**
  - every A1 path is under `/srv/cryptkeep-smoke`;
  - `frozen_plan` matches the real cutoff unit bytes from the accepted R4 manifest;
  - the rendered units equal the original renderer's output, except for the layout root and the pinned record
    argument;
  - no release, legacy-path or account literal remains in any A1 script;
  - an install-and-rollback rehearsal as root (NO_SYSTEMD=1, disposable container) checks every write, and the
    rollback restores the exact prior file, directory and mode state and keeps the Stage 1 identities.

## Tests run (offline, Claude's cloud workspace)
- Python 3.11.18, 3.12.3 (host version) and 3.13.18 give identical results:
  - `test_smoke_health.py` (original suite, unchanged): 38/38;
  - `test_a1_items_1_2.py`: 22/22, and 12/22 against the original code;
  - `test_supervision_order.py`: 23/23;
  - `test_a1_record_port.py`: 13/13.
- `test_a1_install_rehearsal.sh`: 12/12 (after the item 6 change; Stage 1 identities scaffolded).
- `../test_run_record.py`: 42/42.
- No `__pycache__` was written. The original suite's validator check uses the repository's
  `services/alerts/group_a_slack.py`, copied to `/opt/mrev`.

## Remaining for the assignment
See `../README.md`. The R4 scripts still have to read the record, together with the byte-reproduction renderer for
the units, rule and manifest. D4 option B also remains. Then one independent review of items 1-6.
