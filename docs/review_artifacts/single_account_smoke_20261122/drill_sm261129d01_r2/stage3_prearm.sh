#!/bin/bash
# One check-only pass or one explicitly requested arm. Never start the target.
set -euo pipefail; umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C TZ=UTC
. "$(dirname "$0")/drill_lib.sh"
PKG=$(cd "$(dirname "$0")" && pwd)
[ "$(id -u)" = 0 ] && [ "$NO_SYSTEMD" = 0 ] || die "host mode required"
awk -F '\t' '$2=="note" && $3=="STAGE2_DONE"{done=1} END {exit !done}' "$LEDGER" || die "no completed host permission check"
case "${ARM:-0}" in 0|1) ;; *) die "invalid arm setting";; esac
mgr(){ /usr/bin/timeout -k 2s 8s /usr/bin/systemctl --system --no-ask-password "$@"; }
clock_ok(){
  local now lower sync
  sync=$(/usr/bin/timeout 5 /usr/bin/timedatectl show -p NTPSynchronized --value) || return 1
  [ "$sync" = yes ] || return 1
  lower=$(date -u -d '2026-11-30 11:25:00 UTC' +%s)
  if [ "${ARM:-0}" = 1 ]; then lower=$(date -u -d '2026-11-30 11:33:00 UTC' +%s); fi
  now=$(date -u +%s)
  [ "$now" -ge "$lower" ] && [ "$now" -lt "$((fire-600))" ]
}
prefix=cbp-smoke-$REL
timer=$prefix-cutoff.timer
fire=$(date -u -d '2026-11-30 11:58:00 UTC' +%s)
expected=("$prefix.target" "$prefix-breakout-default-btc-paper.service" "$prefix-breakout-default-btc-strategy.service"
          "$prefix-publisher.service" "$prefix-rules-refresh.service" "$prefix-rules-refresh.timer" "$prefix-cutoff.service" "$timer")
inventory(){
  local jobs files observed want info u
  jobs=$(mgr list-jobs --plain --no-pager --no-legend) || return 1
  [ -z "$jobs" ] || return 1
  files=$(mgr list-unit-files --no-pager --no-legend "$prefix*") || return 1
  observed=$(awk '{print $1}' <<<"$files" | sort)
  want=$(printf '%s\n' "${expected[@]}" | sort)
  [ "$want" = "$observed" ] || return 1
  for u in "${expected[@]}"; do
    info=$(mgr show "$u" -p Id -p LoadState -p ActiveState -p NeedDaemonReload -p FragmentPath) || return 1
    for prop in "Id=$u" "LoadState=loaded" "ActiveState=inactive" "NeedDaemonReload=no" "FragmentPath=/etc/systemd/system/$u"; do
      grep -Fxq "$prop" <<<"$info" || return 1
    done
  done
}
clock_ok && inventory || die "clock/window or inactive roster not proven"
AS(){ (cd "$R" && /usr/bin/timeout -k 2s 60s setpriv --reuid="$PAPER" --regid="$PAPER" --init-groups --no-new-privs env -i PATH=/usr/bin:/bin CBP_STATE_DIR="$A" "$@"); }
since=$(date -u +%s)
refresh=$(AS "$R/.venv/bin/python" -I -B -c 'import runpy,sys; sys.path.insert(0,"."); runpy.run_module("scripts.refresh_market_rules",run_name="__main__")' --paper-state-dir "$A" --venue coinbase --symbols BTC-USD) || die "refresh failed"
AS "$R/.venv/bin/python" -I -B -c 'import sys; sys.path.insert(0,"."); exec(sys.stdin.read())' "$since" "$refresh" < "$PKG/check_rules_cache.py" | tee -a "$RECEIPT"
AS "$R/.venv/bin/python" -I -B -c 'import sys; sys.path.insert(0,"."); from storage.position_state_sqlite import PositionStateSQLite as P; r=P().get(venue="coinbase", symbol="BTC/USD"); sys.exit(0 if r and r["status"]=="flat" and float(r["qty"])==0 else 1)' || die "position not verified flat"
inventory && clock_ok || die "inventory or window changed"
[ "${ARM:-0}" = 1 ] || { log "PREARM CHECK ONLY; no timer armed"; exit 0; }
# Inactive timer just verified, exclusive supervised host session required.
cleanup_arm(){
  local rc=$?
  trap - EXIT HUP INT TERM
  if [ "$rc" != 0 ]; then
    if mgr stop "$timer" && [ "$(mgr show -P ActiveState "$timer")" = inactive ]; then
      log "arm unsuccessful; owned timer verified inactive"
    else log "RESIDUAL: timer state unknown; operator must reconcile immediately"; fi
  fi
  exit "$rc"
}
trap cleanup_arm EXIT; trap 'exit 1' HUP INT TERM
mgr start "$timer"
nxt=$(mgr show -P NextElapseUSecRealtime "$timer")
[ "$(date -u -d "$nxt" +%s)" = "$fire" ] && [ "$(mgr show -P SubState "$timer")" = waiting ] && clock_ok || die "timer verification failed"
led note ARMED -
log "verified armed timer only, NextElapse=$nxt"
trap - EXIT HUP INT TERM
