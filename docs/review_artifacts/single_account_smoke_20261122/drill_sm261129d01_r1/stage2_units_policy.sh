#!/bin/bash
# Stage 2 (root): install the 14 reviewed unit files + stop-only polkit rule, reload, verify effective settings and
# permissions. Starts and arms nothing. Every write is ledgered. Args: DRILL_MANIFEST_JSON POLKIT_RULE
set -euo pipefail; umask 022
. "$(dirname "$0")/drill_lib.sh"
MAN=$1; RULE=$2
MAN_SHA256=4540a9701580969421b80e64f42ec5cf613d049e634ab6a5e0fc5552322ea7b2; RULE_SHA256=8bcfbbee6458ab6732cde3a705c4ff65611cc6dc3007ce551de74a7b5495c42a
[ "$(id -u)" = 0 ] || die "not root"
[ -s "$LEDGER" ] && grep -q "STAGE1_DONE" "$LEDGER" || die "stage 1 not completed in this ledger"
[ "$(sha "$MAN")" = $MAN_SHA256 ] && [ "$(sha "$RULE")" = $RULE_SHA256 ] || die "manifest or rule digest"
preflight_collisions stage2
python3 - "$MAN" "$LEDGER" <<'PY' | tee -a "$RECEIPT"
import json, hashlib, os, sys, time
m = json.load(open(sys.argv[1])); led = open(sys.argv[2], "a")
L = lambda kind, p, fp: (led.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}\t{kind}\t{p}\t{fp}\n"), led.flush())
assert m["release"] == "sm261129d01" and len(m["files"]) == 14 and len(m["dropin_directories"]) == 6
for f in m["files"]:
    assert hashlib.sha256(f["utf8"].encode()).hexdigest() == f["sha256"]
    assert not os.path.lexists(f["path"]), ("collision", f["path"])
for d in m["dropin_directories"]:
    assert not os.path.lexists(d), ("collision", d)
for d in m["dropin_directories"]:
    os.mkdir(d, 0o755); L("dir", d, "-"); os.chown(d, 0, 0); os.chmod(d, 0o755)
for f in m["files"]:
    fd = os.open(f["path"], os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    with os.fdopen(fd, "w") as out: out.write(f["utf8"])
    os.chown(f["path"], 0, 0); os.chmod(f["path"], 0o644)
    got = hashlib.sha256(open(f["path"], "rb").read()).hexdigest(); L("file", f["path"], got); assert got == f["sha256"]
print("installed 14 unit files + 6 drop-in dirs; on-disk digests match manifest")
PY
[ -d /etc/polkit-1/rules.d ] || die "/etc/polkit-1/rules.d missing (polkit not installed?)"
file_new "$RULE" "$RULE_DEST" root root 0644
[ "$NO_SYSTEMD" = 1 ] && { led note STAGE2_FILES_ONLY_REHEARSAL -; log "NO_SYSTEMD=1: files installed; reload and live checks skipped"; exit 0; }
$SYSTEMCTL daemon-reload; led reload daemon-reload -
UNITS=$(python3 -c "import json,sys; m=json.load(open(sys.argv[1])); print(' '.join(sorted({f['path'].rsplit('/',1)[1] for f in m['files'] if '.d/' not in f['path']})))" "$MAN")
SIX=$(python3 -c "import json,sys; print(' '.join(json.load(open(sys.argv[1]))['stop_operands']))" "$MAN")
$SYSTEMCTL show --property=Id,LoadState,ActiveState,UnitFileState,FragmentPath,DropInPaths,User,NeedDaemonReload $UNITS | tee -a "$RECEIPT" >/dev/null
for u in $UNITS; do
  [ "$($SYSTEMCTL show -P LoadState "$u")" = loaded ] && [ "$($SYSTEMCTL show -P ActiveState "$u")" = inactive ] || die "$u not loaded+inactive"
  [ "$($SYSTEMCTL show -P FragmentPath "$u")" = "/etc/systemd/system/$u" ] && [ "$($SYSTEMCTL show -P NeedDaemonReload "$u")" = no ] || die "$u fragment/reload state"
done
for u in $SIX; do $SYSTEMCTL show -P DropInPaths "$u" | grep -q "/etc/systemd/system/$u.d/80-cutoff.conf" || die "$u missing cutoff drop-in"
  [ "$($SYSTEMCTL show -P DropInPaths "$u" | wc -w)" = 1 ] || die "$u has extra drop-ins"; done
for u in $UNITS; do case "$u" in *.service) want=$PAPER; [ "$u" = "cbp-smoke-$REL-cutoff.service" ] && want=$STOPU
  [ "$($SYSTEMCTL show -P User "$u")" = "$want" ] || die "$u effective User != $want";; esac; done
[ "$($SYSTEMCTL show -P ExecStart cbp-smoke-$REL-cutoff.service | grep -o 'argv\[\]=[^;]*' | sed 's/argv\[\]=//; s/ *$//')" = "/usr/bin/systemctl --system --no-ask-password stop -- $SIX" ] || die "cutoff ExecStart differs"
[ -z "$($SYSTEMCTL list-jobs --no-legend)" ] || die "jobs after reload"
if $SYSTEMCTL list-timers --all --no-legend | grep -q "cbp-smoke-$REL"; then die "a drill timer is armed"; fi
# ---- effective permissions: allow / deny / ERROR are distinct; an error never passes ----
setpriv --reuid=$STOPU --regid=$STOPU --init-groups sleep 600 & SP=$!
setpriv --reuid=$PAPER --regid=$PAPER --init-groups sleep 600 & PP=$!
trap 'kill $SP $PP 2>/dev/null || true; wait $SP $PP 2>/dev/null || true' EXIT; sleep 1
for pair in "$SP:$STOPU" "$PP:$PAPER"; do pid=${pair%%:*}; who=${pair#*:}
  [ -d /proc/$pid ] && [ "$(awk '/^Uid:/{print $2}' /proc/$pid/status)" = "$(id -u $who)" ] || die "test subject $pid is not $who"; done
n=0; fail=0
chk(){ local want=$1 pid=$2 unit=$3 verb=$4 rc=0 out got
  n=$((n+1)); [ -d /proc/$pid ] || die "test subject $pid vanished"
  out=$($PKCHECK --action-id org.freedesktop.systemd1.manage-units --process "$pid" --detail unit "$unit" --detail verb "$verb" 2>&1) || rc=$?
  case $rc in 0) got=allow;; 1|2) got=deny;; *) die "INDETERMINATE pkcheck rc=$rc for $verb $unit as $(ps -o user= -p $pid): $out";; esac
  if [ "$got" != "$want" ]; then fail=$((fail+1)); log "PERM FAIL: $(ps -o user= -p $pid) $verb $unit -> $got (rc $rc) want $want"; fi; }
for u in $SIX; do chk allow $SP $u stop; chk deny $SP $u start; chk deny $SP $u restart; chk deny $PP $u stop; done
for u in cbp-smoke-$REL-cutoff.timer cbp-smoke-$REL-cutoff.service ssh.service; do chk deny $SP $u stop; done
log "permission matrix: $n queries, $fail wrong (policy query only; the cutoff stop itself is the proof)"
[ $fail = 0 ] || die "permission matrix failed; run rollback_all.sh"
led note STAGE2_DONE -
log "STAGE2 COMPLETE: 8 units loaded+inactive with expected User/ExecStart/drop-ins, no jobs, nothing armed, stop-only grant verified"
