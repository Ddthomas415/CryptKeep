#!/bin/bash
# Enforce the A1 operating order for one paper smoke release (24 h assignment item 3):
#   R3 pre-arm check -> R3 arm (ARM=1 re-runs the pre-arm checks, then arms the cutoff timer and ledgers ARMED)
#   -> Slack test alert -> owner confirms receipt -> critical-stop path + health timer -> target.
# Each step refuses (exit 3) unless every earlier step is recorded in order and the live unit states match.
# Steps never repeat and never start anything other than what the step names. Nothing here stops anything.
#
# Usage (root, host):  supervision_order.sh RECORD SHA256 STEP [CONFIRMATION_TEXT]
#   STEP: test-alert | confirm-test-alert | start-supervision | start-target
# Every name, path and the R3 ledger come from the pinned run record (items 4 and 5; run_record.py beside this file).
# Rehearsal: ORDER_REHEARSAL_DIR=<dir> uses <dir>/systemctl, <dir>/health, <dir>/health-ledger.tsv and
# <dir>/r3-ledger.tsv only; it never calls the real systemctl.
set -euo pipefail; umask 077
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C TZ=UTC
die(){ printf 'STOP: %s\n' "$*" >&2; exit 3; }
[ $# -ge 3 ] || die "usage: RECORD SHA256 STEP [CONFIRMATION_TEXT]"
RECORD=$1; RECORD_SHA=$2; STEP=$3; CONFIRM=${4:-}
vals=$(/usr/bin/python3 -I -B "$(cd "$(dirname "$0")" && pwd)/run_record.py" shell "$RECORD" "$RECORD_SHA") || die "run record rejected"
eval "$vals"          # validated, shell-quoted assignments only (run_record.py SHELL table)
if [ -n "${ORDER_REHEARSAL_DIR:-}" ]; then
  SYSTEMCTL=$ORDER_REHEARSAL_DIR/systemctl; B=$ORDER_REHEARSAL_DIR/health; HLEDGER=$ORDER_REHEARSAL_DIR/health-ledger.tsv
  R3_LEDGER=$ORDER_REHEARSAL_DIR/r3-ledger.tsv
  echo "REHEARSAL: no real unit is touched"
else
  [ "$(id -u)" = 0 ] || die "root required"
  SYSTEMCTL=/usr/bin/systemctl; B=$HEALTH_BASE; HLEDGER=$HEALTH_LEDGER; R3_LEDGER=$LEDGER
  [ -f "$HLEDGER" ] && [ ! -L "$HLEDGER" ] && [ "$(stat -c '%u:%a' "$HLEDGER")" = 0:600 ] || die "A1 ledger missing or not root 0600"
fi
[ -f "$R3_LEDGER" ] && [ ! -L "$R3_LEDGER" ] || die "R3 ledger missing: $R3_LEDGER"
mgr(){ /usr/bin/timeout -k 2s 60s "$SYSTEMCTL" --system --no-ask-password "$@"; }
prop(){ mgr show -P "$1" "$2"; }
note_ts(){ awk -F '\t' -v n="$2" '$2=="note" && $3==n {t=$1} END {print t}' "$1"; }
led(){ printf '%s\tnote\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" >> "$HLEDGER"; }

# The recorded order. Each step needs every earlier note, in non-decreasing time, and not its own note.
ORDER=(ARMED TEST_ALERT_SENT TEST_ALERT_CONFIRMED SUPERVISION_STARTED TARGET_STARTED)
require_order(){   # $1 = the note this step will write
  local prev="" t n
  for n in "${ORDER[@]}"; do
    if [ "$n" = "$1" ]; then
      [ -z "$(note_ts "$HLEDGER" "$n")" ] || die "$n already recorded; steps do not repeat"
      return 0
    fi
    if [ "$n" = ARMED ]; then t=$(note_ts "$R3_LEDGER" ARMED); else t=$(note_ts "$HLEDGER" "$n"); fi
    [ -n "$t" ] || die "out of order: $1 needs $n first"
    [[ -z $prev || ! $t < $prev ]] || die "recorded order broken at $n ($t before $prev)"
    prev=$t
  done
  die "unknown step note $1"
}
cutoff_armed(){ [ "$(prop ActiveState "$CUTOFF_TIMER")" = active ] && [ "$(prop SubState "$CUTOFF_TIMER")" = waiting ] || die "cutoff timer not armed and waiting"; }
target_never_started(){
  [ "$(prop ActiveState "$TARGET")" = inactive ] && [ "$(prop InactiveExitTimestampMonotonic "$TARGET")" = 0 ] || die "target already started"
}
inactive(){ local u; for u in "$@"; do [ "$(prop ActiveState "$u")" = inactive ] || die "$u is not inactive"; done; }
requests_empty(){ [ -d "$B/stop-request" ] && [ -z "$(ls -A "$B/stop-request")" ] || die "stop-request folder not empty: the path unit would fire"; }

case $STEP in
  test-alert)
    require_order TEST_ALERT_SENT; cutoff_armed; target_never_started; inactive "$HS" "$HT" "$CP" "$CS"
    since=$(date -u +%s)
    : > "$B/log/send_test_alert"
    mgr start "$HS" || die "health check run failed to start"
    tail -n 1 "$B/log/RUN.jsonl" | python3 -I -c 'import json,sys; r=json.loads(sys.stdin.read()); sys.exit(0 if r.get("test_alert_ok") is True and r.get("ts",0) >= float(sys.argv[1]) else 1)' "$since" \
      || die "the health run did not report a delivered test alert"
    led TEST_ALERT_SENT -
    echo "test alert sent; ask the owner to confirm receipt in Slack, then run: $0 RECORD SHA256 confirm-test-alert '<who confirmed, where>'";;
  confirm-test-alert)
    require_order TEST_ALERT_CONFIRMED
    [[ $CONFIRM =~ ^[A-Za-z0-9\ ,.:@_-]{3,120}$ ]] || die "confirmation text required (3-120 plain characters)"
    led TEST_ALERT_CONFIRMED "$CONFIRM"; echo "receipt confirmation recorded";;
  start-supervision)
    require_order SUPERVISION_STARTED; cutoff_armed; target_never_started; requests_empty; inactive "$HT" "$CP" "$CS"
    mgr start "$CP" "$HT" || die "start of the critical-stop path and health timer failed"
    [ "$(prop ActiveState "$CP")" = active ] && [ "$(prop ActiveState "$HT")" = active ] || die "path or health timer not active"
    led SUPERVISION_STARTED -; echo "critical-stop path and health timer active";;
  start-target)
    require_order TARGET_STARTED; cutoff_armed; target_never_started; requests_empty; inactive "$CS"
    [ "$(prop ActiveState "$CP")" = active ] && [ "$(prop ActiveState "$HT")" = active ] || die "supervision not active"
    mgr start "$TARGET" || die "target start failed"
    [ "$(prop ActiveState "$TARGET")" = active ] || die "target not active after start"
    led TARGET_STARTED -; echo "target started under supervision";;
  *) die "unknown step $STEP";;
esac
