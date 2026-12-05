#!/bin/bash
# Stage 1 variant for a smoke24 release (24 h assignment item 6, owner D4 option B). Root, once. Starts nothing.
# Reuses the drill's two locked accounts only after stage1b_check.py proves them equal to the drill's Stage 1 receipts;
# creates the release's reader group and the A1 health account through R4's NSS/identity gate (guard, ledger receipts);
# then the release, venv, fresh state and the D2 one-time flat seed exactly as stage1_stage.sh does.
# Prerequisite, in this order: the drill state was protected (d4/protect_drill_state.py: root:root 0700).
# Entry point: complete_inactive.sh only (staging lock, attempt ID, wall-clock budget, owned rollback), which then runs
# stage2_units_policy.sh. Inputs in the locked incoming directory: rebuilt/ (build_release.sh output) and
# wheelhouse_arm64/ (the unchanged 83-wheel lock); the profile is this packet's breakout-default-btc.yaml.
# Every write is ledgered the moment it succeeds; rollback_all.sh undoes only those and never deletes identities,
# paper state, journals or receipts.
set -euo pipefail; umask 022
PKG=$(cd -- "$(dirname -- "$0")" && pwd -P)
. "$PKG/drill_lib.sh"
[[ $# = 0 && $EUID = 0 && $RR_KIND = smoke24 ]] || die "staging identity (smoke24 record, root, no arguments)"
require_recovery_attempt
require_staging_window
HEALTHU=$RR_HEALTHU
SRC=$RECOVERY_LOCK_DIR/rebuilt; WH=$RECOVERY_LOCK_DIR/wheelhouse_arm64; PROFILE=$PKG/breakout-default-btc.yaml
safe_existing_dir "$RECOVERY_LOCK_DIR"; safe_existing_dir "$SRC"; safe_existing_dir "$WH"
for p in "$LEDGER" "$RECEIPT" "$RULE_DEST" "$R" "$S" "/var/lib/systemd/timers/stamp-$CUTOFF_TIMER"; do
  [[ ! -e "$p" && ! -L "$p" ]] || die "existing $p"
done
check(){ /usr/bin/python3 -IB "$PKG/stage1b_check.py" "$@"; }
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
safe_existing_dir /; safe_existing_dir /srv; safe_existing_dir /etc/systemd/system; safe_existing_dir /etc/polkit-1/rules.d
for p in "$SMOKE_ROOT" "${R%/*}" "${S%/*}"; do safe_existing_dir "$p"; done
[[ ! -e $RULE_DEST && ! -L $RULE_DEST ]] || die "policy exists"
guard inventory stage1b $UNIT_DIRS || die "inventory: collision, unexpected identity or unexpected policy"
check preflight >&2 || die "reuse gate"
guard idle /dev/null || die "a process runs as a release identity"
require_staging_window
(umask 077; set -C; : > "$LEDGER"; : > "$RECEIPT")
mark_recovery ATTEMPT
led ledger "$LEDGER" R3
log "$PREFLIGHT_OK"
# ---- identities (ledgered; the R4 gate verifies them against authoritative sources) ----
NOLOGIN=$(command -v nologin || echo /usr/sbin/nologin)
led intent "$RS" group; groupadd --system "$RS"
led intent "$HEALTHU" group; groupadd --system "$HEALTHU"
led intent "$HEALTHU" user
useradd --system --no-user-group --gid "$HEALTHU" --groups "$RS" --no-create-home --home-dir /nonexistent --shell "$NOLOGIN" "$HEALTHU"
for g in "$RS" "$HEALTHU"; do row=$(getent group "$g"); led group "$g" "$row"; done
row=$(getent passwd "$HEALTHU"); led user "$HEALTHU" "$row"
passwd -S "$HEALTHU" | grep -qE " (L|LK) " || die "$HEALTHU not locked"
guard verify-created-identities "$LEDGER" || die "created identities do not match authoritative sources and receipts"
check identities "$LEDGER" | tee -a "$RECEIPT" || die "identity gate"
require_staging_window
# ---- release and venv (as stage1_stage.sh) ----
mkdir_new "$R" root root 0755
guard copy "$SRC" "$R" "$LEDGER"
/usr/bin/python3.12 -IB "$PKG/release_layout.py" staged "$R" || die "staged release layout mismatch"
[ "$(tree_digest "$R")" = "$FULL_DIGEST" ] || die "staged release digest mismatch"
led intent "$R/.venv" venv
/usr/bin/python3.12 -m venv "$R/.venv"
"$R/.venv/bin/python" -m pip install --no-input --disable-pip-version-check --no-index --find-links "$WH" --require-hashes --only-binary=:all: \
  -r "$PKG/requirements-hashed-cp312-linux_aarch64.txt" >>"$RECEIPT" 2>&1 || die "venv install failed"
FREEZE=$("$R/.venv/bin/python" -m pip freeze --disable-pip-version-check | LC_ALL=C sort | sha256sum | cut -d' ' -f1)
[[ $FREEZE == 771857087ee26c78fa3c4fbd33ae4352d45e5443b08852b6ddceb1e85f73afa9 ]] || die "venv differs from the drill's Stage 1 (recover_release.sh value)"
venv_fp=$(guard tree "$R/.venv"); led tree "$R/.venv" "$venv_fp"
require_staging_window
log "release staged: full digest $FULL_DIGEST; venv pip-freeze sha256 $FREEZE"
# ---- fresh state layout (as stage1_stage.sh) ----
mkdir_new "$S" root root 0755; mkdir_new "$A" root root 0755
mkdir_new "$A/runtime" root $PAPER 1770
mkdir_new "$A/runtime/config" root root 0755
file_new "$PROFILE" "$A/runtime/config/user.yaml" root $PAPER 0640
for d in flags locks logs health snapshots; do mkdir_new "$A/runtime/$d" $PAPER $PAPER 0700; done
mkdir_new "$A/runtime/status" $PAPER $RS 2750
mkdir_new "$A/data" $PAPER $PAPER 0700
mkdir_new "$S/support" root root 0755; mkdir_new "$S/support/publisher" root root 0755; mkdir_new "$S/support/publisher/runtime" root root 0755
mkdir_new "$S/support/publisher/runtime/snapshots" $PAPER $PAPER 0700; mkdir_new "$S/support/publisher/runtime/locks" $PAPER $PAPER 0700
file_new /dev/null "$S/support/rules_refresh.flock" $PAPER $PAPER 0600
# Owner decision D2: the fresh state always gets the one-time flat seed (no SEED_FLAT switch on this path).
led intent "$A/data/position_state.sqlite" seed
(cd "$R" && umask 077 && setpriv --reuid=$PAPER --regid=$PAPER --init-groups --no-new-privs env -i PATH=/usr/bin:/bin CBP_STATE_DIR="$A" \
   "$R/.venv/bin/python" -I -B -c "import sys; sys.path.insert(0, '$R'); exec(sys.stdin.read())" < "$PKG/seed_flat_position.py") | tee -a "$RECEIPT"
seed_fp=$(guard fp "$A/data/position_state.sqlite"); led preserve "$A/data/position_state.sqlite" "$seed_fp"
log "state layout:"; (cd "$SMOKE_ROOT" && find "state/$REL" -printf '%M %u:%g %p\n') | tee -a "$RECEIPT" >/dev/null
require_staging_window
led note STAGE1_DONE -
log "STAGE1 (D4 option B) COMPLETE; ledger $LEDGER sha256 $(sha "$LEDGER") ($(wc -l < "$LEDGER") writes). No units, policy, reload or start."
