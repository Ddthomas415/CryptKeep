#!/bin/bash
# Install the A1 health checker for one paper smoke release, AFTER the release's stage 1 and stage 2 completed.
# Adds: user cbp-smoke-health; /srv/cryptkeep/smoke-health/<rel>/{bin,log}; search-only (o+x) on three state dirs
# so mtimes can be read; the health .service/.timer. Changes none of the six simulation units. Starts nothing.
# Every write is ledgered; health_rollback.sh undoes only ledgered, unchanged writes. Args: RELEASE PKG_DIR
set -euo pipefail; umask 022
REL=$1; PKG=$(cd "$2" && pwd); [[ $REL =~ ^[a-z0-9]{8,40}$ ]]
SYSTEMCTL=${SYSTEMCTL:-systemctl}; PKCHECK=${PKCHECK:-pkcheck}; NO_SYSTEMD=${NO_SYSTEMD:-0}
H=cbp-smoke-health; P=cbp-smoke-$REL; RS=cbp-rs-$(printf %s "$REL" | sha256sum | cut -c1-20)
S=/srv/cryptkeep/state/$REL; A=$S/breakout-default-btc; R=/srv/cryptkeep/releases/$REL; B=/srv/cryptkeep/smoke-health/$REL
LEDGER=/root/cbp-health-$REL-ledger.tsv; CRED=/etc/cryptkeep/smoke/$REL/slack-webhook.cred
HEALTH_SHA=${HEALTH_SHA:?}; ESTOP_SHA=${ESTOP_SHA:?}
log(){ printf '%s %s\n' "$(date -u +%FT%TZ)" "$*"; }; die(){ log "STOP: $*"; exit 3; }
led(){ printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" "$3" >> "$LEDGER"; }
[ "$(id -u)" = 0 ] || die "not root"; [ ! -e "$LEDGER" ] || die "ledger exists: $LEDGER"
# ---- read-only checks ----
[ -d "$R/.venv" ] && [ -d "$A/runtime/flags" ] && [ -d "$S/support/publisher/runtime/snapshots" ] || die "release $REL not staged"
[ -f /etc/systemd/system/$P-cutoff.service ] && [ -f /etc/systemd/system/$P-cutoff.timer ] || die "stage 2 units missing"
getent group "$RS" >/dev/null || die "reader group $RS missing"
if getent passwd $H >/dev/null || getent group $H >/dev/null; then die "$H exists"; fi
for p in "$B" /etc/systemd/system/cbp-health-$REL.service /etc/systemd/system/cbp-health-$REL.timer /etc/systemd/system/cbp-health-$REL-critical-stop.service /etc/systemd/system/cbp-health-$REL-critical-stop.path; do [ ! -e "$p" ] && [ ! -L "$p" ] || die "exists: $p"; done
[ -f "$CRED" ] && [ ! -L "$CRED" ] || die "missing Slack credential $CRED (owner creates it with systemd-creds encrypt; not read here)"
[ "$(stat -c %u "$CRED")" = 0 ] && case "$(stat -c %a "$CRED")" in 600|400) true;; *) false;; esac || die "credential must be root-owned, mode 0600 or 0400"
[ "$(sha256sum "$PKG/smoke_health.py" | cut -d' ' -f1)" = "$HEALTH_SHA" ] && [ "$(sha256sum "$PKG/emergency_stop.sh" | cut -d' ' -f1)" = "$ESTOP_SHA" ] || die "script digest"
[ "$(stat -c %a "$A/runtime")" = 1770 ] && [ "$(stat -c %a "$A/runtime/flags")" = 700 ] && [ "$(stat -c %a "$S/support/publisher/runtime/snapshots")" = 700 ] \
  || die "state dir modes differ from the stage-1 layout"
log "preflight OK"
# ---- writes ----
: > "$LEDGER"; chmod 600 "$LEDGER"
useradd --system --user-group --no-create-home --home-dir /nonexistent --shell "$(command -v nologin || echo /usr/sbin/nologin)" -G "$RS" $H
led user $H "$(id -u $H)"; led group $H "$(getent group $H | cut -d: -f3)"
passwd -S $H | grep -qE " (L|LK) " || die "$H not locked"
[ "$(id -Gn $H | tr ' ' '\n' | sort | tr '\n' ' ')" = "$(printf '%s\n' $H "$RS" | sort | tr '\n' ' ')" ] || die "$H groups unexpected: $(id -Gn $H)"
if [ ! -e /srv/cryptkeep/smoke-health ]; then mkdir /srv/cryptkeep/smoke-health; led dir /srv/cryptkeep/smoke-health -; chmod 0755 /srv/cryptkeep/smoke-health; fi
mkdir "$B"; led dir "$B" -; mkdir "$B/bin"; led dir "$B/bin" -; mkdir "$B/log"; led dir "$B/log" -
mkdir "$B/stop-request"; led dir "$B/stop-request" -; mkdir "$B/stop-done"; led dir "$B/stop-done" -
chown root:root "$B" "$B/bin" "$B/stop-done"; chmod 0755 "$B" "$B/bin"; chmod 0700 "$B/stop-done"
chown $H:$H "$B/log" "$B/stop-request"; chmod 0750 "$B/log"; chmod 0700 "$B/stop-request"
install -o root -g root -m 0644 "$PKG/smoke_health.py" "$B/bin/smoke_health.py"; led file "$B/bin/smoke_health.py" "$HEALTH_SHA"
install -o root -g root -m 0755 "$PKG/emergency_stop.sh" "$B/bin/emergency_stop.sh"; led file "$B/bin/emergency_stop.sh" "$ESTOP_SHA"
for d in "$A/runtime:1770:1771" "$A/runtime/flags:700:701" "$S/support/publisher/runtime/snapshots:700:701"; do
  IFS=: read -r p old new <<< "$d"; chmod "$new" "$p"; led mode "$p" "$old:$new"; done     # search only; file contents stay 0600
python3 "$PKG/render_health_units.py" "$REL" > "$B/units.json"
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
for u in cbp-health-$REL.service cbp-health-$REL.timer cbp-health-$REL-critical-stop.service cbp-health-$REL-critical-stop.path; do
  [ "$($SYSTEMCTL show -P LoadState $u)" = loaded ] && [ "$($SYSTEMCTL show -P ActiveState $u)" = inactive ] || die "$u not loaded+inactive"; done
[ "$($SYSTEMCTL show -P User cbp-health-$REL.service)" = $H ] || die "health service User"
[ "$($SYSTEMCTL show -P User cbp-health-$REL-critical-stop.service)" = cbp-smoke-stop ] || die "critical-stop User"
cs=$($SYSTEMCTL show -P ExecStart cbp-health-$REL-critical-stop.service | grep -o 'argv\[\]=[^;]*'); co=$($SYSTEMCTL show -P ExecStart $P-cutoff.service | grep -o 'argv\[\]=[^;]*')
[ -n "$co" ] && [ "$cs" = "$co" ] || die "critical-stop command differs from the reviewed cutoff stop"
# ---- the health user must not be able to stop, start or restart anything of this release ----
setpriv --reuid=$H --regid=$H --init-groups sleep 300 & HP=$!; trap 'kill $HP 2>/dev/null || true; wait $HP 2>/dev/null || true' EXIT; sleep 1
[ "$(awk '/^Uid:/{print $2}' /proc/$HP/status)" = "$(id -u $H)" ] || die "test subject uid"
SUBJ="$HP,$(awk '{print $22}' /proc/$HP/stat),$(id -u $H)"
line=$(grep '^ExecStart=' /etc/systemd/system/$P-cutoff.service); read -r -a SIX <<< "${line#ExecStart=/usr/bin/systemctl --system --no-ask-password stop -- }"
n=0
for u in "${SIX[@]}" $P-cutoff.timer $P-cutoff.service cbp-health-$REL.timer cbp-health-$REL-critical-stop.service cbp-health-$REL-critical-stop.path; do for v in stop start restart; do
  rc=0; out=$($PKCHECK --action-id org.freedesktop.systemd1.manage-units --process "$SUBJ" --detail unit "$u" --detail verb "$v" 2>&1) || rc=$?
  n=$((n+1)); case $rc in 1|2) ;; 0) die "health user IS authorized to $v $u";; *) die "INDETERMINATE pkcheck rc=$rc ($v $u): $out";; esac
done; done
log "health user denied all $n stop/start/restart queries"
log "A1 STAGE COMPLETE. Next (operator, as root): touch $B/log/send_test_alert && systemctl start cbp-health-$REL.service; confirm the Slack test alert arrived. After R3 arming: systemctl start cbp-health-$REL-critical-stop.path cbp-health-$REL.timer, then the target."
