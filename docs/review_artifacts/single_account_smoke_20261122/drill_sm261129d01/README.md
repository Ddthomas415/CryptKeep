# Drill sm261129d01: stage, install and prove the cutoff stop (Claude, implementation)

Status: READY_FOR_CODEX_REVIEW, then host execution. Written and rehearsed by Claude 2026-11-26 13:17–13:33 UTC in a
disposable cloud Linux container. Claude cannot reach the host: its shell on the Mac is a sandbox with no SSH keys
and no Tailscale, and it will not copy keys in. Whoever has host access (Codex) runs the scripts. Nothing here is
installed, scheduled or started.

Goal: one BTC breakout paper account runs for about 20 minutes under real systemd. At 2026-11-30 11:58:00 UTC
(06:58 New York) the cutoff timer fires, and `cbp-smoke-stop` stops all six units. The record proves that stop. This
does not test the BTC+ETH trend candidate or profitability, and it is not the 24-hour run.

## Files
| File | What it is |
|---|---|
| `build_release.sh` | Builds the release tree from git: 109177b0d + smoke.patch f4ef67d5 + cutoff.patch 2b871457. It refuses unless the code digest (all files outside `docs/`) is `853be4e2…77f6`. Run on the Mac at 13:23Z, it produced exactly that digest. |
| `drill_unit_manifest_sm261129d01.json` | The 14 unit files for this release, rendered by `render_drill.py` from the accepted renderer. Compared with the accepted manifest ec9fbd6b, only three things differ: the release name, the cutoff `User=cbp-smoke-stop` line (the accepted delta 418efdbe), and `OnCalendar=2026-11-30 11:58:00 UTC`. `systemd-analyze verify` is clean. |
| `stage_drill.sh` | Stage 1 (root). Checks the code and profile digests, then refuses on any existing path, unit, user or group before writing anything. Creates `cbp-ga-paper`, `cbp-smoke-stop` and `cbp-rs-a4653e91113030a802ec` (system accounts, locked, nologin, no home, no extra groups). Installs the release (root-owned, not writable by either user), the venv, the state layout, the profile `breakout-default-btc.yaml` (a7a7daee…, reviewed 2026-11-14) and, if `SEED_FLAT=yes`, the flat position (D2). Writes a receipt. |
| `seed_flat_position.py` | Records BTC qty 0 for the brand-new account. It refuses if any account data already exists. |
| `stage2_units_policy.sh` | Stage 2 (root). Installs the 14 files (O_EXCL, digest re-check) and the polkit rule, then runs `daemon-reload`. Checks that all 8 units are loaded and inactive, no timer is armed and no jobs are queued. Then runs a noninteractive `pkcheck` matrix against processes owned by each identity: 6 allowed stops; start and restart denied; paper-user stops denied; cutoff and unrelated units denied. Stops on any failure. |
| `49-cbp-smoke-sm261129d01-stop.rules` | Polkit rule: `cbp-smoke-stop` may use verb `stop` on exactly the six units, and every other systemd unit action is NO. Offline logic test (`polkit_rule_logic_test.js`): 52/52 outcomes as expected. |
| `rollback_stage2.sh` | Proceeds only if every drill unit is inactive. Removes the rule, plus the unit files that still match the manifest, and empty drop-in directories, then reloads. Keeps journals, state, release and accounts. |
| `emulate_unit.py`, `rehearsal_full_output.txt` | Rehearsal only (see below). |

## Rehearsal (container, SHOWN in `rehearsal_full_output.txt`)
- A tampered release (one byte added to `paper_engine.py`) was refused before any write: no user, no path.
- Stage 1 completed. The layout came out exactly as designed. As the paper user: renaming `runtime/config`, renaming `runtime`, writing `user.yaml` and writing the release all fail; creating new runtime subdirectories works. The stop user can't read the profile or write state.
- Stage 2 (file part) installed 14 files with matching digests, plus the rule. Rollback removed all 14 and the 6 directories. Re-running stage 1 refuses (`path exists`).
- Each unit's ExecStart ran under an approximation of its sandbox: read-only `/srv`, the unit's ReadWrite/ReadOnly/Bind paths, PrivateTmp, its User and UMask, and an **empty network namespace**, so no market-data calls were possible. Publisher, paper and strategy ran until the timeout with no filesystem or permission errors. The strategy recorded decisions (`no_public_ohlcv`, as expected with no network). Rules-refresh wrote `runtime/status/rules_refresh.json` as `cbp-ga-paper:cbp-rs-…` 0640 in the 2750 directory and exited 0 (`recorded_failure`).
- **Found during rehearsal:** on a fresh account, the strategy unit exits immediately with `StartupGuardError: unknown_position_state` (`services/execution/startup_guard.py`). The repo has no recorded decision on bootstrapping a fresh account. With the flat seed, it starts. This is decision D2.
- **Also found:** rules-refresh needs the release-specific group `cbp-rs-a4653e91113030a802ec` (`refresh_reader_group`). INACTIVE_PROVISIONING_PROPOSAL.md didn't name it; stage 1 creates it.
- Not rehearsed (no systemd, polkit daemon or D-Bus in the container): `daemon-reload`, Requisite and arming, the timer firing, the real polkit decision, the cutoff stop, journald and cgroups. Those are exactly what the host drill proves.

## Host run order (Codex)
1. On the Mac: `bash build_release.sh <repo> <out>`. It must print the code digest above. Copy `<out>`, this folder and the profile to the host.
2. Host, any time before Nov 30 11:00 UTC: `SEED_FLAT=yes bash stage_drill.sh <out> breakout-default-btc.yaml pip` and save the receipt. Then `MAN_SHA256=4540a970…a7b2 RULE_SHA256=8bcfbbee…c42a bash stage2_units_policy.sh drill_unit_manifest_sm261129d01.json 49-cbp-smoke-sm261129d01-stop.rules`, which must end `STAGE2 COMPLETE`. On a stop at either stage, run `rollback_stage2.sh` if stage 2 had begun, and report.
3. Mon Nov 30, operator on from 11:25 UTC (06:25 NY):
   - 11:30 UTC: run the R1 baseline check on the six units; all must be inactive.
   - 11:35 UTC: arm with `systemctl start cbp-smoke-sm261129d01-cutoff.timer`. `systemctl show -P NextElapseUSecRealtime` must show 2026-11-30 11:58:00 UTC.
   - 11:38 UTC: `systemctl start cbp-smoke-sm261129d01.target`. Within 60 s, confirm the publisher, strategy and paper services are active and the refresh timer is active (R1 sample). Take R1 samples at 11:43, 11:48 and 11:53. Don't stop anything manually unless a failure condition occurs.
   - 11:58 UTC: the cutoff fires. Save `journalctl -u cbp-smoke-sm261129d01-cutoff.service -o short-iso-precise` and `systemctl show -p Result,ExecMainStatus,ExecMainStartTimestamp,ExecMainExitTimestamp,User` for it. Save the six units' journals, and two R1 quiescence samples 5 s apart.
   - **PASS:** the cutoff service shows Result=success and status 0, running as `cbp-smoke-stop`; all six are inactive within 75 s; both quiescence samples are clean.
   - **FAIL:** anything else. If any unit is still active at 12:00:00 UTC, the operator stops the six manually and records FAIL. A manual stop is never counted as a pass.
4. After the drill, keep everything (journals, state, the timer's stamp evidence). Clearing the account and the users is a separate decision.

## Owner decisions (only these)
- **D1, supervision:** name the operator from 11:25 to about 12:05 UTC on Mon Nov 30, plus a backup or "none". Without this, Codex stops, as before.
- **D2, fresh-account start:** seed the brand-new paper account as flat during staging (cheapest safe default, audited and one-time). The alternative is adding `CBP_STARTUP_CONFIRM_FLAT=true` to the strategy unit. That changes reviewed bytes and would also apply after a restart with an open position, so I don't recommend it. Without either, the strategy won't start and the drill proves less.
- **D3, venv on the host:** stage 1 runs `pip install -r requirements-pinned.txt` (83 pins, no hashes) from PyPI on the host. These are the project's existing dependencies, not new ones.
