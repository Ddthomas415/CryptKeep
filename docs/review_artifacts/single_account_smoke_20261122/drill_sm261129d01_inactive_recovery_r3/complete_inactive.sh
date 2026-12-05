#!/bin/bash
# Only the reviewed recovery, inactive Stage 2, and read-only postflight.
forward_pass(){
  local budget=$1 pkg=$2
  /usr/bin/python3 -IB "$pkg/forward_group.py" "$budget" \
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

report_residuals(){
  local pkg=$1 files src path
  printf 'RESIDUAL_DISK_SNAPSHOT: no assertion about running processes or PID 1\n'
  files=$(/usr/bin/python3 -IB "$pkg/stage2_verify.py" files "$pkg/drill_unit_manifest_sm261129d01.json") ||
    echo 'RESIDUAL_UNIT_PATHS_UNKNOWN'
  while read -r src path; do
    [[ -n "$path" ]] || continue
    stat -c 'RESIDUAL PRESENT %F %u:%g %a %n' -- "$path" 2>/dev/null ||
      printf 'RESIDUAL ABSENT_OR_UNREADABLE %s\n' "$path"
  done <<< "$(printf '_ %s\n' "$LEDGER" "$RECEIPT" "${R%/*}" "$R" "$RULE_DEST"; printf '%s\n' "$files")"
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
  if ! (require_recovery_lock); then
    echo 'PRESERVED: exclusive recovery lock is unproven'
    report_residuals "$pkg"
  elif (( rc >= 124 )); then
    echo 'PRESERVED: forward process termination or interruption status is unproven'
    report_residuals "$pkg"
  elif ! owns_recovery_journal; then
    echo 'NO_OWNED_RECOVERY; preserve and report residuals'
    report_residuals "$pkg"
  elif ! manager_reload_settled; then
    echo 'PRESERVED: manager reload completion is unproven'
    report_residuals "$pkg"
  else
    revert_owned "$pkg"
  fi
  return "$rc"
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
  set -euo pipefail
  umask 077
  PKG=$(cd -- "$(dirname -- "$0")" && pwd -P)
  . "$PKG/drill_lib.sh"
  [[ $# == 0 && $EUID == 0 && $(hostname -s) == ubuntu-4gb-nbg1-3 ]] || die "staging identity"
  lock_recovery
  for p in "$LEDGER" "$RECEIPT"; do [[ ! -e "$p" && ! -L "$p" ]] || die "existing $p"; done
  read -r CBP_RECOVERY_ATTEMPT </proc/sys/kernel/random/uuid || die "no recovery attempt ID"
  export CBP_RECOVERY_ATTEMPT
  require_recovery_attempt
  budget=$(staging_budget)
  coordinate "$budget" "$PKG"
fi
