#!/bin/bash
# Install the A1 health checker for one paper smoke release, AFTER the release's stage 1 and stage 2 completed.
# Every release-specific value comes from the pinned run record (items 4 and 5; R4 layout under /srv/cryptkeep-smoke).
# The health account is created by the release's Stage 1 (r5/stage1_reuse.sh, item 6) through R4's identity gate;
# here it must equal its Stage 1 ledger receipts. Adds: <smoke_root>/smoke-health/<rel>/{bin,log,stop-request,stop-done}; search-only
# (o+x) on three state dirs so mtimes can be read; the four A1 units. Changes none of the six simulation units.
# Starts nothing. Every write is ledgered; health_rollback.sh undoes only ledgered, unchanged writes.
# Item E r2 is the emergency stop (owner 2026-11-29); A1's own emergency_stop.sh is not installed.
# Args: RECORD SHA256 PKG_DIR
set -euo pipefail; umask 022
RECORD=$1; RECORD_SHA=$2; PKG=$(cd "$3" && pwd)
SYSTEMCTL=${SYSTEMCTL:-systemctl}; PKCHECK=${PKCHECK:-pkcheck}; NO_SYSTEMD=${NO_SYSTEMD:-0}
log(){ printf '%s %s\n' "$(date -u +%FT%TZ)" "$*"; }; die(){ log "STOP: $*"; exit 3; }
vals=$(python3 -I -B "$PKG/run_record.py" shell "$RECORD" "$RECORD_SHA") || die "run record rejected"
eval "$vals"          # validated, shell-quoted assignments only (run_record.py SHELL table)
H=$HEALTHU; B=$HEALTH_BASE; STAGE1_LEDGER=$LEDGER; LEDGER=$HEALTH_LEDGER; CRED=$SLACK_CRED
HEALTH_SHA=${HEALTH_SHA:?}; RR_SHA=${RR_SHA:?}
led(){ printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" "$3" >> "$LEDGER"; }
[ "$(id -u)" = 0 ] || die "not root"; [ ! -e "$LEDGER" ] || die "ledger exists: $LEDGER"
# ---- read-only checks ----
# O-204: every parent of the health tree is root-owned and not writable by group or others.
for d in /srv "$SMOKE_ROOT"; do
  [ -d "$d" ] && [ ! -L "$d" ] && [ "$(stat -c %u "$d")" = 0 ] && [ $(( 0$(stat -c %a "$d") & 022 )) = 0 ] || die "unsafe parent $d"
done
[ -d "$R/.venv" ] && [ -d "$A/runtime/flags" ] && [ -d "$S/support/publisher/runtime/snapshots" ] || die "release $REL not staged"
[ -f /etc/systemd/system/$CUTOFF_SERVICE ] && [ -f /etc/systemd/system/$CUTOFF_TIMER ] || die "stage 2 units missing"
grep -Fxq "OnCalendar=$(python3 -I -B "$PKG/run_record.py" get "$RECORD" "$RECORD_SHA" derived.cutoff_calendar)" /etc/systemd/system/$CUTOFF_TIMER \
  || die "installed cutoff timer differs from the run record"
getent group "$RS" >/dev/null || die "reader group $RS missing"
receipt(){ awk -F '\t' -v k="$1" -v n="$2" '$2 == k && $3 == n {print $4; c++} END {exit c != 1}' "$STAGE1_LEDGER"; }
[ -f "$STAGE1_LEDGER" ] && [ ! -L "$STAGE1_LEDGER" ] && [ "$(stat -c %u:%a "$STAGE1_LEDGER")" = 0:600 ] || die "Stage 1 ledger missing or unsafe"
[ "$(receipt user "$H")" = "$(getent passwd "$H")" ] && [ "$(receipt group "$H")" = "$(getent group "$H")" ] \
  && [ "$(receipt group "$RS")" = "$(getent group "$RS")" ] || die "$H or $RS differs from its Stage 1 receipt"
passwd -S $H | grep -qE " (L|LK) " || die "$H not locked"
[ "$(id -Gn $H | tr ' ' '\n' | sort | tr '\n' ' ')" = "$(printf '%s\n' $H "$RS" | sort | tr '\n' ' ')" ] || die "$H groups unexpected: $(id -Gn $H)"
for p in "$B" /etc/systemd/system/$HS /etc/systemd/system/$HT /etc/systemd/system/$CS /etc/systemd/system/$CP; do [ ! -e "$p" ] && [ ! -L "$p" ] || die "exists: $p"; done
[ -f "$CRED" ] && [ ! -L "$CRED" ] || die "missing Slack credential $CRED (owner creates it with systemd-creds encrypt; not read here)"
[ "$(stat -c %u "$CRED")" = 0 ] && case "$(stat -c %a "$CRED")" in 600|400) true;; *) false;; esac || die "credential must be root-owned, mode 0600 or 0400"
[ "$(sha256sum "$PKG/smoke_health.py" | cut -d' ' -f1)" = "$HEALTH_SHA" ] && [ "$(sha256sum "$PKG/run_record.py" | cut -d' ' -f1)" = "$RR_SHA" ] || die "script digest"
[ "$(sha256sum "$RECORD" | cut -d' ' -f1)" = "$RECORD_SHA" ] || die "record digest"
[ "$(stat -c %a "$A/runtime")" = 1770 ] && [ "$(stat -c %a "$A/runtime/flags")" = 700 ] && [ "$(stat -c %a "$S/support/publisher/runtime/snapshots")" = 700 ] \
  || die "state dir modes differ from the stage-1 layout"
log "preflight OK"
# ---- writes ----
: > "$LEDGER"; chmod 600 "$LEDGER"
if [ ! -e "$SMOKE_ROOT/smoke-health" ]; then mkdir "$SMOKE_ROOT/smoke-health"; led dir "$SMOKE_ROOT/smoke-health" -; chmod 0755 "$SMOKE_ROOT/smoke-health"; fi
mkdir "$B"; led dir "$B" -; mkdir "$B/bin"; led dir "$B/bin" -; mkdir "$B/log"; led dir "$B/log" -
mkdir "$B/stop-request"; led dir "$B/stop-request" -; mkdir "$B/stop-done"; led dir "$B/stop-done" -
chown root:root "$B" "$B/bin" "$B/stop-done"; chmod 0755 "$B" "$B/bin"; chmod 0700 "$B/stop-done"
chown $H:$H "$B/log" "$B/stop-request"; chmod 0750 "$B/log"; chmod 0700 "$B/stop-request"
install -o root -g root -m 0644 "$PKG/smoke_health.py" "$B/bin/smoke_health.py"; led file "$B/bin/smoke_health.py" "$HEALTH_SHA"
install -o root -g root -m 0644 "$PKG/run_record.py" "$B/bin/run_record.py"; led file "$B/bin/run_record.py" "$RR_SHA"
install -o root -g root -m 0644 "$RECORD" "$B/bin/run_record.json"; led file "$B/bin/run_record.json" "$RECORD_SHA"
for d in "$A/runtime:1770:1771" "$A/runtime/flags:700:701" "$S/support/publisher/runtime/snapshots:700:701"; do
  IFS=: read -r p old new <<< "$d"; chmod "$new" "$p"; led mode "$p" "$old:$new"; done     # search only; file contents stay 0600
python3 -I -B "$PKG/render_health_units.py" "$B/bin/run_record.json" "$RECORD_SHA" > "$B/units.json"
python3 - "$B/units.json" "$LEDGER" <<'PY'
import json, hashlib, os, sys, time
u = json.load(open(sys.argv[1])); led = open(sys.argv[2], "a")
for path, text in u.items():
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    with os.fdopen(fd, "w") as f: f.write(text)
    os.chown(path, 0, 0); os.chmod(path, 0o644)
    led.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\tfile\t{path}\t{hashlib.sha256(text.encode()).hexdigest()}\n")
assert len(u) == 4; print("installed", len(u), "A1 units")
PY
rm -f "$B/units.json"
[ "$NO_SYSTEMD" = 1 ] && { log "NO_SYSTEMD=1: files installed; reload and permission checks skipped"; exit 0; }
$SYSTEMCTL daemon-reload; led note reload -
for u in $HS $HT $CS $CP; do
  [ "$($SYSTEMCTL show -P LoadState $u)" = loaded ] && [ "$($SYSTEMCTL show -P ActiveState $u)" = inactive ] || die "$u not loaded+inactive"; done
[ "$($SYSTEMCTL show -P User $HS)" = $H ] || die "health service User"
[ "$($SYSTEMCTL show -P User $CS)" = "$STOPU" ] || die "critical-stop User"
cs=$($SYSTEMCTL show -P ExecStart $CS | grep -o 'argv\[\]=[^;]*'); co=$($SYSTEMCTL show -P ExecStart $CUTOFF_SERVICE | grep -o 'argv\[\]=[^;]*')
[ -n "$co" ] && [ "$cs" = "$co" ] || die "critical-stop command differs from the reviewed cutoff stop"
# ---- the health user must not be able to stop, start or restart anything of this release ----
setpriv --reuid=$H --regid=$H --init-groups sleep 300 & HP=$!; trap 'kill $HP 2>/dev/null || true; wait $HP 2>/dev/null || true' EXIT; sleep 1
[ "$(awk '/^Uid:/{print $2}' /proc/$HP/status)" = "$(id -u $H)" ] || die "test subject uid"
SUBJ="$HP,$(awk '{print $22}' /proc/$HP/stat),$(id -u $H)"
line=$(grep '^ExecStart=' /etc/systemd/system/$CUTOFF_SERVICE); read -r -a SIX <<< "${line#ExecStart=/usr/bin/systemctl --system --no-ask-password stop -- }"
n=0
for u in "${SIX[@]}" $CUTOFF_TIMER $CUTOFF_SERVICE $HT $CS $CP; do for v in stop start restart; do
  rc=0; out=$($PKCHECK --action-id org.freedesktop.systemd1.manage-units --process "$SUBJ" --detail unit "$u" --detail verb "$v" 2>&1) || rc=$?
  n=$((n+1)); case $rc in 1|2) ;; 0) die "health user IS authorized to $v $u";; *) die "INDETERMINATE pkcheck rc=$rc ($v $u): $out";; esac
done; done
log "health user denied all $n stop/start/restart queries"
log "A1 STAGE COMPLETE. Next, in this order only (item 3; each step refuses out of order): R3 pre-arm check, R3 ARM=1, then supervision_order.sh RECORD SHA256 test-alert, confirm-test-alert '<who, where>', start-supervision, start-target."
