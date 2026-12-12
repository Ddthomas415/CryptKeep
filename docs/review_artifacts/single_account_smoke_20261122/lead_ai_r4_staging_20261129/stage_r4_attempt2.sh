# Second owner-authorized inactive staging attempt for sm261129d01 with the unchanged R4 packet (Claude, 2026-11-29).
# Differs from attempt 1 only by: the prior-attempt identity/digests, the output name, and a bounded wait for a
# window in which no systemd timer elapses for 420 s (attempt 1 stopped on a 1 s motd-news.service job).
# Run as root on the host via: bash -s   (after the R4 packet is unpacked to $IN/packet and verified)
# Steps: identity/window/quiet checks -> archive the previous attempt's journal byte-for-byte ->
# the accepted complete_inactive.sh entry point once -> read-only postflight. No arm, start, stop, retry.
set -euo pipefail
export LC_ALL=C TZ=UTC PATH=/usr/sbin:/usr/bin:/sbin:/bin PYTHONDONTWRITEBYTECODE=1
REL=sm261129d01; P=cbp-smoke-$REL
IN=/root/cbp-drill-$REL-recovery-r4-incoming; PKT=$IN/packet
R4=b207ac4e51c620966c0ae84dbe0ac85c61e108069fea591773d027b3eaaf7291
PRIOR=602837cd-e44d-4443-a664-cffa34255c2a
L=/root/cbp-drill-$REL-recovery-r1-ledger.tsv; C=/root/cbp-drill-$REL-recovery-r1-receipt.log
LH=b0a16a1bc1fd5cddcb6982bc373c6783108bb770dbd312d2a7e73868b836066b
CH=74fdcbb635d116ada9f2a340cde98f028a8d51159ae127a3c547289c9682e45f
say(){ echo "$(date -u +%FT%T.%3NZ) $*"; }
stop(){ say "WRAPPER_STOP: $*"; exit 3; }
[[ $(hostname -s) == ubuntu-4gb-nbg1-3 && $EUID == 0 ]] || stop "identity"
(( $(date +%s) + 700 < 1796036400 )) || stop "not enough time before the 2026-11-30T11:00Z staging cutoff"
[[ $(sha256sum "$PKT/SHA256SUMS" | cut -c1-64) == "$R4" ]] || stop "packet is not R4"
(cd "$PKT" && sha256sum --strict --status -c SHA256SUMS) || stop "packet hashes"
[[ -z $(systemctl list-jobs --no-legend) ]] || stop "manager queue not empty"
quiet_window(){ # true only when no systemd timer (realtime or monotonic) elapses within the next 420 s
  systemctl list-timers --all --output=json --no-pager | /usr/bin/python3 -IB -c '
import json, sys, time
now = int(time.time() * 1e6); rows = json.load(sys.stdin)
if not isinstance(rows, list) or not rows: sys.exit(2)
due = [r.get("unit") for r in rows if isinstance(r.get("next"), int) and r["next"] and now - 5e6 <= r["next"] <= now + 420e6]
print("timers due within 420 s:", due or "none", flush=True)
sys.exit(1 if due else 0)'
}
waited=0; until quiet_window; do (( waited < 660 )) || stop "no timer-quiet window within 11 minutes"; sleep 5; waited=$((waited+5)); done
say "timer-quiet window confirmed after ${waited}s: no systemd timer elapses in the next 420 s"
[[ ! -e /etc/polkit-1/rules.d/49-$P-stop.rules && ! -L /etc/polkit-1/rules.d/49-$P-stop.rules ]] || stop "rule present"
[[ $(systemctl list-unit-files --no-legend | grep -c -- "$P" || true) == 0 ]] || stop "smoke unit files present"
say "preflight OK: host, window, R4 47 files, empty queue, no rule, no smoke unit files"
# Archive the previous attempt's journal under the existing recovery lock (rename on the same filesystem).
exec 9</root/cbp-drill-$REL-arm64-isolated-incoming; flock --exclusive --nonblock 9 || stop "recovery lock held"
A=$IN/prior-attempt-$PRIOR
[[ ! -e $A ]] || stop "archive exists"
[[ $(head -1 "$C" | cut -f2) == "$PRIOR" ]] || stop "prior attempt id"
[[ $(sha256sum "$L" | cut -c1-64) == "$LH" && $(sha256sum "$C" | cut -c1-64) == "$CH" ]] || stop "prior journal changed"
mkdir -m 0700 "$A"; mv -n -- "$L" "$A/"; mv -n -- "$C" "$A/"
[[ ! -e $L && ! -e $C ]] || stop "archive incomplete"
[[ $(sha256sum "$A/${L##*/}" | cut -c1-64) == "$LH" && $(sha256sum "$A/${C##*/}" | cut -c1-64) == "$CH" ]] || stop "archive digest"
say "archived prior attempt $PRIOR byte-for-byte to $A"
exec 9<&-
[[ -z $(systemctl list-jobs --no-legend) ]] || stop "manager queue not empty before staging"
say "running accepted complete_inactive.sh (R4) once"
rc=0; (cd "$PKT" && /bin/bash ./complete_inactive.sh) 2>&1 | tee "$IN/complete_inactive_attempt2.out" || rc=${PIPESTATUS[0]}
say "complete_inactive exit $rc"
say "postflight (read-only):"
systemctl list-unit-files --no-legend | grep -- "$P" || true
systemctl list-units --all --no-legend --plain | grep -- "$P" || true
echo "jobs=[$(systemctl list-jobs --no-legend | tr '\n' ';')] timers=[$(systemctl list-timers --all --no-legend | grep -c -- "$P" || true)]"
stat -c '%n %U:%G %a %h %s' /etc/polkit-1/rules.d/49-$P-stop.rules 2>&1 || true
sha256sum /etc/polkit-1/rules.d/49-$P-stop.rules 2>&1 || true
ls -a /etc/polkit-1/rules.d | grep -- "^\.$P" || echo "no hidden temp rule files"
journalctl -u polkit --since "-15 min" --no-pager -o short-iso | grep -E "Error|executing" | tail -4 || true
echo "user_procs=$(pgrep -u cbp-ga-paper,cbp-smoke-stop -c || true)"
exit "$rc"
