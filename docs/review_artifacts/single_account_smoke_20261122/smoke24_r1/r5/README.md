# R5 delta (Claude, 2026-11-30): R4 scripts read the pinned run record (item 5) and the smoke24 Stage 1 variant (item 6)

Base: drill_sm261129d01_inactive_recovery_r4, SHA256SUMS b207ac4e51c620966c0ae84dbe0ac85c61e108069fea591773d027b3eaaf7291.
Offline only; not reviewed; not authorized for any host use. R4 itself is unchanged. With the drill's record
(`run_record.json` = `../run_record_sm261129d01.json`) every value equals the literal it replaced, and the R4 suite
passes on this copy (results in `test_r5_record_port_output.txt`).

Added:
- `run_record.json`: the release's record. Its pin is its one line in this packet's SHA256SUMS, which the owner
  pins as a whole, as for R4. A second, missing or wrong pin stops every script before anything else.
- `run_record.py`: byte copy of the canonical `../a1/run_record.py` (enforced by test).
- `release_params.py`: loads the record through the pin; Python scripts take their release values from it.
- `test_r5_record_port.py`: scope, equality and flow proof (below).

Changed (only lines that held a release literal, plus the listed moves):
- `drill_lib.sh`: release, accounts, reader group, smoke root, ledger, receipt, staging cutoff from the record
  (`run_record.py shell`, names prefixed `RR_`); derived release, state, account and rule paths must equal the
  record's. Exports MANIFEST, MANIFEST_SHA, RULE_FILE, RULE_SHA, FIRE, PREARM_CHECK_FROM, ARM_FROM, ARM_UNTIL and
  CUTOFF_TIMER for the scripts below. The R4 recovery lock directory is derived from the release (drill path only).
- `stage3_prearm.sh`: pre-arm and arm windows and the cutoff from the record. The upper bound is the record's
  `arm_until`; for the drill this equals R4's `fire - 600`, and for `smoke24` it closes before the anchor.
- `stage2_units_policy.sh`: manifest and rule hashes from the record.
- `rollback_all.sh`, `complete_inactive.sh`, `recover_release.sh`: manifest and rule names, cutoff-timer stamp path.
  The recovery source directory and wheelhouse remain the drill's (recovery path only; not the 24 h path).
- `r2_guard.py`: prefixes, the three names, manifest and rule hashes, smoke-root paths.
- `publish_rule.py`: rule hash, destination and temporary prefix.
- `stage2_verify.py`: prefix, prefixes, smoke root, manifest and rule hashes.
- `cutoff_proof.py`: prefix, cutoff time, stop account, journal start and the baseline check label (derived from
  the cutoff; the drill label stays "baseline 11:38-11:40 UTC").
- `test_isolated_paths.py`, `test_o215_paper.py`: the three byte-identity entries and the `REL=` line now covered
  by `test_r5_record_port.py`.

Item 6 (owner D4 option B), in this packet:
- `stage1_reuse.sh` (new): the smoke24 Stage 1. It runs only from `complete_inactive.sh` (staging lock, attempt ID,
  wall-clock budget, owned rollback), refuses a drill record, and writes nothing until every check passes:
  - the drill state is already root:root 0700 (`../d4/protect_drill_state.py`);
  - the smoke root holds only the drill's release and state (and the A1 health tree, if any);
  - this release's paths, rule, journal and timer stamp are absent;
  - `guard inventory stage1b`: no unit collision; the only identities present are the two reused accounts; the only
    policy file naming an identity is the drill's rule with its R4 bytes;
  - `stage1b_check.py preflight`: both reused accounts byte-equal their drill Stage 1 receipts, locked, nologin,
    `/nonexistent`, single group; the new reader group and health account do not exist; no process runs as either.
  It then creates the reader group and `cbp-smoke-health` (own group, member of the reader group) with ledger intents
  and receipts, checks them with R4's `verify-created-identities` and `stage1b_check.py identities` (the reader
  group's only member is the health account), and builds the release, venv (pip-freeze must equal the drill's), fresh
  state and the D2 flat seed exactly as `stage1_stage.sh` does.
- `release_params.py`: kind-dependent identity plan. Drill: R4's (create both accounts and the reader group).
  smoke24: reuse the two accounts; create the reader group and the health account.
- `r2_guard.py`: ledger pairing and `verify-created-identities` follow that plan (a smoke24 ledger cannot claim the
  reused accounts as created); `inventory stage1b`; for smoke24 the drill's pinned rule is the one allowed policy hit.
- `stage2_verify.py`: for smoke24, the Stage 1 ledger is checked against the plan, the reused accounts against the
  drill receipts, and the smoke root and its two parents against the drill's Stage 1 receipts (they are not this
  release's writes); `retained` after a smoke24 rollback checks the protected drill state and the reused accounts.
- `retained_stage1.py`: `reused_identities`, `drill_tree_protected`, and the drill rule's path and hash.
- `drill_lib.sh`: lock directory and preflight receipt line by kind (`/root/cbp-smoke24-<release>-incoming`).
- `complete_inactive.sh`: runs `stage1_reuse.sh` for smoke24 and `recover_release.sh` for drill records.
- `recover_release.sh`: refuses a smoke24 record.
- `seed_flat_position.py`: the seed note names the release from the state path instead of the drill literal.
- `stage1b_check.py`, `test_stage1b.py` (new).

Unchanged and why: `check_target_compatibility.py` (the host receipt taken for the drill; same host),
`isolated_runtime_checks.py` (release-code test), `stage1_stage.sh` (the drill's fresh Stage 1).

Not verifiable offline: host NSS for the new group and the health account; the drill's original Stage 1 ledger
still being exactly as R4's recovery verified it on 2026-11-30.

Proof (`test_r5_record_port.py`, with the R4 suite):
- only the listed files differ from R4; each removed R4 line held a drill literal or is a listed move; no added line
  holds one; no release literal is left in the record-driven scripts;
- the drill record yields every replaced R4 value in the shell library and in every Python module;
- a `smoke24` record (artifacts from `../render_release.py`) flows to all of them with nothing of the drill left;
- a changed, unpinned or doubly pinned record stops the shell library and each module.

Proof (`test_stage1b.py`, item 6): the reuse gate refuses any difference (UID, shell, home, lock, extra group, group
row, missing account) with no repair; preflight refuses an unprotected drill state, extra objects, an existing
release and existing new names; the identity gate refuses wrong membership or groups; a smoke24 ledger cannot claim
the reused accounts; only the drill rule with its R4 bytes is allowed; the drill record keeps R4's plan; the entry
refuses a drill record and any run outside the staging lock, writing nothing.

# R4 delta (Claude, 2026-11-29): atomic stop-rule publication and owner option A only

Base: drill_sm261129d01_inactive_recovery_r3, SHA256SUMS 7a83d8047c31a1695055bcb74bb9693f8301b237989cc15c375283fff06fc8fa.
Offline only; host use needs one separate owner authorization. Everything not listed below is byte-identical to r3.

Changed:
- `stage2_units_policy.sh`: the stop rule is no longer created by `file_new`, which made the watched
  `.rules` name appear at 0600 before chmod; polkitd (uid 991) failed to load it on 2026-11-28 (O-215).
  New `publish_rule_new` keeps the same precheck, `led intent` and `led file` fingerprint pairing,
  so rollback and inventory are unchanged.
- `publish_rule.py` (new): writes the exact rule (8bcfbbee...c42a) to a hidden same-directory name that
  does not end in `.rules`, verifies bytes, root:root and 0644 through the open descriptor, publishes with
  one no-replace hard link, removes the temporary name and verifies one link. It never removes or
  replaces a file under the watched name. Same mechanism as the reviewed rule-only tool, which loaded on
  the host 2026-11-29T15:30:10Z ("executing 5 rules", no error). A temporary name orphaned by a kill
  contains the release prefix, so the existing policy-directory inventory reports it.
- `stage2_verify.py`: owner option A (2026-11-29). Only the six paper-subject stop rows expect
  `nonauthorized`, which accepts pkcheck 1 (deny) or 2 (authentication challenge) and prints which one,
  for example `rc=2 challenge (noninteractive nonauthorization)`. A challenge is not reported as deny.
  The paper account is locked, nologin, has no home, sudo, admin group or rule mention, and its units run
  with NoNewPrivileges=yes (host read 2026-11-29T15:34Z). All 36 stop-subject rows stay strict and
  unchanged. A guard refuses `nonauthorized` outside paper stop rows.
- Tests: `test_stage2_verify.py` pass rule extended for `nonauthorized`; new `test_o215_paper.py`
  (14 cases, including failing-before for the old 0600 exposure and the r3 strict paper rows).

Unchanged: units/manifest (4a729e0c...), rule bytes, cutoff, evaluator, recovery, rollback, identities,
paper state, profile, wheel lock, deadlines (staging 2026-11-30T11:00Z) and grading.

# R3 ARM64: inactive timer verification and Stage 1 recovery

Bot relation: BOT_RULES. The exact prior packet passed live preflight
and Stage 1. Stage 2 stopped before policy sampling because the cutoff
service's reverse trigger was empty; rollback kept identities and paper
state, and removed the release and staged units/policy. This is an
offline correction and recovery candidate, not authorization to use it.

## Recovery of the existing attempt

- Recovery r2 SHA256SUMS
  2b4a5432fe4df39f4d4553852e933dd40d63d01b2fba2468194c6b9c3415a443
  fixed the deadline but failed independent review on attempt ownership
  and rollback quiescence. This delta addresses only those two findings.
- Recovery r1 (SHA256SUMS
  1d047dc4602343210d8a9d81d9ce4ebe48bb75ccf057c154d3d2c7c70833d126)
  preserved the trigger and retained-state checks but failed independent
  review on enforcement of the existing staging deadline. This delta
  changes deadline enforcement, not the verifier or retained-state checks.

- Previous independently reviewed packet SHA256SUMS:
  f72a25beb95b2e66370a9f9f389a6e2e432648725ead23a38e3e302255b548e7.
  The original Stage 1 ledger prefix ends at STAGE1_DONE and is pinned
  to the SHA-256 captured at Stage 1 completion. It must agree with the
  original success receipt. Neither old file is changed.
- Keep the two locked service accounts, three groups, root/state paths,
  profile and the one flat seed only on exact receipt/ownership/layout
  checks, effective group and process checks, and an immutable SQLite
  read. A missing, moved, unexpected, active or changed item is a STOP.
  Do not run fresh stage1_stage.sh, reseed, delete, or chown retained objects.
- After authorization, verify the exact small replacement packet and an
  unused private incoming destination. Preflight the live target, old
  source/wheels, empty release/unit/policy namespaces and real retained
  state. Use only the complete_inactive.sh entry point; it coordinates
  recover_release.sh and stage2_units_policy.sh with the pinned manifest
  and rule. Only the missing release and its 83-wheel venv are rebuilt;
  pip-freeze must match original Stage 1.
- The recovery ledger and receipt are separate, with recovery-r1 in their
  names. Stage 2 validates the retained receipts in memory and requires
  the new ledger to claim only release writes before it installs anything.
  All policy allow/deny/indeterminate behavior stays unchanged.
- The only entry point is complete_inactive.sh. It holds a nonblocking
  exclusive flock on the existing root-controlled incoming directory
  before it checks the recovery journal paths, and through forward work
  and any rollback. A fresh attempt ID identifies the first receipt line;
  existing, wrong-attempt or unprovable receipts are not adopted.
- Automatic rollback is limited to an owned, normally returned failure
  with no remaining process in the forward OS group and no unanswered
  manager reload. Stage 2 records reload intent before the call and
  records acknowledgement only after the synchronous systemd v255
  Reload reply. The existing rollback still checks jobs and staged
  processes before removing owned files. A time limit, interruption,
  lingering process, or indeterminate manager operation means preserve
  and report disk residuals, not retry or run rollback by hand. The disk
  snapshot does not establish runtime state. Leave both sets of receipts
  and incoming evidence intact. The reviewed post-rollback checks prove
  the retained baseline, not an empty host.
- The live preflight and inactive stages must finish before
  2026-11-30 11:00 UTC. The wrapper gives the forward path one timeout:
  the lesser of 600 seconds or the remaining time minus ten seconds
  (including room for the five-second forced termination grace). Fresh
  clock checks guard mutations and forbid a late PASS. Failure recovery
  and its read-only reconciliation may continue after the deadline only
  when the ownership and quiescence gates pass; they cannot turn failure
  into PASS. On success verify both stage
  markers and the exact eight units inactive/static, neither timer armed,
  no queued action or paper-account processes. No start, enable, arm,
  or paper launch.

## Timer proof

The failed verifier inspected cutoff.service before referencing the
inactive cutoff timer. In [systemd v255](https://github.com/systemd/systemd/blob/v255/src/core/timer.c#L188)
loading the timer creates its trigger dependency. The existing
[RefUnit method](https://github.com/systemd/systemd/blob/v255/src/core/dbus-manager.c#L820)
loads units before holding them. Reuse the already reviewed evidence
holder, which references the cutoff timer first and pins exactly the
eight units for the unchanged property checks. Closing the bus releases
the references. TriggeredBy, Triggers and target/active-state assertions
remain strict; a live reread is required to prove this is the host cause.

## Identity guard correction

- Prior independently accepted GetAll packet SHA256SUMS:
  974bfaf72517d7a0cb7e3ede31347d06a5a3f3d14f966a302398719c39826564.
- Dalton rejected the first NSS packet SHA256SUMS
  c60de52c10df6a4b015e01e6c4e7e04709d051f1730aea223b85928eda819027:
  the group-only name was omitted from passwd and named static records
  could hide a conflicting numeric ID when no numeric filename existed.
- Keep the files-only profile. Also accept only the observed exact
  `files systemd` order with default actions in both passwd and group
  and the sole root PID 1 DynamicUser provider. No unknown sources,
  provider alternatives, stale/malformed data, fallbacks, or config edits.
- Reserve all three names in both passwd and group, without adding a
  third user to the creation roster. An existing local user with the
  group-only name blocks staging and remains visible to rollback's idle check.
- For those reserved names and locally allocated IDs, check local
  records, static drop-ins (five v255 source paths),
  typed DynamicUser lookups and effective NSS agreement. Direct
  [UserDatabase](https://systemd.io/USER_GROUP_API/) NoRecordFound from
  the validated PID 1 UNIX socket is required in the observed profile.
  getent exit 2 alone is not authoritative. Any dynamic or static
  collision in the target names or allocated IDs is a stop.
- Check actual name and numeric metadata in root-owned, world-readable
  primary drop-ins, even without a numeric symlink. Verify numeric indexes
  against their same-directory primary records, refuse ambiguous metadata
  (including machine-specific overrides), and compare identities before
  and after the read. Do not open privileged companion files or emit
  unrelated records. This is not a lock across identity providers.
- After stage 1 creates the reviewed identities, bind all five local
  records and their effective numeric identities to the ledger before
  release copy, venv install, or the flat seed. Stage 2 and rollback
  use the same reader; rollback still does not remove identities.
- [v255 source](https://github.com/systemd/systemd/blob/v255/src/shared/userdb-dropin.h#L8)
  includes /usr/local/lib/userdb in addition to the four locations
  sampled by the historical diagnostic. The new offline guard checks
  all five. Linux PID 1 transport and post-creation semantics still
  need separately authorized evidence; no atomic global NSS snapshot.

## Manager inventory correction

- Preserved isolated ARM64 base SHA256SUMS:
  8d2a525d72c0483f0acc8f09839ba2af2616aee53a952b3cb98ad7eb9a662261.
- Independent review rejected the first typed packet
  e83a1f370216fd5789f5b3feae27e41daff28aecf9bf29e39c69b33552bb2857:
  its three Get calls could pair outdated aliases with a newer active state.
- The live record at 20:51:58 UTC on Nov 27 was an active
  `dev-disk-by\x2ddiskseq-10.device`. Formatted Names quoted the whole
  string and escaped the backslash; whitespace splitting compared display
  syntax to the canonical Id and rejected the record.
- Retain the same full unit and unit-file enumerations. For every loaded
  name, read Id, Names and ActiveState from one typed D-Bus Properties.GetAll
  reply for the systemd Unit interface via system `busctl call --json=short`.
  Ignore other Unit properties. Require the expected shape and types, no
  duplicate keys, both the requested name and returned Id in the alias
  array, and a shared 45-second loaded-property deadline. Do not fall
  back to display parsing. Jobs, two-prefix collision checks, file/symlink
  scanning, identities, and inactive-only rollback rules remain. The
  per-unit reply is not an atomic snapshot across the entire manager.
- [systemd 255 busctl manual](https://www.freedesktop.org/software/systemd/man/255/busctl.html)
  and [v255 busctl call source](https://github.com/systemd/systemd/blob/v255/src/busctl/busctl.c#L1857)
  describe typed replies. The test fixtures exercise captured text and
  typed counterparts plus the stale-alias false-pass condition offline;
  no live typed probe is part of this delta.

The prior identity and GetAll protections remain unchanged. The recovery
adds bounded read-only receipt parsing, the recovery journal path, and the
new release-only entry point. Application, units, profile, wheel lock,
cutoff observer, and evaluator remain byte-identical to the previous packet.

## Scope

- Preserved ARM64 base: SHA256SUMS
  be48316bd79bec8fec0f0e04dde1c9b1517535c5086153a0ee66fdd41cba2db8.
- The dedicated /srv/cryptkeep-smoke path must not exist at all, even
  as an empty directory or dangling symlink. A later approved stage 1
  creates it and its releases/state parents as root:root 0755 with ledger
  receipts. Stage 2 requires those receipts. Existing shared paths are
  not adopted, modified, or added to rollback scope.
- The 14 manifest install paths, cutoff service/timer, six stop operands,
  timings, policy, paper profile, wheel lock, and evidence evaluator are
  unchanged. Only four work-service bodies change: release/state paths,
  bind paths, and the publisher's explicit smoke flag.
- The builder verifies the original tree against its accepted digests,
  then binds three entry-point changes: smoke publisher and rules-refresh
  roots plus prearm cache lock recognition for the isolated BTC account.
  Ordinary Group A still uses /srv/cryptkeep. No checked-out app source or
  trading settings are changed.

## Offline verification

From the repository root, use an absolute PKG pointing here and an unused
output path OUT:

```bash
(cd "$PKG" && shasum -a 256 -c SHA256SUMS)
bash "$PKG/build_release.sh" "$PWD" "$OUT" "$PKG/TARGET_COMPATIBILITY.json"
python3 -B -m unittest discover -s "$PKG" -q
PYTHONPATH="$OUT:$PKG" .venv/bin/python -BP -m unittest isolated_runtime_checks -q
```

On the Mac use native Git, Python, patch, tar and checksum tools on PATH.
The inherited fixtures create temporary files beside their modules. If the
repo is sandboxed read-only, copy this packet to a writable scratch
directory alongside the original ARM64 packet and both frozen patches
(or links to those inputs); run discovery against the scratch copy.
Runtime tests use stand-ins and perform no provider, service, or account
calls. No new wheel downloads or installs; use the unchanged 83-wheel
lock and existing drill_sm261129d01_wheelhouse_arm64 archive.

- Unit manifest SHA-256: 4a729e0cf581febb542b393e9a88a62f545fc855b4c3ef614ef2eee35dbaca4d.
- Release code SHA-256: 1d5027d0bc2b22c50df7f120afa10a2ebe92f93e169b19cd66769b0ef3c6d895.
- Full release SHA-256: 9071974664fcc49d1286908dfe083910e0c95f2b943971ec23cbe50cfbbef28e.

## Boundary for the next authorized host step

Follow the receipt-bound recovery order above, not the old fresh-root
preflight. Verify exact retained ownership and history rather than adopting
arbitrary existing paths. Staging may restore the paper venv and install
inactive units and stop policy. It may not arm or launch the drill. If dates
or any host prerequisite no longer hold, stop rather than changing them.

What do I know that could change the owner's decision that I have not yet said?
No change to the shared installation is needed. A fresh, isolated path
can remove the preflight blocker but does not demonstrate a working cutoff.
