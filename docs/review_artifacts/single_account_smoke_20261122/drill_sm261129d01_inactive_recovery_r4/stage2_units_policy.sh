#!/bin/bash
# Host entry only. Offline tests exercise the verifier, never the installer.
set -euo pipefail
umask 022
if [[ ${SYSTEMCTL+x}${PKCHECK+x}${NO_SYSTEMD+x}${LEDGER+x}${RECEIPT+x}${DBUS_SYSTEM_BUS_ADDRESS+x}${SYSTEMD_BUS_ADDRESS+x} ]]; then
  echo "STOP: stage2 does not accept host command, bus, rehearsal or receipt overrides" >&2
  exit 3
fi
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
PKG=$(cd -- "$(dirname -- "$0")" && pwd -P)
. "$PKG/drill_lib.sh"
[[ $# = 2 && $EUID = 0 && -d /run/systemd/system ]] || exit 3
require_recovery_attempt
require_staging_window
MAN=$1; RULE=$2
verify(){ /usr/bin/python3 -IB "$PKG/stage2_verify.py" "$@"; }
publish_rule_new(){ # src dest: O-215 atomic no-replace publication; same ledger pairing as file_new
  [ ! -e "$2" ] && [ ! -L "$2" ] || die "refusing to overwrite $2"
  led intent "$2" file
  /usr/bin/python3 -IB "$PKG/publish_rule.py" "$1" "$2" || die "atomic rule publication failed; preserve and report"
  local fp; fp=$(guard fp "$2") || die "file receipt"; led file "$2" "$fp"; }
[[ "$(sha "$MAN")" = 4a729e0cf581febb542b393e9a88a62f545fc855b4c3ef614ef2eee35dbaca4d &&
   "$(sha "$RULE")" = 8bcfbbee6458ab6732cde3a705c4ff65611cc6dc3007ce551de74a7b5495c42a ]] || exit 3
for f in "$LEDGER" "$RECEIPT"; do
  [[ -f "$f" && ! -L "$f" && "$(stat -c '%u:%g:%a:%h' "$f")" = 0:0:600:1 ]] || exit 3
done
owns_recovery_journal || die "Stage 2 recovery journal not owned by this attempt"
verify ledger "$MAN" "$LEDGER"
preflight_collisions stage2
safe_existing_dir /etc/systemd/system
safe_existing_dir /etc/polkit-1/rules.d
verify precheck "$MAN"
# file_new reads its source once; streaming avoids unledgered staging files.
dirs=$(verify dirs "$MAN")
files=$(verify files "$MAN")
require_staging_window
while read -r d; do require_staging_window; mkdir_new "$d" root root 0755; done <<< "$dirs"
while read -r src dest; do
  require_staging_window
  verify bytes "$MAN" "$src" | file_new /dev/stdin "$dest" root root 0644
done <<< "$files"
require_staging_window
publish_rule_new "$RULE" "$RULE_DEST"
verify disk "$MAN" "$RULE_DEST"
mark_recovery RELOAD_BEGIN
require_staging_window
/usr/bin/env -i PATH="$PATH" LC_ALL=C /usr/bin/systemctl --system daemon-reload
mark_recovery RELOAD_DONE
led reload daemon-reload -
verify check "$MAN" | tee -a "$RECEIPT"
require_staging_window
led note STAGE2_DONE -
log "STAGE2 COMPLETE: inactive definitions and sampled policy outcomes only; no stop or timer firing tested"
