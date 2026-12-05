#!/bin/bash
# Verify the frozen tree first, then apply and verify the smoke-only path delta.
# Args: REPO_DIR OUT_DIR(new) TARGET_RECEIPT. Writes only OUT_DIR. Needs git, patch, Python and sha256sum.
set -euo pipefail
[[ $# == 3 ]] || { echo "STOP: build requires REPO_DIR OUT_DIR TARGET_RECEIPT" >&2; exit 3; }
HERE=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
python3 -IB "$HERE/check_target_compatibility.py" receipt "$3"
REPO=$1; OUT=$2
BASE=109177b0d4f223bcf0fb91dd045df376b135a5c9
SMOKE=f4ef67d57637e180662a60a04666c3bb904ea174b66f3f332784f3b6bfb68023
CUT=2b871457e7cb2b7a86ce52edc03d694ee239627e37efcfda81c710706e3d2f2f
CODE_DIGEST=853be4e2c7b0791c95e2fe9a1280706dc3b3179c41aa95bbdf9b1e3f8f4977f6   # files outside docs/
FULL_DIGEST=1f9d4f7762918fc7b9b16e60e809a3052c659a91053057279d653b4ec0603d46   # every file (14652), no symlinks
if sha256sum </dev/null >/dev/null 2>&1; then
  HASH=(sha256sum)
elif shasum -a 256 </dev/null >/dev/null 2>&1; then
  HASH=(shasum -a 256)
else
  echo "STOP: no working SHA-256 command" >&2; exit 3
fi
sha(){ "${HASH[@]}" "$@"; }
PK=$REPO/docs/review_artifacts/single_account_smoke_20261122
[ "$(sha "$PK/smoke.patch" | cut -d' ' -f1)" = $SMOKE ] && [ "$(sha "$PK/cutoff.patch" | cut -d' ' -f1)" = $CUT ] || { echo "patch digest mismatch"; exit 3; }
[ ! -e "$OUT" ] && [ ! -L "$OUT" ] || { echo "OUT exists"; exit 3; }
mkdir -p "$OUT"
GIT_OPTIONAL_LOCKS=0 git -C "$REPO" archive --format=tar $BASE | tar -x -C "$OUT"
( cd "$OUT" && patch -p1 --dry-run -s < "$PK/smoke.patch" && patch -p1 -s < "$PK/smoke.patch" \
             && patch -p1 --dry-run -s < "$PK/cutoff.patch" && patch -p1 -s < "$PK/cutoff.patch" )
got=$(cd "$OUT" && find . -path ./docs -prune -o -type f -print0 | LC_ALL=C sort -z | xargs -0 "${HASH[@]}" | sha | cut -d' ' -f1)
[ "$got" = $CODE_DIGEST ] || { echo "CODE DIGEST MISMATCH: $got"; exit 3; }
full=$(cd "$OUT" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 "${HASH[@]}" | sha | cut -d' ' -f1)
[ "$full" = $FULL_DIGEST ] || { echo "FULL DIGEST MISMATCH: $full"; exit 3; }
[ -z "$(cd "$OUT" && find . -type l)" ] || { echo "symlink in release tree"; exit 3; }
python3 -IB "$HERE/isolated_release_paths.py" "$OUT"
got=$(cd "$OUT" && find . -path ./docs -prune -o -type f -print0 | LC_ALL=C sort -z | xargs -0 "${HASH[@]}" | sha | cut -d' ' -f1)
full=$(cd "$OUT" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 "${HASH[@]}" | sha | cut -d' ' -f1)
[ "$got" = 1d5027d0bc2b22c50df7f120afa10a2ebe92f93e169b19cd66769b0ef3c6d895 ] && [ "$full" = 9071974664fcc49d1286908dfe083910e0c95f2b943971ec23cbe50cfbbef28e ] ||
  { echo "ISOLATED RELEASE DIGEST MISMATCH: code $got full $full"; exit 3; }
echo "release tree OK: $OUT code $got full $full"
