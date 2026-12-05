# Drill sm261129d01, R1 correction bundle (Claude implements, Codex reviews and runs on the host)

Supersedes `../drill_sm261129d01/`, which Codex REJECTED on 2026-11-26. That folder is kept unchanged for the record.
Written and rehearsed by Claude 2026-11-26 13:36–13:54 UTC in a disposable cloud container. Claude has no host access.
Nothing here is installed, scheduled or started.

Goal (unchanged): one BTC breakout paper account runs for about 20 minutes under real systemd. At 2026-11-30 11:58:00 UTC
(Monday, 06:58 New York) the cutoff timer fires, and `cbp-smoke-stop` stops all six units. `cutoff_proof.py` proves that
stop, or reports FAIL. This does not test the BTC+ETH trend candidate or profitability, and it is not the 24-hour run.

## Codex findings → fixes → evidence
| # | Finding | Fix | Evidence (SHOWN, container) |
|---|---|---|---|
| 1 | Rollback could delete a policy file this attempt didn't create, and left the stage-1 release in place | Every write goes to `$LEDGER` the moment it succeeds (`drill_lib.sh`). `rollback_all.sh` undoes only ledgered writes, newest first, and only if their bytes or tree digests are unchanged. Changed files and non-empty directories are kept and listed. Accounts are removed only once they own no files. Rollback never stops units and never touches journals. | R5: a foreign rule at the drill path makes stage 2 stop; after rollback the rule is still there (`ceccbe1c…`) and nothing else is left. R4/R10: files created by processes are kept and reported. R6/R7: clean rollback, zero residual. R8: stage 1 killed mid-copy; everything ledgered is undone, and the unverifiable half-copied release is kept and reported. |
| 2 | Preflight didn't establish that staging was safe | `preflight_collisions` runs before any write. It covers both prefixes (`cbp-smoke-`, `cbp-group-a-`) across 14 unit directories (aliases, drop-ins, transient, generator), `list-units --all`, `list-unit-files`, queued jobs, polkit and sudoers mentions, users and groups, and safe existing ancestors. Existing parent directories are only checked, never modified (`mkdir_new` refuses existing paths). The release is bound to its **full** digest `1f9d4f77…3d46` (all 14,652 files, no symlinks), checked before the copy and again after. The receipt records the venv pip-freeze digest and the full ledger digest. | R1: preflight OK and stage 1 complete; `/srv`, `/srv/cryptkeep`, `releases` and `state` owner/mode unchanged. R9: a one-byte doc change is refused before any write. `build_release.sh` now also pins the full digest; the Mac git build gave it at 13:39Z. |
| 3 | A permission-check error counted as a denial | `pkcheck` exit 0 means allow, 1 or 2 means deny, and anything else **stops the run as INDETERMINATE**. Before the queries, each test subject's UID is checked in `/proc`. Effective unit settings are verified after reload: LoadState and ActiveState, FragmentPath, NeedDaemonReload, exactly one drop-in per armed unit, `User=` of every service, and the cutoff's exact ExecStart argv. The allowed stops act as positive controls. | R1: 27 queries, 0 wrong. R6: pkcheck rc 127 → STOP INDETERMINATE, and rollback is clean. R7: a policy that denies everything fails the 6 positive controls → STOP. |
| 4 | The rules cache was never shown to be usable | `stage3_prearm.sh` runs the commissioning-pack provisioning (`refresh_market_rules.py --paper-state-dir … --symbols BTC-USD`, a public GET), then `check_rules_cache.py`. That check exits 0 only if the cache is fresh within the 6 h TTL, active, and has qty step, price tick and a minimum. It also re-checks the flat position. It arms the timer only with `ARM=1` after every check passes, and checks NextElapse is 11:58:00 UTC. It refuses to arm within 10 minutes of the cutoff. | R2: in an empty network namespace, provisioning fails → STOP, not armed. R3: missing → 1, fresh and usable → 0, stale (7 h) → 1, inactive → 1. |
| 5 | The shutdown test could falsely pass | `cutoff_proof.py baseline` records the live processes after start. `watch` (from 11:56) samples every second until the cutoff service starts, waits for it to finish, saves **both** cutoff journals and the six units' manager journals, takes two quiescence samples ≥5 s apart, and checks the baseline PIDs are gone. `evaluate` passes only if 16 checks hold: a sample within 3 s before the cutoff shows the same three processes active (same MainPID, InvocationID, NRestarts); each stop job finished inside the cutoff service's own run; the cutoff ran as `cbp-smoke-stop`, Result=success, between 11:58:00 and 11:58:03; finished within 75 s; and no operator action. | `test_cutoff_proof.py`, 14/14: a good drill passes. Each of these fails as expected: exit before the cutoff, sampling gap, restart, wrong user, stops by someone else, re-activation, manual cutoff start, failed cutoff, missing timer journal, 80 s stop, failed instead of stopped, operator action, PID still alive. |

Also, on Codex's recommendations:
- **Dependencies:** a hash-verified bundle replaces the PyPI install. It's 83 wheels for CPython 3.12 linux x86_64 (`WHEELHOUSE_SHA256SUMS`, `requirements-hashed-cp312-linux_x86_64.txt`), installed with `--no-index --require-hashes --only-binary=:all:`. Stage 1 refuses unless the host is x86_64 with `/usr/bin/python3.12`. The installed set equals the reviewed test venv minus pytest and its three dependencies. A tampered hash refuses to install. R10: all four services start on this venv in the emulated sandbox. The wheels are 129 MB, so they're stored outside the repo (see the bottom of this file).
- **Flat seed:** one-time only. `seed_flat_position.py` now refuses unless the account `data/` directory is completely empty. It is not a permanent startup bypass.
- **Status group** `cbp-rs-a4653e91113030a802ec` is created and ledgered explicitly in stage 1.

## Still not proven offline
Real systemd behaviour: reload, Requisite and arming, the timer firing, the polkit decision through D-Bus, the actual stop, journald field names (`JOB_TYPE`, `JOB_RESULT` on manager messages) and cgroups. `cutoff_proof.py` collection is untested against a real manager; only its `evaluate` logic is. Host Python, architecture and glibc are UNVERIFIED (stage 1 checks them). The emulated unit starts approximate the sandbox; they're not systemd.

## Host run order
1. Mac: `bash build_release.sh <repo> <out>` must print code `853be4e2…` and full `1f9d4f77…`. Copy `<out>`, this folder, the profile and the wheelhouse to the host.
2. Host, before Mon Nov 30 11:00 UTC:
   - `SEED_FLAT=yes bash stage1_stage.sh <out> breakout-default-btc.yaml <wheelhouse>`
   - `bash stage2_units_policy.sh drill_unit_manifest_sm261129d01.json 49-cbp-smoke-sm261129d01-stop.rules`
   - Any STOP: `bash rollback_all.sh`, then report its residual list.
3. Mon Nov 30, primary and backup on from 11:20 UTC:
   - 11:25: `bash stage3_prearm.sh` (checks only).
   - 11:33: `ARM=1 bash stage3_prearm.sh` (provisions and checks the cache, re-checks flat, arms, checks NextElapse).
   - 11:38: `systemctl start cbp-smoke-sm261129d01.target`; then within 2 min, `python3 cutoff_proof.py baseline /root/drill-proof`.
   - 11:43, 11:48, 11:53: R1 samples.
   - 11:56: `python3 cutoff_proof.py watch /root/drill-proof` (it ends about 12:00 with PASS or FAIL). If it prints `OPERATOR: units still active`, stop them manually. The drill is then FAIL.
   - Afterwards: keep `/root/drill-proof`, the receipt, the ledger and the journals. Rollback is a separate step.

## Decisions for the owner
- **D1:** a primary **and** a backup for Mon Nov 30 11:20–12:05 UTC (06:20–07:05 New York), per the accepted supervision rule. "None" does not satisfy it.
- **D2:** a one-time flat seed into a verified-empty paper account. Codex recommends this; so do I.
- **D3:** the hash-verified wheel bundle instead of PyPI on the host. Codex recommends this; so do I.

Wheelhouse location: `~/Documents/cryptkeep_data_archive/drill_sm261129d01_wheelhouse/` (83 wheels plus `WHEELHOUSE_SHA256SUMS`, downloaded on the Mac 2026-11-26 with `--require-hashes`; all 83 match).
