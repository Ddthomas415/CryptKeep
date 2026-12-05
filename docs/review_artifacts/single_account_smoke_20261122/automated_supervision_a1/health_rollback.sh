#!/bin/bash
# Undo health_stage.sh writes recorded in its ledger, newest first, only if unchanged. Keeps a non-empty log dir.
set -euo pipefail
REL=$1; SYSTEMCTL=${SYSTEMCTL:-systemctl}; NO_SYSTEMD=${NO_SYSTEMD:-0}; P=cbp-smoke-$REL; LEDGER=/root/cbp-health-$REL-ledger.tsv
[ "$(id -u)" = 0 ] && [ -s "$LEDGER" ] || { echo "STOP: not root or no ledger"; exit 3; }
if [ "$NO_SYSTEMD" != 1 ]; then for u in cbp-health-$REL.timer cbp-health-$REL.service cbp-health-$REL-critical-stop.path cbp-health-$REL-critical-stop.service; do
  case "$($SYSTEMCTL show -P ActiveState $u)" in inactive|failed) ;; *) echo "STOP: $u active; run: systemctl stop $u"; exit 3;; esac; done; fi
reload=0
tac "$LEDGER" | while IFS=$'\t' read -r ts kind path fp; do
  case $kind in
    file) if [ -f "$path" ] && [ "$(sha256sum "$path" | cut -d' ' -f1)" = "$fp" ]; then rm -f -- "$path"; echo "removed $path"; else echo "KEPT $path (missing or changed)"; fi;;
    dir)  rmdir -- "$path" 2>/dev/null && echo "removed dir $path" || echo "KEPT dir $path (not empty: $(ls -A "$path" 2>/dev/null | head -3 | tr '\n' ' '))";;
    mode) old=${fp%%:*}; new=${fp##*:}; if [ "$(stat -c %a "$path")" = "$new" ]; then chmod "$old" "$path"; echo "restored mode $old on $path"; else echo "KEPT mode on $path (now $(stat -c %a "$path"))"; fi;;
  esac
done
H=cbp-smoke-health
if getent passwd $H >/dev/null; then
  if [ -z "$(find /srv /etc /var/lib -xdev -uid "$(id -u $H)" 2>/dev/null | head -1)" ]; then userdel $H && echo "removed user $H"; else echo "KEPT user $H (owns files, e.g. its log)"; fi; fi
[ "$NO_SYSTEMD" = 1 ] || $SYSTEMCTL daemon-reload
mv "$LEDGER" "$LEDGER.rolled-back.$(date -u +%Y%m%dT%H%M%SZ)"; echo "health rollback done"
