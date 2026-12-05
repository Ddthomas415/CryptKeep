#!/bin/bash
# A1 item E. Stop only; this command never starts or arms anything.
set -uo pipefail

load_six() {
  local line prefix='ExecStart=/usr/bin/systemctl --system --no-ask-password stop -- '
  line=$(grep '^ExecStart=' "$1") || return 1
  [[ $line == "$prefix"* && $line != *$'\n'* ]] || return 1
  IFS=' ' read -r -a UNITS <<< "${line#"$prefix"}"
  local expected=("$P-breakout-default-btc-paper.service" "$P-breakout-default-btc-strategy.service"
                  "$P-publisher.service" "$P-rules-refresh.service" "$P-rules-refresh.timer" "$P.target")
  [[ ${#UNITS[@]} -eq 6 && "${UNITS[*]}" == "${expected[*]}" ]]
}

mgr() { /usr/bin/timeout -k 2s 5s /usr/bin/systemctl --system --no-ask-password "$@"; }

stop_six() {
  /usr/bin/timeout -k 2s 75s /usr/bin/systemctl --system --no-ask-password stop -- "${UNITS[@]}"
}

trusted_log_dirs() {
  local dir owner_mode mode
  for dir in "$@"; do
    [[ -d $dir && ! -L $dir ]] || return 1
    owner_mode=$(stat -c '%u:%a' -- "$dir") || return 1
    [[ $owner_mode =~ ^0:([0-7]{3,4})$ ]] || return 1
    mode=${BASH_REMATCH[1]}
    (( (8#$mode & 8#022) == 0 )) || return 1
  done
}

open_record() {
  trusted_log_dirs / /var /var/log || return 1
  OUT=$(mktemp "/var/log/cryptkeep-smoke-$REL-emergency.XXXXXXXX") || return 1
  exec 3>>"$OUT" || return 1
}

say() {
  local line
  line="$(date -u +%FT%TZ) $*"
  printf '%s\n' "$line" || record_ok=0
  if [[ $record_open == 1 ]]; then
    printf '%s\n' "$line" >&3 || record_ok=0
  fi
}

cgroup_empty() {
  local u=$1 cg=$2 path="$CG/system.slice/$1" events entries
  [[ $cg == "" || $cg == "/system.slice/$u" ]] || return 1
  [[ ! -L $path ]] || return 1
  if [[ -d $path ]]; then
    # The kernel reports population recursively, including nested cgroups.
    events=$(cat -- "$path/cgroup.events") || return 1
    [[ $(grep -Ec '^populated([[:space:]]|$)' <<< "$events") == 1 ]] &&
      grep -Fxq 'populated 0' <<< "$events"
  else
    [[ -z $cg ]] || return 1
    # Distinguish a removed cgroup from an unreadable parent or an unexpected object.
    entries=$(ls -1A -- "$CG/system.slice") || return 1
    if grep -Fxq -- "$u" <<< "$entries"; then return 1; fi
  fi
}

quiet() {
  local u response id load active cg pid key val seen ok=0 jobs jobno job state extra
  [[ $(stat -f -c %T -- "$CG") == cgroup2fs ]] || { say "cannot verify cgroup v2"; return 1; }
  for u in "${UNITS[@]}"; do
    id= load= active= cg= pid= seen=' '
    if ! response=$(mgr show --all --property=Id,LoadState,ActiveState,ControlGroup,MainPID -- "$u"); then
      say "$u: unit query failed"; ok=1; continue
    fi
    while IFS='=' read -r key val; do
      if [[ $seen == *" $key "* ]]; then ok=1; fi
      seen+="$key "
      case "$key" in
        Id) id=$val;; LoadState) load=$val;; ActiveState) active=$val;;
        ControlGroup) cg=$val;; MainPID) pid=$val;; *) ok=1;;
      esac
    done <<< "$response"
    if [[ $id != "$u" || $load != loaded || ( $active != inactive && $active != failed ) ]] ||
       [[ $u == *.service && ( $seen != *" ControlGroup "* || $pid != 0 ) ]] ||
       [[ -n $pid && $pid != 0 ]] || ! cgroup_empty "$u" "$cg"; then
      say "$u: not proven quiescent (state=${active:-unknown})"; ok=1
    else
      say "$u: $active, cgroup empty or removed"
    fi
    if [[ $active == failed ]]; then failed_unit=1; fi
  done
  if ! jobs=$(mgr list-jobs --no-legend --plain --no-pager); then
    say "list-jobs failed"; return 1
  fi
  if [[ -n $jobs ]]; then
    while read -r jobno u job state extra; do
      if [[ ! $jobno =~ ^[0-9]+$ || -z $u || -z $job || -z $state || -n $extra ]]; then
        say "unrecognized job row"; ok=1
      elif [[ $u == "$P".* || $u == "$P"-* ]]; then
        say "queued release job: $jobno $u $job $state"; ok=1
      fi
    done <<< "$jobs"
  fi
  return "$ok"
}

run_stop() {
  local rc=0 samples_ok=1 failed_unit=0 before
  local record_open=0 record_ok=1 OUT=
  if open_record; then
    record_open=1
  else
    record_ok=0
    say "protected evidence unavailable; will stop, but do not restart"
  fi
  say "release $REL; units: ${UNITS[*]}"
  if before=$(mgr show --all --property=Id,ActiveState,MainPID "${UNITS[@]}"); then
    say "pre-stop roster: $before"
  else
    say "pre-stop roster unavailable"
  fi
  stop_six || rc=$?
  say "systemctl stop exit $rc"
  say "quiescence sample 1:"
  quiet || samples_ok=0
  if sleep 5; then
    say "quiescence sample 2:"
    quiet || samples_ok=0
  else
    samples_ok=0
  fi
  if [[ -n $OUT ]]; then say "record: $OUT"; fi
  if [[ $samples_ok == 0 || $rc != 0 || $record_ok == 0 ]]; then
    say "RESULT: STOPPED_AFTER_FAILURE; do not restart"
    return 1
  fi
  if [[ $failed_unit == 1 ]]; then
    say "RESULT: STOPPED_AFTER_FAILURE; quiescent with failed units; do not restart"
    return 1
  fi
  say "RESULT: QUIESCENT_CLEAN"
  [[ $record_ok == 1 ]]
}

main() {
  export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C TZ=UTC SYSTEMD_COLORS=0
  umask 077
  REL=${1-}
  [[ $REL =~ ^[a-z0-9]{8,40}$ && $# == 1 && $EUID == 0 ]] ||
    { echo "usage as root: emergency_stop.sh RELEASE" >&2; return 2; }
  P=cbp-smoke-$REL
  CG=/sys/fs/cgroup
  load_six "/etc/systemd/system/$P-cutoff.service" ||
    { echo "STOP: cutoff file does not name the exact six units" >&2; return 3; }
  run_stop
}

if [[ ${BASH_SOURCE[0]} == "$0" ]]; then
  main "$@"
fi
