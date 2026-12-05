#!/bin/bash
# Stage 3 (root), run on drill day before 11:35 UTC. Provisions + verifies the BTC-USD rules cache (public GET),
# re-checks state, then arms the cutoff timer ONLY if every check passes (ARM=1). Starts no smoke unit.
set -euo pipefail
. "$(dirname "$0")/drill_lib.sh"
PKG=$(cd "$(dirname "$0")" && pwd)
[ "$(id -u)" = 0 ] || die "not root"; grep -q "STAGE2_DONE" "$LEDGER" || die "stage 2 not completed"
AS(){ (cd "$R" && setpriv --reuid=$PAPER --regid=$PAPER --init-groups --no-new-privs env -i PATH=/usr/bin:/bin CBP_STATE_DIR="$A" "$@"); }
now=$(date -u +%s); fire=$(date -u -d '2026-11-30 11:58:00' +%s)
[ $now -lt $((fire - 600)) ] || die "less than 10 minutes before the fixed cutoff; window lost, do not arm"
log "rules provisioning (public Coinbase GET as $PAPER):"
AS "$R/.venv/bin/python" -I -B "$R/scripts/refresh_market_rules.py" --paper-state-dir "$A" --venue coinbase --symbols BTC-USD | tee -a "$RECEIPT" || die "rules provisioning failed"
AS "$R/.venv/bin/python" -I -B -c "import sys; sys.path.insert(0, '$R'); exec(sys.stdin.read())" < "$PKG/check_rules_cache.py" | tee -a "$RECEIPT" \
  || die "BTC-USD rules cache not fresh+usable; not arming"
AS "$R/.venv/bin/python" -I -B -c "import sys; sys.path.insert(0, '$R'); from storage.position_state_sqlite import PositionStateSQLite as P; r=P().get(venue='coinbase', symbol='BTC/USD'); print(r); sys.exit(0 if r and float(r['qty'])==0.0 else 1)" | tee -a "$RECEIPT" \
  || die "position state not known-flat"
[ "$NO_SYSTEMD" = 1 ] && { log "NO_SYSTEMD=1: cache and state checks passed; arming skipped"; exit 0; }
for u in $($SYSTEMCTL list-units --all --plain --no-legend "cbp-smoke-$REL*" | awk '{print $1}'); do
  [ "$($SYSTEMCTL show -P ActiveState "$u")" = inactive ] || die "$u not inactive before arming"; done
[ -z "$($SYSTEMCTL list-jobs --no-legend)" ] || die "queued jobs"
[ "${ARM:-0}" = 1 ] || { log "PREARM CHECKS PASSED; set ARM=1 to arm"; exit 0; }
$SYSTEMCTL start cbp-smoke-$REL-cutoff.timer; led note ARMED -
nxt=$($SYSTEMCTL show -P NextElapseUSecRealtime cbp-smoke-$REL-cutoff.timer)
log "armed; NextElapseUSecRealtime=$nxt"
[ "$(date -u -d "$nxt" +%s)" = "$fire" ] || die "timer next elapse is not 2026-11-30 11:58:00 UTC"
log "ARMED for 2026-11-30 11:58:00 UTC. Next: start the target, then cutoff_proof.py baseline"
