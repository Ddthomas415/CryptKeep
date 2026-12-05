set -euo pipefail
export LC_ALL=C TZ=UTC
umask 077
unit=cryptkeep-e1-collector
base=/opt/cryptkeep-e1
live=$base/e1_collector.py
data=/var/lib/private/cryptkeep-e1
target=2026-12-06T00:00:00Z
old=b8666fdb8ebd874437c0aa371bacb843c936b43d3b5281c25b6910b85b3c0c6c
new=b0f7c4abdc1ab63d791a8450246ae7dacfc7db49a84d10eff35a8684e7d47427
manifest=f732b6a6471e33aa603be7dc249a02811b651a64891c855d07e996e6e4b23350
evalhash=3a37287ee5e533d1d13543138b0ba361f9760b61c231ceb8b1a1262224520b8c
servicehash=faf793f564dfc28d0abbe2c6256216f4a3629fb6ccf543aec83c706feea053d3
timerhash=7503e10d90d2aac17a416d6c70ad6b53f00cca160c5af72d69f4174528b9383a
backup=$base/e1_collector.py.pre-v5-5-20261205.bak
scratch=
pending=
backstage=
swapped=0
enabling=0
committed=0

log(){ printf '%s %s\n' "$(date -u +%FT%TZ)" "$*"; }
stop(){ log "STOP: $*"; exit 3; }
digest(){ local s; s=$(sha256sum -- "$1") || return; printf '%s' "${s%% *}"; }
file_matches(){ [[ -f "$1" && ! -L "$1" && "$(digest "$1")" == "$2" ]]; }
sys(){ timeout 12 systemctl "$@"; }
state(){ local s rc=0; s=$(sys "$1" "$2") || rc=$?; (( rc <= 4 )) || return "$rc"; printf '%s' "$s"; }
property(){ sys show -p "$2" --value "$1"; }

idle() {
    [[ "$(state is-active "$unit.service")" == inactive && "$(property "$unit.service" MainPID)" == 0 ]] || return 1
    /usr/bin/python3 -I -B -c '
import os, pathlib, sys
path = os.fsencode(sys.argv[1])
def collector_script(args):
    if not args or not pathlib.PurePath(os.fsdecode(args[0])).name.startswith("python"):
        return None
    i = 1
    while i < len(args):
        a = args[i]
        if a == b"--":
            i += 1
            break
        if a == b"-" or a.startswith((b"-c", b"-m")):
            return None
        if not a.startswith(b"-"):
            break
        i += 2 if a in (b"-W", b"-X", b"--check-hash-based-pycs") else 1
    return args[i] if i < len(args) and args[i] else None
for f in pathlib.Path("/proc").glob("[0-9]*/cmdline"):
    if f.parent.name == str(os.getpid()):
        continue
    try:
        args = f.read_bytes().split(b"\0")
    except (FileNotFoundError, ProcessLookupError):
        continue
    script = collector_script(args)
    if script and not os.path.isabs(script):
        try:
            script = os.path.normpath(os.path.join(os.fsencode(os.readlink(f.parent / "cwd")), script))
        except (FileNotFoundError, ProcessLookupError):
            continue
    if script == path:
        print("E1 collector process found:", f.parent.name)
        sys.exit(1)
' "$live"
}

finish() {
    local rc=$? bad=0 nowhash=
    trap - EXIT HUP INT TERM
    set +e
    if (( rc != 0 && committed == 0 )); then
        if (( enabling )); then
            sys --no-reload disable --now "$unit.timer" || bad=1
            [[ "$(state is-enabled "$unit.timer")" == disabled && "$(state is-active "$unit.timer")" == inactive ]] || bad=1
        fi
        if (( swapped )); then
            nowhash=$(digest "$live")
            if [[ "$nowhash" == "$old" ]]; then
                log "Rollback: original collector already present"
            elif [[ "$nowhash" == "$new" ]] && idle && file_matches "$backup" "$old"; then
                if pending=$(mktemp -- "$base/.e1-restore.XXXXXX") &&
                   install -o root -g root -m 0644 -- "$backup" "$pending" &&
                   mv -T -- "$pending" "$live" && file_matches "$live" "$old"; then
                    pending=
                    log "Rollback: original collector restored and checked"
                else
                    bad=1
                fi
            else
                bad=1
            fi
        fi
    fi
    if [[ -n "$pending" && "$pending" == "$base"/.e1-* ]]; then rm -f -- "$pending" || bad=1; fi
    if [[ -n "$backstage" && "$backstage" == "$base"/.e1-backup.* ]]; then rm -f -- "$backstage" || bad=1; fi
    if [[ -n "$scratch" && "$scratch" == /var/tmp/cryptkeep-e1-install.* ]]; then rm -rf -- "$scratch" || bad=1; fi
    if (( bad )); then log "STOP: recovery or scratch cleanup unconfirmed; inspect E1 only"; exit 4; fi
    log "Receipt: exit=$rc committed=$committed"
    exit "$rc"
}
trap finish EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

preflight() {
    local free jobs u suffix unitfile expected
    (( EUID == 0 )) || stop "expected existing root transport"
    (( $(date -u +%s) < $(date -u -d "$target" +%s) - 120 )) || stop "planned timer window too close or expired"
    [[ "$(state is-enabled "$unit.timer")" == disabled && "$(state is-active "$unit.timer")" == inactive ]] || stop "E1 timer not disabled and inactive"
    idle || stop "E1 service or collector process not quiescent"
    jobs=$(sys list-jobs --no-legend --plain --no-pager) || stop "cannot verify E1 job state"
    if awk -v t="$unit.timer" -v s="$unit.service" '$2==t || $2==s {found=1} END{exit !found}' <<<"$jobs"; then stop "E1 unit has a queued job"; fi
    file_matches "$live" "$old" && [[ "$(stat -c '%u:%g:%a' "$live")" == 0:0:644 ]] || stop "installed collector does not match baseline"
    file_matches "$base/e1_eval.py" "$evalhash" || stop "installed evaluator mismatch"
    for suffix in service timer; do
        u="$unit.$suffix"
        unitfile="/etc/systemd/system/$u"
        if [[ "$suffix" == service ]]; then expected="$servicehash"; else expected="$timerhash"; fi
        file_matches "$unitfile" "$expected" || stop "$u file mismatch"
        [[ "$(property "$u" FragmentPath)" == "$unitfile" && -z "$(property "$u" DropInPaths)" &&
           "$(property "$u" NeedDaemonReload)" == no ]] || stop "$u effective baseline mismatch"
    done
    [[ "$(readlink -e /var/lib/cryptkeep-e1)" == "$data" && -d "$data" ]] || stop "E1 output path mismatch"
    free=$(/usr/bin/python3 -I -B -c 'import os,sys;s=os.statvfs(sys.argv[1]);print(s.f_bavail*s.f_frsize)' "$data") || stop "unable to measure E1 output free space"
    [[ "$free" =~ ^[0-9]+$ ]] && (( free >= 12884901888 )) || stop "less than 12 GiB free on E1 output filesystem"
    [[ "$(/usr/bin/python3 --version)" == 'Python 3.12.3' ]] || stop "Python version mismatch"
    log "Preflight PASS: inactive timer/service, no E1 process/job, baseline collector/evaluator/units match, Python 3.12.3, output available bytes=$free"
}

log "Begin approved E1 v5.5 install only; one host pass; no other services or scheduled jobs changed"
preflight
[[ ! -e "$backup" && ! -L "$backup" ]] || stop "backup destination already occupied"
scratch=$(mktemp -d /var/tmp/cryptkeep-e1-install.XXXXXX)
cp -p -- "$live" "$scratch/baseline.py"
file_matches "$scratch/baseline.py" "$old" || stop "backup verification failed"
log "Baseline backup prepared in owned scratch and verified"
mkdir -- "$scratch/package" "$scratch/tests"
tar --extract --file=- --directory="$scratch/package" --no-same-owner --no-same-permissions
file_matches "$scratch/package/SHA256SUMS" "$manifest" || stop "package manifest mismatch"
(cd "$scratch/package" && sha256sum -c --strict SHA256SUMS) || stop "package integrity failure"
file_matches "$scratch/package/e1_collector.py" "$new" || stop "reviewed collector hash mismatch"
log "Package hashes PASS; starting only DiskGuardTests in scratch"
(cd "$scratch/package" && TMPDIR="$scratch/tests" timeout --signal=TERM --kill-after=5 180 /usr/bin/python3 -B -m unittest -v test_e1_collector.DiskGuardTests) || stop "19-test guard suite failed or timed out"
log "19-test guard suite PASS"
preflight
pending=$(mktemp -- "$base/.e1-next.XXXXXX")
install -o root -g root -m 0644 -- "$scratch/package/e1_collector.py" "$pending"
file_matches "$pending" "$new" || stop "staged replacement does not match"
backstage=$(mktemp -- "$base/.e1-backup.XXXXXX")
cp -p -- "$scratch/baseline.py" "$backstage"
file_matches "$backstage" "$old" || stop "backup staging mismatch"
ln -T -- "$backstage" "$backup" || stop "cannot retain the original collector exclusively"
file_matches "$backup" "$old" || stop "persistent backup mismatch"
log "Backup retained: $backup"
swapped=1
mv -T -- "$pending" "$live"
pending=
file_matches "$live" "$new" && [[ "$(stat -c '%u:%g:%a' "$live")" == 0:0:644 ]] || stop "installed read-back failed"
log "Original collector alone replaced and read back: $new"
(( $(date -u +%s) < $(date -u -d "$target" +%s) - 60 )) || stop "cannot enable within approved window"
enabling=1
sys --no-reload enable --now "$unit.timer"
[[ "$(state is-enabled "$unit.timer")" == enabled && "$(state is-active "$unit.timer")" == active ]] || stop "timer not enabled and active"
next=$(property "$unit.timer" NextElapseUSecRealtime)
[[ -n "$next" && "$(date -u -d "$next" +%FT%TZ)" == "$target" ]] || stop "next fire does not match approved time: $next"
idle || stop "collector unexpectedly active"
committed=1
log "INSTALL PASS: existing timer enabled and active; next=$target; collector service still inactive"
