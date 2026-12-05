#!/bin/bash
# Stage 1 (root, once): identities, release, venv, state, profile, optional flat seed. Starts nothing.
# Args: RELEASE_DIR (from build_release.sh)  PROFILE_YAML  WHEELHOUSE_DIR
# Every write is appended to $LEDGER the moment it succeeds; rollback_all.sh undoes only those, and only if unchanged.
set -euo pipefail; umask 022
. "$(dirname "$0")/drill_lib.sh"
PKG=$(cd "$(dirname "$0")" && pwd); SRC=$1; PROFILE=$2; WH=$3
[ "$(id -u)" = 0 ] || die "not root"
[ ! -e "$LEDGER" ] || die "ledger exists ($LEDGER): an earlier attempt must be rolled back or closed first"
log "stage1 start; host $(hostname) $(uname -srm); $(id -un)"
# ---- read-only checks: nothing below writes until all pass ----
[ "$(uname -m)" = x86_64 ] || die "arch $(uname -m) not x86_64 (wheelhouse is cp312 linux x86_64)"
[ -x /usr/bin/python3.12 ] || die "/usr/bin/python3.12 missing"
[ "$(tree_digest "$SRC")" = "$FULL_DIGEST" ] || die "release full digest mismatch"
[ -z "$(find "$SRC" -type l)" ] && [ ! -e "$SRC/.venv" ] || die "release source has symlinks or a .venv"
[ "$(sha "$PROFILE")" = "$PROFILE_SHA256" ] || die "profile digest mismatch"
(cd "$WH" && sha256sum --quiet -c "$PKG/WHEELHOUSE_SHA256SUMS") || die "wheelhouse digest mismatch"
[ "$(ls "$WH" | grep -c "\.whl$")" = 83 ] && [ -z "$(ls "$WH" | grep -v -e "\.whl$" -e "^WHEELHOUSE_SHA256SUMS$")" ] || die "wheelhouse has extra or missing files"
avail=$(df --output=avail -k /srv | tail -1); [ "$avail" -gt 2097152 ] || die "less than 2 GiB free on /srv"
preflight_collisions stage1
log "preflight OK (paths, users/groups, unit dirs both prefixes, polkit/sudo, loaded units, jobs)"
# ---- writes (ledgered) ----
: > "$LEDGER"; chmod 600 "$LEDGER"; led ledger "$LEDGER" -
NOLOGIN=$(command -v nologin || echo /usr/sbin/nologin)
useradd --system --user-group --no-create-home --home-dir /nonexistent --shell "$NOLOGIN" $PAPER; led user $PAPER "$(id -u $PAPER)"; led group $PAPER "$(getent group $PAPER | cut -d: -f3)"
useradd --system --user-group --no-create-home --home-dir /nonexistent --shell "$NOLOGIN" $STOPU; led user $STOPU "$(id -u $STOPU)"; led group $STOPU "$(getent group $STOPU | cut -d: -f3)"
groupadd --system $RS; led group $RS "$(getent group $RS | cut -d: -f3)"
for u in $PAPER $STOPU; do [ "$(id -u $u)" != 0 ] && [ "$(id -G $u)" = "$(id -g $u)" ] && passwd -S $u | grep -qE " (L|LK) " || die "identity check $u"; done
[ "$(id -u $PAPER)" != "$(id -u $STOPU)" ] || die "UIDs not distinct"
log "identities: $(getent passwd $PAPER) | $(getent passwd $STOPU) | $(getent group $RS)"
for p in /srv/cryptkeep /srv/cryptkeep/releases /srv/cryptkeep/state; do if [ ! -e "$p" ]; then mkdir_new "$p" root root 0755; fi; done
mkdir_new "$R" root root 0755
(cd "$SRC" && tar -cf - .) | tar -C "$R" --no-same-owner -xf -
chown -R root:root "$R"; chmod -R go-w "$R"
[ "$(tree_digest "$R")" = "$FULL_DIGEST" ] || die "staged release digest mismatch"
/usr/bin/python3.12 -m venv "$R/.venv"
"$R/.venv/bin/python" -m pip install --no-input --disable-pip-version-check --no-index --find-links "$WH" --require-hashes --only-binary=:all: \
  -r "$PKG/requirements-hashed-cp312-linux_x86_64.txt" >>"$RECEIPT" 2>&1 || die "venv install failed"
chown -R root:root "$R/.venv"; chmod -R go-w "$R/.venv"
FREEZE=$("$R/.venv/bin/python" -m pip freeze --disable-pip-version-check | LC_ALL=C sort | sha256sum | cut -d' ' -f1)
led tree "$R" "release=$(tree_digest "$R" -path ./.venv -prune -o);venv=$(tree_digest "$R/.venv")"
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
  (cd "$R" && umask 077 && setpriv --reuid=$PAPER --regid=$PAPER --init-groups --no-new-privs env -i PATH=/usr/bin:/bin CBP_STATE_DIR="$A" \
     "$R/.venv/bin/python" -I -B -c "import sys; sys.path.insert(0, '$R'); exec(sys.stdin.read())" < "$PKG/seed_flat_position.py") | tee -a "$RECEIPT"
  led file "$A/data/position_state.sqlite" "$(sha "$A/data/position_state.sqlite")"
else log "SEED_FLAT not set: the strategy unit will refuse to start (unknown_position_state)"; fi
log "state layout:"; (cd /srv/cryptkeep && find "state/$REL" -printf '%M %u:%g %p\n') | tee -a "$RECEIPT" >/dev/null
led note STAGE1_DONE -
log "STAGE1 COMPLETE; ledger $LEDGER sha256 $(sha "$LEDGER") ($(wc -l < "$LEDGER") writes). No units, policy, reload or start."
