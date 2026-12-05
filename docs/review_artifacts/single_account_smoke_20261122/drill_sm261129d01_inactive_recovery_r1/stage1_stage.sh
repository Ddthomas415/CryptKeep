#!/bin/bash
# Stage 1 (root, once): identities, release, venv, state, profile, optional flat seed. Starts nothing.
# Args: RELEASE_DIR (from build_release.sh)  PROFILE_YAML  WHEELHOUSE_DIR
# Every write is appended to $LEDGER the moment it succeeds; rollback_all.sh undoes only those, and only if unchanged.
set -euo pipefail; umask 022
. "$(dirname "$0")/drill_lib.sh"
PKG=$(cd "$(dirname "$0")" && pwd); SRC=$1; PROFILE=$2; WH=$3
[ "$(id -u)" = 0 ] || die "not root"
[ ! -e "$LEDGER" ] || die "ledger exists ($LEDGER): an earlier attempt must be rolled back or closed first"
# ---- read-only checks: nothing below writes until all pass ----
[ -x /usr/bin/python3.12 ] || die "/usr/bin/python3.12 missing"
/usr/bin/python3.12 -IB "$PKG/check_target_compatibility.py" live || die "ARM64 wheelhouse target incompatibility"
/usr/bin/python3.12 -IB "$PKG/release_layout.py" source "$SRC" || die "source release layout mismatch"
[ "$(tree_digest "$SRC")" = "$FULL_DIGEST" ] || die "release full digest mismatch"
guard source "$SRC"; [ ! -e "$SRC/.venv" ] || die "source contains .venv"
[ "$(sha "$PROFILE")" = "$PROFILE_SHA256" ] || die "profile digest mismatch"
(cd "$WH" && sha256sum --quiet -c "$PKG/WHEELHOUSE_SHA256SUMS") || die "wheelhouse digest mismatch"
[ "$(ls "$WH" | grep -c "\.whl$")" = 83 ] && [ -z "$(ls "$WH" | grep -v -e "\.whl$" -e "^WHEELHOUSE_SHA256SUMS$")" ] || die "wheelhouse has extra or missing files"
avail=$(df --output=avail -k /srv | tail -1); [ "$avail" -gt 2097152 ] || die "less than 2 GiB free on /srv"
preflight_collisions stage1
(umask 077; set -C; : > "$LEDGER"; : > "$RECEIPT")
led ledger "$LEDGER" R3
log "preflight OK (paths, users/groups, unit dirs both prefixes, polkit/sudo, loaded units, jobs)"
# ---- writes (ledgered) ----
for p in "$SMOKE_ROOT" "${R%/*}" "${S%/*}"; do mkdir_new "$p" root root 0755; done
NOLOGIN=$(command -v nologin || echo /usr/sbin/nologin)
for n in "$PAPER" "$STOPU" "$RS"; do
  led intent "$n" group; groupadd --system "$n"
  row=$(getent group "$n"); led group "$n" "$row"
done
for n in "$PAPER" "$STOPU"; do
  led intent "$n" user
  useradd --system --no-user-group --gid "$n" --no-create-home --home-dir /nonexistent --shell "$NOLOGIN" "$n"
  row=$(getent passwd "$n"); led user "$n" "$row"
done
for u in $PAPER $STOPU; do [ "$(id -u $u)" != 0 ] && [ "$(id -G $u)" = "$(id -g $u)" ] && passwd -S $u | grep -qE " (L|LK) " || die "identity check $u"; done
[ "$(id -u $PAPER)" != "$(id -u $STOPU)" ] || die "UIDs not distinct"
guard verify-created-identities "$LEDGER" || die "created identities do not match authoritative sources and receipts"
log "identities: $(getent passwd $PAPER) | $(getent passwd $STOPU) | $(getent group $RS)"
mkdir_new "$R" root root 0755
guard copy "$SRC" "$R" "$LEDGER"
/usr/bin/python3.12 -IB "$PKG/release_layout.py" staged "$R" || die "staged release layout mismatch"
[ "$(tree_digest "$R")" = "$FULL_DIGEST" ] || die "staged release digest mismatch"
led intent "$R/.venv" venv
/usr/bin/python3.12 -m venv "$R/.venv"
"$R/.venv/bin/python" -m pip install --no-input --disable-pip-version-check --no-index --find-links "$WH" --require-hashes --only-binary=:all: \
  -r "$PKG/requirements-hashed-cp312-linux_aarch64.txt" >>"$RECEIPT" 2>&1 || die "venv install failed"
FREEZE=$("$R/.venv/bin/python" -m pip freeze --disable-pip-version-check | LC_ALL=C sort | sha256sum | cut -d' ' -f1)
venv_fp=$(guard tree "$R/.venv"); led tree "$R/.venv" "$venv_fp"
log "release staged: full digest $FULL_DIGEST; venv pip-freeze sha256 $FREEZE ($("$R/.venv/bin/python" -m pip freeze | wc -l) packages)"
# ---- state layout ----
mkdir_new "$S" root root 0755; mkdir_new "$A" root root 0755
mkdir_new "$A/runtime" root $PAPER 1770                # paper user may add runtime subdirs; sticky: cannot rename root-owned config
mkdir_new "$A/runtime/config" root root 0755
file_new "$PROFILE" "$A/runtime/config/user.yaml" root $PAPER 0640
for d in flags locks logs health snapshots; do mkdir_new "$A/runtime/$d" $PAPER $PAPER 0700; done
mkdir_new "$A/runtime/status" $PAPER $RS 2750          # contract of scripts/run_group_a_rules_refresh.py status_directory()
mkdir_new "$A/data" $PAPER $PAPER 0700
mkdir_new "$S/support" root root 0755; mkdir_new "$S/support/publisher" root root 0755; mkdir_new "$S/support/publisher/runtime" root root 0755
mkdir_new "$S/support/publisher/runtime/snapshots" $PAPER $PAPER 0700; mkdir_new "$S/support/publisher/runtime/locks" $PAPER $PAPER 0700
file_new /dev/null "$S/support/rules_refresh.flock" $PAPER $PAPER 0600
if [ "${SEED_FLAT:-no}" = yes ]; then                    # owner decision D2: one-time, only into a verified-empty data dir
  led intent "$A/data/position_state.sqlite" seed
  (cd "$R" && umask 077 && setpriv --reuid=$PAPER --regid=$PAPER --init-groups --no-new-privs env -i PATH=/usr/bin:/bin CBP_STATE_DIR="$A" \
     "$R/.venv/bin/python" -I -B -c "import sys; sys.path.insert(0, '$R'); exec(sys.stdin.read())" < "$PKG/seed_flat_position.py") | tee -a "$RECEIPT"
  seed_fp=$(guard fp "$A/data/position_state.sqlite"); led preserve "$A/data/position_state.sqlite" "$seed_fp"
else log "SEED_FLAT not set: the strategy unit will refuse to start (unknown_position_state)"; fi
log "state layout:"; (cd "$SMOKE_ROOT" && find "state/$REL" -printf '%M %u:%g %p\n') | tee -a "$RECEIPT" >/dev/null
led note STAGE1_DONE -
log "STAGE1 COMPLETE; ledger $LEDGER sha256 $(sha "$LEDGER") ($(wc -l < "$LEDGER") writes). No units, policy, reload or start."
