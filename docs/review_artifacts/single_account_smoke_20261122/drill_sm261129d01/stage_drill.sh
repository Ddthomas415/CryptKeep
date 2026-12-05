#!/bin/bash
# Stage single-account smoke drill sm261129d01 into fresh paths. Run as root, once.
# Args: RELEASE_DIR (from build_release.sh; code digest pinned)  PROFILE_YAML (sha256 pinned)  VENV_MODE (pip|copy:<dir>)
# Refuses on any pre-existing path, unit, user or group. Writes a receipt to $RECEIPT. Does NOT install units,
# polkit rules, reload systemd, arm timers or start anything (those are stage 2).
set -euo pipefail
umask 022
REL=sm261129d01
PAPER=cbp-ga-paper; STOPU=cbp-smoke-stop; RS=cbp-rs-a4653e91113030a802ec
PROFILE_SHA256=a7a7daeefa540a833fcc0259a4bb4d8aa7605390e11d9bd214fb712cc774a382
SRC=$1; PROFILE=$2; VENV_MODE=$3; SEED=${SEED:-$(dirname "$0")/seed_flat_position.py}; RECEIPT=${RECEIPT:-/root/cbp-stage-$REL-$(date -u +%Y%m%dT%H%M%SZ).log}
R=/srv/cryptkeep/releases/$REL; S=/srv/cryptkeep/state/$REL; A=$S/breakout-default-btc
log(){ printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" | tee -a "$RECEIPT"; }
die(){ log "STOP: $*"; exit 3; }
[ "$(id -u)" = 0 ] || die "not root"
CODE_DIGEST=853be4e2c7b0791c95e2fe9a1280706dc3b3179c41aa95bbdf9b1e3f8f4977f6
got=$(cd "$SRC" && find . -path ./docs -prune -o -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1)
[ "$got" = "$CODE_DIGEST" ] || die "release code digest mismatch: $got"
[ ! -e "$SRC/.venv" ] || die "source tree already has .venv"
[ "$(sha256sum "$PROFILE" | cut -d' ' -f1)" = "$PROFILE_SHA256" ] || die "profile digest mismatch"
# --- baseline / collision checks (no writes before this block passes) ---
for p in /srv/cryptkeep/releases/$REL /srv/cryptkeep/state/$REL; do [ ! -e "$p" ] && [ ! -L "$p" ] || die "path exists: $p"; done
for p in /srv/cryptkeep /srv/cryptkeep/releases /srv/cryptkeep/state; do
  if [ -e "$p" ]; then [ ! -L "$p" ] && [ "$(stat -c %u "$p")" = 0 ] && [ $(( 0$(stat -c %a "$p") & 022 )) = 0 ] || die "unsafe ancestor: $p"; fi
done
ls /etc/systemd/system /run/systemd/system /usr/lib/systemd/system 2>/dev/null | grep -q "cbp-smoke-$REL" && die "unit name collision"
for n in $PAPER $STOPU; do getent passwd "$n" >/dev/null && die "user exists: $n"; getent group "$n" >/dev/null && die "group exists: $n"; done
getent group $RS >/dev/null && die "group exists: $RS"
log "baseline OK: no paths, units, users or groups for $REL"
# --- identities: system, locked, nologin, no home, own private groups, no supplementary groups ---
NOLOGIN=$(command -v nologin || echo /usr/sbin/nologin)
useradd --system --user-group --no-create-home --home-dir /nonexistent --shell "$NOLOGIN" $PAPER
useradd --system --user-group --no-create-home --home-dir /nonexistent --shell "$NOLOGIN" $STOPU
groupadd --system $RS
log "identities: $(getent passwd $PAPER) | $(getent passwd $STOPU) | $(getent group $RS)"
[ "$(id -u $PAPER)" != "$(id -u $STOPU)" ] && [ "$(id -u $PAPER)" != 0 ] && [ "$(id -u $STOPU)" != 0 ] || die "UID check"
[ "$(id -G $PAPER)" = "$(id -g $PAPER)" ] && [ "$(id -G $STOPU)" = "$(id -g $STOPU)" ] || die "unexpected supplementary groups"
# --- release: admin-owned, not writable by either identity ---
install -d -o root -g root -m 0755 /srv/cryptkeep /srv/cryptkeep/releases /srv/cryptkeep/state
install -d -o root -g root -m 0755 "$R"
(cd "$SRC" && tar -cf - .) | tar -C "$R" --no-same-owner -xf -
case "$VENV_MODE" in
  pip) /usr/bin/python3.12 -m venv "$R/.venv"; "$R/.venv/bin/python" -m pip install --no-input --disable-pip-version-check -r "$R/requirements-pinned.txt" >>"$RECEIPT" 2>&1;;
  copy:*) cp -a "${VENV_MODE#copy:}" "$R/.venv";;   # rehearsal only
  *) die "VENV_MODE";;
esac
chown -R root:root "$R"; chmod -R go-w "$R"
# --- state layout (no recursive chown/chmod) ---
install -d -o root -g root -m 0755 "$S" "$A" "$A/runtime/config" "$S/support" "$S/support/publisher" "$S/support/publisher/runtime"
chown root:$PAPER "$A/runtime"; chmod 1770 "$A/runtime"     # paper user may create runtime subdirs, cannot rename root-owned config
install -o root -g $PAPER -m 0640 "$PROFILE" "$A/runtime/config/user.yaml"
for d in flags locks logs health snapshots; do install -d -o $PAPER -g $PAPER -m 0700 "$A/runtime/$d"; done
install -d -o $PAPER -g $RS -m 2750 "$A/runtime/status"
install -d -o $PAPER -g $PAPER -m 0700 "$A/data"
install -d -o $PAPER -g $PAPER -m 0700 "$S/support/publisher/runtime/snapshots" "$S/support/publisher/runtime/locks"
install -o $PAPER -g $PAPER -m 0600 /dev/null "$S/support/rules_refresh.flock"
log "layout:"; (cd /srv/cryptkeep && find "releases/$REL" -maxdepth 0 -printf '%M %u:%g %p\n'; find "state/$REL" -printf '%M %u:%g %p\n') | tee -a "$RECEIPT"
log "release code digest re-check (outside docs/, .venv): $(cd "$R" && find . \( -path ./docs -o -path ./.venv \) -prune -o -type f -print0 | LC_ALL=C sort -z | xargs -0 sha256sum | sha256sum | cut -d' ' -f1)"
# fresh account: record known-flat BTC position so the strategy startup guard passes (OWNER DECISION D2)
if [ "${SEED_FLAT:-no}" = yes ]; then
  (cd "$R" && umask 077 && setpriv --reuid=$PAPER --regid=$PAPER --init-groups --no-new-privs env -i PATH=/usr/bin:/bin CBP_STATE_DIR="$A" \
     "$R/.venv/bin/python" -I -B -c "import sys; sys.path.insert(0, '$R'); exec(sys.stdin.read())" < "$SEED") | tee -a "$RECEIPT"
else log "SEED_FLAT not set: strategy unit will refuse to start (unknown_position_state)"; fi
log "STAGE1 COMPLETE (no units, no policy, no reload, nothing started)"
