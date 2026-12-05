#!/bin/bash
# Only the reviewed recovery, inactive Stage 2, and read-only postflight.
forward_pass(){
  local budget=$1 pkg=$2
  /usr/bin/timeout --signal=TERM --kill-after=5s "${budget}s" /bin/bash -c '
    set -euo pipefail
    cd "$1"
    /bin/bash ./recover_release.sh
    /bin/bash ./stage2_units_policy.sh ./drill_unit_manifest_sm261129d01.json ./49-cbp-smoke-sm261129d01-stop.rules
    . ./drill_lib.sh
    grep -q "$(printf "\tnote\tSTAGE1_DONE\t-$")" "$LEDGER"
    grep -q "$(printf "\tnote\tSTAGE2_DONE\t-$")" "$LEDGER"
    guard idle "$LEDGER"
    sha256sum "$LEDGER" "$RECEIPT"
    require_staging_window
  ' cbp-inactive "$pkg"
}

owns_recovery_journal(){
  [[ -f "$LEDGER" && ! -L "$LEDGER" && -f "$RECEIPT" && ! -L "$RECEIPT" &&
     $(stat -c '%u:%g:%a:%h' "$LEDGER") == 0:0:600:1 &&
     $(stat -c '%u:%g:%a:%h' "$RECEIPT") == 0:0:600:1 ]] &&
     grep -Fq 'recovery preflight OK; original receipts, identities and flat state are read-only' "$RECEIPT"
}

revert_owned(){
  local pkg=$1 rc=0
  /usr/bin/timeout -k 5s 145s /bin/bash "$pkg/rollback_all.sh" || rc=$?
  printf 'REVIEWED_ROLLBACK_EXIT %s\n' "$rc"
  if /usr/bin/timeout -k 5s 75s /bin/bash -c '
    set -euo pipefail
    cd "$1"
    . ./drill_lib.sh
    guard inventory stage2 $UNIT_DIRS
    /usr/bin/python3 -IB ./stage2_verify.py retained ./drill_unit_manifest_sm261129d01.json
  ' cbp-retained "$pkg"; then
    echo 'RETAINED_BASELINE_VERIFIED'
  else
    echo 'RETAINED_BASELINE_NOT_VERIFIED; preserve and report residuals'
  fi
}

coordinate(){
  local budget=$1 pkg=$2 rc=0
  if forward_pass "$budget" "$pkg"; then
    (require_staging_window) || rc=$?
    if (( rc == 0 )); then
      echo 'INACTIVE_STAGING_PASS eight_static_inactive=yes timers_armed=no staged_user_processes=no'
      return 0
    fi
  else
    rc=$?
  fi
  printf 'INACTIVE_STAGING_STOP exit=%s\n' "$rc"
  if owns_recovery_journal; then
    revert_owned "$pkg"
  else
    echo 'NO_OWNED_RECOVERY; preserve and report residuals'
  fi
  return "$rc"
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
  set -euo pipefail
  umask 077
  PKG=$(cd -- "$(dirname -- "$0")" && pwd -P)
  . "$PKG/drill_lib.sh"
  [[ $# == 0 && $EUID == 0 && $(hostname -s) == ubuntu-4gb-nbg1-3 ]] || die "staging identity"
  for p in "$LEDGER" "$RECEIPT"; do [[ ! -e "$p" && ! -L "$p" ]] || die "existing $p"; done
  budget=$(staging_budget)
  coordinate "$budget" "$PKG"
fi
