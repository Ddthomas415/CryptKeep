#!/bin/bash
# Stage 2 for drill sm261129d01: install the 14 reviewed unit files + the stop-only polkit rule, reload systemd,
# then verify everything is loaded, inactive, unarmed, and that permissions are exactly as designed.
# Starts nothing, arms nothing. Run as root after stage_drill.sh completed. Args: DRILL_MANIFEST_JSON  POLKIT_RULE
set -euo pipefail
REL=sm261129d01; MAN=$1; RULE=$2; RULE_SHA256=${RULE_SHA256:?}; MAN_SHA256=${MAN_SHA256:?}
RECEIPT=${RECEIPT:-/root/cbp-stage2-$REL-$(date -u +%Y%m%dT%H%M%SZ).log}; NO_SYSTEMD=${NO_SYSTEMD:-0}
log(){ printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" | tee -a "$RECEIPT"; }; die(){ log "STOP: $*"; exit 3; }
[ "$(id -u)" = 0 ] || die "not root"
[ "$(sha256sum "$MAN" | cut -d' ' -f1)" = "$MAN_SHA256" ] || die "manifest digest"
[ "$(sha256sum "$RULE" | cut -d' ' -f1)" = "$RULE_SHA256" ] || die "polkit rule digest"
for u in cbp-ga-paper cbp-smoke-stop; do getent passwd $u >/dev/null || die "stage 1 not done: $u"; done
DEST=/etc/polkit-1/rules.d/49-cbp-smoke-$REL-stop.rules
[ ! -e "$DEST" ] || die "polkit rule exists"
if [ -d /etc/polkit-1/rules.d ] || [ -d /usr/share/polkit-1/rules.d ]; then
  if grep -l -E "cbp-smoke-stop|cbp-ga-paper|cbp-smoke-$REL" /etc/polkit-1/rules.d/* /usr/share/polkit-1/rules.d/* 2>/dev/null; then die "another polkit rule names our identities/units"; fi
fi
python3 - "$MAN" <<'PY' | tee -a "$RECEIPT"
import json, hashlib, os, sys
m = json.load(open(sys.argv[1])); assert m["release"] == "sm261129d01" and len(m["files"]) == 14
for f in m["files"]:
    p = f["path"]; assert p.startswith("/etc/systemd/system/cbp-smoke-sm261129d01") and not os.path.lexists(p), ("collision", p)
    assert hashlib.sha256(f["utf8"].encode()).hexdigest() == f["sha256"]
for d in m["dropin_directories"]:
    assert not os.path.lexists(d), ("collision", d)
for d in m["dropin_directories"]:
    os.mkdir(d, 0o755); os.chown(d, 0, 0); os.chmod(d, 0o755)
for f in m["files"]:
    fd = os.open(f["path"], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    with os.fdopen(fd, "w") as out: out.write(f["utf8"])
    os.chown(f["path"], 0, 0); os.chmod(f["path"], 0o644)
    assert hashlib.sha256(open(f["path"], "rb").read()).hexdigest() == f["sha256"]
print("installed 14 unit files and 6 drop-in dirs; on-disk digests match manifest")
PY
install -o root -g root -m 0644 "$RULE" "$DEST"; log "polkit rule installed: $DEST $(sha256sum "$DEST" | cut -d' ' -f1)"
[ "$NO_SYSTEMD" = 1 ] && { log "NO_SYSTEMD=1 (rehearsal): skipped reload and live checks"; exit 0; }
[ -z "$(systemctl list-jobs --no-legend)" ] || die "pending systemd jobs before reload"
systemctl daemon-reload
UNITS=$(python3 -c "import json,sys; m=json.load(open(sys.argv[1])); print(' '.join(sorted({p['path'].rsplit('/',1)[1] for p in m['files'] if '.d/' not in p['path']})))" "$MAN")
systemctl show --property=Id,LoadState,ActiveState,UnitFileState,DropInPaths,User,FragmentPath $UNITS | tee -a "$RECEIPT"
for u in $UNITS; do
  [ "$(systemctl show -P LoadState $u)" = loaded ] || die "$u not loaded"; [ "$(systemctl show -P ActiveState $u)" = inactive ] || die "$u not inactive"
done
[ -z "$(systemctl list-jobs --no-legend)" ] || die "jobs after reload"
systemctl list-timers --all --no-legend | grep -q "cbp-smoke-$REL" && die "a drill timer is armed"
# effective permission matrix: noninteractive pkcheck as root against subject processes owned by each identity
SIX=$(python3 -c "import json,sys; print(' '.join(json.load(open(sys.argv[1]))['stop_operands']))" "$MAN")
setpriv --reuid=cbp-smoke-stop --regid=cbp-smoke-stop --init-groups sleep 300 & SP=$!
setpriv --reuid=cbp-ga-paper --regid=cbp-ga-paper --init-groups sleep 300 & PP=$!
sleep 1; fail=0; n=0
chk(){ local want=$1 pid=$2 unit=$3 verb=$4 rc=0; n=$((n+1))
  pkcheck --action-id org.freedesktop.systemd1.manage-units --process $pid --detail unit "$unit" --detail verb "$verb" >/dev/null 2>&1 || rc=$?
  local got=deny; [ $rc = 0 ] && got=allow
  [ $got = $want ] || { fail=1; log "PERM FAIL: pid-user=$(ps -o user= -p $pid) $verb $unit -> $got (rc $rc), want $want"; }; }
for u in $SIX; do chk allow $SP $u stop; for v in start restart; do chk deny $SP $u $v; done; chk deny $PP $u stop; done
for u in cbp-smoke-$REL-cutoff.timer cbp-smoke-$REL-cutoff.service ssh.service; do chk deny $SP $u stop; done
kill $SP $PP
log "permission matrix: $n checks, fail=$fail (policy query only; the real proof is the cutoff stop itself)"
[ $fail = 0 ] || die "permission matrix failed -> run rollback_stage2.sh"
log "STAGE2 COMPLETE: 8 units loaded+inactive, no timer armed, no jobs, stop-only grant verified"
