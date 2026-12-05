# R3 sm261129d01: ARM64 inactive staging candidate

Bot relation: BOT_RULES. Read-only host preflight observed the target
metadata; this revision was assembled and verified locally. No host
writes, accounts, installs, arming, service starts or trading.

## Why the original packet failed

The x86-64 packet was verified against its own lock and fixtures, not
against the intended server before build and review. The existing builder
required no target record, even though an earlier inventory named ARM64.
Stage 1 did enforce the x86-64 architecture on the real server and stopped
before writes. This corrects the target selection, not that refusal.

The strict SSH preflight at 2026-11-27T17:22:29Z observed
ubuntu-4gb-nbg1-3, aarch64, Python 3.12.3 and glibc 2.39.
TARGET_COMPATIBILITY.json records that observation, not an attestation
that the host is unchanged or ready for staging.

## Required gate for subsequent staging builds

Use this gated build entry point, not the preserved historical two-argument
x86-64 builder. Pass the intended host's observed compatibility receipt:

```bash
bash build_release.sh REPO OUT_DIR TARGET_RECEIPT.json
```

The builder rejects a missing or incompatible receipt before creating
OUT_DIR or invoking Git, and reports the receipt hash on success. On this
Mac, use native Git, Python, patch, tar and sort on PATH (the default
/usr/local/bin/git was Intel-only); e.g. prepend the Python framework bin
and then use /usr/bin:/bin:/usr/sbin:/sbin. The builder probes for a working
SHA-256 command. If the target changes, validate a matching artifact set
and record new observations rather than relabeling this packet.

Stage 1 independently rechecks the live hostname, Linux ARM64, CPython
3.12.3 and glibc >= 2.34 before any staging writes. It still checks the
source, profile, capacity, collisions and all 83 wheel hashes, and its
eventual install remains hash-required, binary-only and no-index.

## Packet and verification

- R3 base SHA256SUMS: 5f424098e2f713f35fbacea8a28d206f0e0a67cc58b3f275baefedd84323a982.
- Accepted timer-evidence SHA256SUMS: 4ce04884a6d21fc23dcccf9cdcf0dbaf9bbe835b217251134d003f6bda1a4256.
  The observer and its tests are reused unchanged, as are the unit
  manifest, policy, release/profile, stage 2, rollback and arming scripts.
  Item E remains independently accepted and separate, unchanged.
- All 83 versions unchanged. 55 portable wheels match the original
  hashes; 28 ARM64 replacements match the PyPI project JSON hashes in
  PYPI_ARM64_PROVENANCE.txt. Verified their target tags, Python requirements
  and required dependency closure. No source distributions or builds.
- Wheel binaries are outside Git at
  /Users/baitus/Documents/cryptkeep_data_archive/drill_sm261129d01_wheelhouse_arm64/.
  Verify the whole set with this packet's WHEELHOUSE_SHA256SUMS.
- The locked, no-index pip dry run selected all 83 wheels without
  installing them. The local release build reproduced both frozen digests:
  code 853be4e2c7b0791c95e2fe9a1280706dc3b3179c41aa95bbdf9b1e3f8f4977f6;
  full 1f9d4f7762918fc7b9b16e60e809a3052c659a91053057279d653b4ec0603d46.
- Gate regression: the old tool ignored an x86-64 target receipt and
  reached output creation and a Git stand-in. The new tool stops before
  both and rejects missing evidence, wrong host/ABI or inadequate glibc.
  This is not a Linux host install or service test.

Independent review scope: compatible lock and build/stage-1 gates only.
Do not re-review the accepted observer, item E or original unit files.
Preflight stopped at architecture; privilege, path, policy, roster and
capacity checks are still required before any later staging. No host
authorization follows from this packet.

What do I know that could change the owner's decision that I have not yet said?
The ARM64 dependency set exists at the original versions; a different
server or emulation is not needed to solve this blocker.
