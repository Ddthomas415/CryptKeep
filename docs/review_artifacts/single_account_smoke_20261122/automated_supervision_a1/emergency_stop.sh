#!/bin/bash
# Emergency stop for one paper smoke release (amendment A1, item D/E). Run as root by the operator.
# Stops exactly the six units named in the installed cutoff service, then checks quiescence twice, 5 s apart:
# every unit inactive or failed, no queued jobs for the release, empty cgroups. Never restarts anything and
# never touches the cutoff timer or the health timer. Writes a result file. Exit 0 only if quiescent.
set -euo pipefail
REL=${1:?usage: emergency_stop.sh RELEASE}
[[ $REL =~ ^[a-z0-9]{8,40}$ ]] || { echo "bad release"; exit 2; }
[ "$(id -u)" = 0 ] || { echo "run as root"; exit 2; }
SYSTEMCTL=${SYSTEMCTL:-systemctl}; CG=${CGROUP_ROOT:-/sys/fs/cgroup}
P=cbp-smoke-$REL; LOG=/srv/cryptkeep/smoke-health/$REL/log
OUT=$LOG/emergency_stop_$(date -u +%Y%m%dT%H%M%SZ).log
mkdir -p "$LOG"
say(){ printf '%s %s\n' "$(date -u +%FT%T.%3NZ)" "$*" | tee -a "$OUT"; }
line=$(grep -E '^ExecStart=/usr/bin/systemctl --system --no-ask-password stop -- ' "/etc/systemd/system/$P-cutoff.service") \
  || { say "STOP: cannot read the six units from $P-cutoff.service"; exit 3; }
read -r -a UNITS <<< "${line#ExecStart=/usr/bin/systemctl --system --no-ask-password stop -- }"
[ ${#UNITS[@]} = 6 ] || { say "STOP: expected 6 units, got ${#UNITS[@]}"; exit 3; }
say "release $REL; operator $(logname 2>/dev/null || echo unknown); units: ${UNITS[*]}"
say "before:"; $SYSTEMCTL show --property=Id,ActiveState,SubState,MainPID,Result,NRestarts "${UNITS[@]}" | tee -a "$OUT" >/dev/null
rc=0; $SYSTEMCTL --no-ask-password stop -- "${UNITS[@]}" || rc=$?
say "systemctl stop exit $rc"
quiet(){ local u st cg procs ok=1
  for u in "${UNITS[@]}"; do
    st=$($SYSTEMCTL show -P ActiveState "$u") || { say "  $u: query FAILED"; ok=0; continue; }
    cg=$($SYSTEMCTL show -P ControlGroup "$u") || { say "  $u: cgroup query FAILED"; ok=0; continue; }
    procs=""; if [ -n "$cg" ] && [ -e "$CG$cg/cgroup.procs" ]; then procs=$(find "$CG$cg" -name cgroup.procs -exec cat {} + | tr '\n' ' '); fi
    say "  $u: $st procs=[${procs% }]"
    case "$st" in inactive|failed) ;; *) ok=0;; esac
    [ -z "${procs// /}" ] || ok=0
  done
  jobs=$($SYSTEMCTL list-jobs --no-legend --plain 2>&1) || { say "  list-jobs FAILED"; return 1; }
  if grep -q "$P" <<< "$jobs"; then say "  queued jobs: $(grep "$P" <<< "$jobs" | tr '\n' ';')"; ok=0; fi
  [ $ok = 1 ]; }
sleep 2; say "quiescence sample 1:"; q1=0; quiet || q1=1
sleep 5; say "quiescence sample 2:"; q2=0; quiet || q2=1
if [ $q1 = 0 ] && [ $q2 = 0 ]; then
  if $SYSTEMCTL show -P ActiveState "${UNITS[@]}" | grep -qx failed; then say "RESULT: QUIESCENT_WITH_FAILED_UNITS (stop rc $rc)"
  else say "RESULT: QUIESCENT_CLEAN (stop rc $rc)"; fi
  say "record: $OUT"; exit 0
fi
say "RESULT: NOT_QUIESCENT (stop rc $rc). Do not restart. Investigate; repeat this script or stop by hand."
say "record: $OUT"; exit 1
