#!/bin/bash
# Undo health_stage.sh writes recorded in its ledger, newest first, only if unchanged. Keeps a non-empty log dir.
# Every name and path comes from the pinned run record (items 4 and 5). Args: RECORD SHA256 PKG_DIR
set -euo pipefail
RECORD=$1; RECORD_SHA=$2; PKG=$(cd "$3" && pwd); SYSTEMCTL=${SYSTEMCTL:-systemctl}; NO_SYSTEMD=${NO_SYSTEMD:-0}
vals=$(python3 -I -B "$PKG/run_record.py" shell "$RECORD" "$RECORD_SHA") || { echo "STOP: run record rejected"; exit 3; }
eval "$vals"; LEDGER=$HEALTH_LEDGER
[ "$(id -u)" = 0 ] && [ -s "$LEDGER" ] || { echo "STOP: not root or no ledger"; exit 3; }
if [ "$NO_SYSTEMD" != 1 ]; then for u in $HT $HS $CP $CS; do
  case "$($SYSTEMCTL show -P ActiveState $u)" in inactive|failed) ;; *) echo "STOP: $u active; run: systemctl stop $u"; exit 3;; esac; done; fi
tac "$LEDGER" | while IFS=$'\t' read -r ts kind path fp; do
  case $kind in
    file) if [ -f "$path" ] && [ "$(sha256sum "$path" | cut -d' ' -f1)" = "$fp" ]; then rm -f -- "$path"; echo "removed $path"; else echo "KEPT $path (missing or changed)"; fi;;
    dir)  rmdir -- "$path" 2>/dev/null && echo "removed dir $path" || echo "KEPT dir $path (not empty: $(ls -A "$path" 2>/dev/null | head -3 | tr '\n' ' '))";;
    mode) old=${fp%%:*}; new=${fp##*:}; if [ "$(stat -c %a "$path")" = "$new" ]; then chmod "$old" "$path"; echo "restored mode $old on $path"; else echo "KEPT mode on $path (now $(stat -c %a "$path"))"; fi;;
  esac
done
# The health account belongs to the release Stage 1 (item 6) and is kept, like every R4 identity.
[ "$NO_SYSTEMD" = 1 ] || $SYSTEMCTL daemon-reload
mv "$LEDGER" "$LEDGER.rolled-back.$(date -u +%Y%m%dT%H%M%SZ)"; echo "health rollback done"
