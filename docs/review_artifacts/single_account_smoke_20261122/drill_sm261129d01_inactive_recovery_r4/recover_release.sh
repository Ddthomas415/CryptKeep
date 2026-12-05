#!/bin/bash
# Rebuild only release/venv after authenticating retained Stage 1 state. Starts nothing.
set -euo pipefail
umask 022
PKG=$(cd -- "$(dirname -- "$0")" && pwd -P)
. "$PKG/drill_lib.sh"
[[ $# = 0 && $EUID = 0 ]] || die "staging identity"
require_recovery_attempt
require_staging_window
old=/root/cbp-drill-sm261129d01-arm64-isolated-incoming
SRC=$old/rebuilt
WH=$old/drill_sm261129d01_wheelhouse_arm64
MAN=$PKG/drill_unit_manifest_sm261129d01.json
safe_existing_dir "$old"
safe_existing_dir "$SRC"
safe_existing_dir "$WH"
for p in "$LEDGER" "$RECEIPT" "$RULE_DEST" "${R%/*}" /var/lib/systemd/timers/stamp-cbp-smoke-sm261129d01-cutoff.timer; do
  [[ ! -e "$p" && ! -L "$p" ]] || die "existing $p"
done
for p in / /srv /root /etc/systemd/system /etc/polkit-1/rules.d; do safe_existing_dir "$p"; done
/usr/bin/python3.12 -IB "$PKG/check_target_compatibility.py" live || die "target incompatibility"
/usr/bin/python3.12 -IB "$PKG/release_layout.py" source "$SRC" || die "source release layout mismatch"
[[ $(tree_digest "$SRC") == "$FULL_DIGEST" ]] || die "release full digest mismatch"
guard source "$SRC"
(cd "$WH" && sha256sum --strict --quiet -c "$PKG/WHEELHOUSE_SHA256SUMS") || die "wheel digest mismatch"
[[ $(ls -A "$WH" | wc -l) -eq 84 && -z $(ls -A "$WH" | grep -v -e '\.whl$' -e '^WHEELHOUSE_SHA256SUMS$') ]] || die "wheelhouse layout"
[[ $(df --output=avail -k /srv | tail -1) -gt 2097152 ]] || die "insufficient /srv capacity"
guard inventory stage2 $UNIT_DIRS || die "manager and policy inventory"
/usr/bin/python3 -IB "$PKG/stage2_verify.py" retained "$MAN" || die "retained Stage 1 evidence mismatch"

require_staging_window
(umask 077; set -C; : > "$LEDGER"; : > "$RECEIPT")
mark_recovery ATTEMPT
led ledger "$LEDGER" R3
log "recovery preflight OK; original receipts, identities and flat state are read-only"
mkdir_new "${R%/*}" root root 0755
mkdir_new "$R" root root 0755
guard copy "$SRC" "$R" "$LEDGER"
/usr/bin/python3.12 -IB "$PKG/release_layout.py" staged "$R" || die "staged release layout mismatch"
[[ $(tree_digest "$R") == "$FULL_DIGEST" ]] || die "staged release digest mismatch"
require_staging_window
led intent "$R/.venv" venv
/usr/bin/python3.12 -m venv "$R/.venv"
"$R/.venv/bin/python" -m pip install --no-input --disable-pip-version-check --no-index --find-links "$WH" --require-hashes --only-binary=:all: \
  -r "$PKG/requirements-hashed-cp312-linux_aarch64.txt" >>"$RECEIPT" 2>&1 || die "venv install failed"
freeze=$("$R/.venv/bin/python" -m pip freeze --disable-pip-version-check | LC_ALL=C sort | sha256sum | cut -d' ' -f1)
[[ $freeze == 771857087ee26c78fa3c4fbd33ae4352d45e5443b08852b6ddceb1e85f73afa9 ]] || die "venv differs from original Stage 1"
led tree "$R/.venv" "$(guard tree "$R/.venv")"
require_staging_window
led note STAGE1_DONE -
log "RECOVERY RELEASE COMPLETE; release $FULL_DIGEST; venv $freeze; no accounts or state written"
