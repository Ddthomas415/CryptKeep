# What resuming R10 needs (owner decision digest row 4; queue Q40; 2026-11-15T20:3xZ; read-only)

R10 (heartbeats and encrypted off-server backups) was STOPPED by the owner 2026-11-12T04:48:51Z; a Codex inference
that it had resumed was withdrawn 2026-11-13 (O-155). This note only lists, from the receipts, what exists offline and
what a resumption would have to decide and build. It recommends nothing be started.

## Accepted offline (source + synthetic tests; no provider, host, account or key used)
| Piece | Receipt | What it does |
|---|---|---|
| Local bundle core: `create_bundle`, `verify_bundle`, `restore_to_new` | `group_a_backup_bundle_20261111` (ACCEPTED_WITH_RISK 2026-11-11T22:28Z) | private local bundle + checksummed manifest from query-only SQLite handles and frozen byte streams |
| Acquisition bridge: `acquire_bundle` for nine declared account roots (quiescent) | `group_a_backup_acquisition_20261111` (ACCEPTED_WITH_RISK 23:32Z) | inventories the data trees, refuses unmapped stores, freezes into one spool |
| Active recording prefixes + shared-object recovery | `group_a_backup_prefix_20261112` (ACCEPTED_WITH_RISK 2026-11-12T01:55Z) | bundles the R6 decision journals/CAS while recording continues |
| Backup unit fragment | `group_a_unit_composition.py` `_backup_fragment` (composition v3 accepted) | `<prefix>-backup.service` in the roster; `backup_failed` watcher rule exists |

## Not done, with the reason recorded
| Gap | Record |
|---|---|
| Native encryption/transport executor: two attempts on the Mac ended with the sandboxed canary subprocess killed by SIGABRT (2026-11-12T17:25Z, 17:44Z); cause UNVERIFIED (no crash report inspected) | `group_a_backup_native_20261112` |
| Provider: MEGA selected as primary (2026-11-11), TeraBox optional; no account, client, key or upload exists | PROJECT_STATE owner decisions |
| Independent heartbeat provider: unresolved (which provider, what emits the heartbeat, who is paged) | spec section 8; PROJECT_STATE R10 row |
| Retention/rotation of remote bundles; restore drill from the remote copy ("backup restored", pack F-row) | pack step 2 |
| Secret handling for the encryption key and provider credential on the server (`/run/credentials` pattern as for R3) | credential policy |

## If the owner resumes (minimum sequence, each an approved task)
1. Decide the executor: fix the native SIGABRT on the Mac (diagnose, not retry), or move the native attempt to the
   Linux server where the unit will run (the Mac sandbox is not the production path) — Codex, server access.
2. Provision MEGA (owner: account; agents: no credentials typed) and define the credential mount for the backup unit.
3. One local-to-remote round trip of a synthetic bundle, hash-verified, restore-tested into a fresh directory (R10's
   own acceptance test); record size and duration (feeds BA-59: backups double whatever is kept).
4. Heartbeat: pick the provider; emit from the watcher cycle (it already runs every 30 s) so one component owns
   liveness; this also closes BA-62.
5. Schedule: backup unit on a timer (daily full of ledgers/state; hourly prefix bundle of the journals), retention
   policy (collector_storage part 2 proposal 1), restore drill monthly.
Without 1-3, the pack's F7 and "backup restored" rows cannot pass and BA-62 stays open; waiving them in writing is
the alternative the reconciliation lists (conflict #2).

## Owner decision 2026-11-16T08:4xZ: heartbeat + bundle/acquisition cores resume; MEGA stays stopped. First independent tests (Claude; Stream B)
The cores already carry 30 (bundle) + 12 (acquisition) synthetic tests (`tests/test_group_a_backup_bundle.py`,
`tests/test_group_a_backup_acquisition.py`: nine-root round trips under a real concurrent WAL writer, tamper/symlink/
hardlink/permission refusals, deadline and fsync failures, never-overwrite). What they do not show, and what the
first independent exercise must show, in order:
1. **Round trip on a real-shaped state** (not fixtures): the smoke-run account's stopped state root →
   `acquire_bundle` → `verify_bundle` → `restore_to_new` into a scratch root → byte-equal SQLite files and journals/CAS
   (`SHA256SUMS` diff empty) → `replay_runner_decisions.py` on the restored journal = 100%. This is also BA-72 steps
   2-4 and the pack's "backup restored" row, run once on the smoke-run evidence copy (Claude can run it offline on the
   copies in the evidence folder; no server access needed).
2. **Size and duration** of the bundle for one account-day (feeds BA-59: backups double what is kept).
3. **Heartbeat** (T9): the offline tests in the BA-62 design; the first real ping only after the owner's account exists.
Nothing in this resume touches MEGA/TeraBox, restic/rclone, credentials or the native executor (SIGABRT cause still
unverified and out of scope until the owner says otherwise).
