# R3 ARM64: isolated smoke with typed snapshots and bounded identity checks

Bot relation: BOT_RULES. Live read-only GetAll inventory passed, then
stopped on the files-only NSS guard. This packet corrects both independent
review blockers in the first NSS delta. It is not a host check, install,
cutoff test, or launch authorization.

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

Relative to the accepted GetAll packet, only the guard's identity read,
one stage 1 identity gate, its tests, this README and the checksum file
change. Application, units, wheel lock, cutoff and evaluator are unchanged.
The delta from the rejected NSS packet changes no stage script.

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

Use only this packet's paths and pins. Do not reuse the previous
preflight's hard-coded shared path. Read-only preflight must confirm
secure root-owned ancestors, absence of the new root and all other
destinations (including dangling links), capacity on /srv, host
compatibility, and the existing full identity, policy, alias, unit and job
inventory. Use the existing reviewed stage ordering with stage 1 and
inactive stage 2 only, if approved. Staging may install the paper venv
and inactive unit files; it may not arm or launch the drill. If dates,
supervision or any host prerequisite no longer hold, stop rather than
changing them. The new root's availability and real host permissions
have not been checked.

What do I know that could change the owner's decision that I have not yet said?
No change to the shared installation is needed. A fresh, isolated path
can remove the preflight blocker but does not demonstrate a working cutoff.
