# R3 ARM64: isolated smoke staging candidate

Bot relation: BOT_RULES. Prior read-only host preflight observed ARM64
and rejected the shared /srv/cryptkeep ancestor. This packet is an offline-only
delta, not a host check, install, cutoff test, or launch authorization.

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
