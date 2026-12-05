#!/bin/bash
# Conservative undo; never deletes identities, paper state, journals or receipts.
set -euo pipefail
. "$(dirname "$0")/drill_lib.sh"
[ "$(id -u)" = 0 ] || die "not root"
for p in "$LEDGER" "$RECEIPT"; do
  guard safe-parent "$p"
  [[ -f $p && ! -L $p && $(stat -c '%u:%a:%h' "$p") = 0:600:1 ]] || die "unsafe/missing receipt $p"
done
guard inventory rollback $UNIT_DIRS || die "no positive manager/NSS inventory"
guard idle "$LEDGER" || die "identity/process inventory incomplete"
rc=0
guard rollback "$LEDGER" "$R" "$S" "$RULE_DEST" "$(dirname "$GUARD")/drill_unit_manifest_sm261129d01.json" || rc=$?
case $rc in 0|4) ;; *) die "undo incomplete; inspect residuals before any further action";; esac
if grep -qF $'\t/etc/systemd/system/' "$LEDGER"; then
  "$SYSTEMCTL" daemon-reload || die "manager reload failed"
fi
guard inventory rollback $UNIT_DIRS || die "residual inventory indeterminate"
for p in "$R" "$S" "$RULE_DEST"; do
  if [[ -e $p || -L $p ]]; then printf 'residual: %s\n' "$p"; rc=4; fi
done
guard inventory final $UNIT_DIRS || rc=4
[[ $rc = 0 ]] || die "INCOMPLETE: retained objects/identities or final baseline not established; ledger retained"
log "Rollback complete for receipted objects; audit evidence retained."
