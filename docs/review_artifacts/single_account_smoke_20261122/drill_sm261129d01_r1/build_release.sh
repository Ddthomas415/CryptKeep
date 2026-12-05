#!/bin/bash
# Build the drill release tree from git: 109177b0d + smoke.patch + cutoff.patch, then check the code digest.
# Args: REPO_DIR OUT_DIR(new). Writes only OUT_DIR. Needs git, patch, sha256sum (or shasum -a 256).
set -euo pipefail
REPO=$1; OUT=$2
BASE=109177b0d4f223bcf0fb91dd045df376b135a5c9
SMOKE=f4ef67d57637e180662a60a04666c3bb904ea174b66f3f332784f3b6bfb68023
CUT=2b871457e7cb2b7a86ce52edc03d694ee239627e37efcfda81c710706e3d2f2f
CODE_DIGEST=853be4e2c7b0791c95e2fe9a1280706dc3b3179c41aa95bbdf9b1e3f8f4977f6   # files outside docs/
FULL_DIGEST=1f9d4f7762918fc7b9b16e60e809a3052c659a91053057279d653b4ec0603d46   # every file (14652), no symlinks
sha(){ if command -v sha256sum >/dev/null; then sha256sum "$@"; else shasum -a 256 "$@"; fi; }
PK=$REPO/docs/review_artifacts/single_account_smoke_20261122
[ "$(sha "$PK/smoke.patch" | cut -d' ' -f1)" = $SMOKE ] && [ "$(sha "$PK/cutoff.patch" | cut -d' ' -f1)" = $CUT ] || { echo "patch digest mismatch"; exit 3; }
[ ! -e "$OUT" ] || { echo "OUT exists"; exit 3; }
mkdir -p "$OUT"
GIT_OPTIONAL_LOCKS=0 git -C "$REPO" archive --format=tar $BASE | tar -x -C "$OUT"
( cd "$OUT" && patch -p1 --dry-run -s < "$PK/smoke.patch" && patch -p1 -s < "$PK/smoke.patch" \
             && patch -p1 --dry-run -s < "$PK/cutoff.patch" && patch -p1 -s < "$PK/cutoff.patch" )
got=$(cd "$OUT" && find . -path ./docs -prune -o -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum 2>/dev/null | sha256sum | cut -d' ' -f1 || true)
[ -n "$got" ] || got=$(cd "$OUT" && find . -path ./docs -prune -o -type f -print0 | LC_ALL=C sort -z | xargs -0 shasum -a 256 | shasum -a 256 | cut -d' ' -f1)
[ "$got" = $CODE_DIGEST ] || { echo "CODE DIGEST MISMATCH: $got"; exit 3; }
full=$(cd "$OUT" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum | cut -d" " -f1)
[ "$full" = $FULL_DIGEST ] || { echo "FULL DIGEST MISMATCH: $full"; exit 3; }
[ -z "$(cd "$OUT" && find . -type l)" ] || { echo "symlink in release tree"; exit 3; }
echo "release tree OK: $OUT code $got full $full"
