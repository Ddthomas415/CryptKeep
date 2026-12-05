# Shared by stage1/stage2/prearm/rollback for one release. Source only; not executable on its own.
# Every release-specific value comes from the packet's run record (run_record.json), pinned by its one line in the
# packet's SHA256SUMS and validated by run_record.py (24 h assignment item 5). No release literal below.
_rr_pkg=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
_rr_sha=$(/usr/bin/awk '$2 == "run_record.json" && $1 ~ /^[0-9a-f]{64}$/ {print $1; n++} END {exit n != 1}' "$_rr_pkg/SHA256SUMS") &&
  _rr=$(/usr/bin/python3 -IB "$_rr_pkg/run_record.py" shell "$_rr_pkg/run_record.json" "$_rr_sha") ||
  { printf 'STOP: run record missing, unpinned or invalid\n' >&2; exit 3; }
eval "$(printf '%s\n' "$_rr" | /usr/bin/sed 's/^/RR_/')"; unset _rr _rr_sha _rr_pkg
REL=$RR_REL
PAPER=$RR_PAPER; STOPU=$RR_STOPU; RS=$RR_RS
SMOKE_ROOT=$RR_SMOKE_ROOT
R=$SMOKE_ROOT/releases/$REL; S=$SMOKE_ROOT/state/$REL; A=$S/breakout-default-btc
FULL_DIGEST=9071974664fcc49d1286908dfe083910e0c95f2b943971ec23cbe50cfbbef28e
PROFILE_SHA256=a7a7daeefa540a833fcc0259a4bb4d8aa7605390e11d9bd214fb712cc774a382
RULE_DEST=/etc/polkit-1/rules.d/49-cbp-smoke-$REL-stop.rules
[[ $R == "$RR_R" && $S == "$RR_S" && $A == "$RR_A" && $RULE_DEST == "$RR_RULE_DEST" ]] ||
  { printf 'STOP: derived paths differ from the run record\n' >&2; exit 3; }
MANIFEST=$RR_MANIFEST; MANIFEST_SHA=$RR_MANIFEST_SHA; RULE_FILE=$RR_RULE_FILE; RULE_SHA=$RR_RULE_SHA
FIRE=$RR_FIRE; PREARM_CHECK_FROM=$RR_PREARM_CHECK_FROM; ARM_FROM=$RR_ARM_FROM; ARM_UNTIL=$RR_ARM_UNTIL
CUTOFF_TIMER=$RR_CUTOFF_TIMER
if [[ -n ${LEDGER+x}${RECEIPT+x}${SYSTEMCTL+x}${PKCHECK+x} || ${NO_SYSTEMD:-0} != 0 ]]; then
  printf 'STOP: rehearsal overrides not accepted\n' >&2; exit 3
fi
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
LEDGER=$RR_LEDGER
RECEIPT=$RR_RECEIPT
SYSTEMCTL=/usr/bin/systemctl; PKCHECK=/usr/bin/pkcheck; NO_SYSTEMD=0
GUARD=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/r2_guard.py
guard(){ /usr/bin/python3 -IB "$GUARD" "$@"; }
UNIT_DIRS="/etc/systemd/system /etc/systemd/system.control /etc/systemd/system.attached /run/systemd/system /run/systemd/system.control
 /run/systemd/transient /run/systemd/generator /run/systemd/generator.early /run/systemd/generator.late /usr/local/lib/systemd/system
 /usr/lib/systemd/system /lib/systemd/system /etc/systemd/user /usr/lib/systemd/user"
PREFIXES="cbp-smoke-$REL cbp-group-a-$REL"

log(){ printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" | tee -a "$RECEIPT"; }
die(){ printf 'STOP: %s\n' "$*" >&2; exit 3; }
readonly STAGING_CUTOFF=$RR_STAGING_CUTOFF # from the run record; not the launch or cutoff time.
staging_now(){ /usr/bin/date -u +%s; }
staging_seconds_left(){
  local now
  now=$(staging_now) || die "staging clock unavailable"
  [[ $now =~ ^[1-9][0-9]{0,10}$ ]] || die "invalid staging clock"
  (( now < STAGING_CUTOFF )) || die "staging window closed"
  printf '%s\n' "$((STAGING_CUTOFF - now))"
}
require_staging_window(){ staging_seconds_left >/dev/null; }
# Staging lock and incoming directory: the R4 drill recovery path, or the smoke24 Stage 1 variant (item 6).
case $RR_KIND in
  drill) RECOVERY_LOCK_DIR=/root/cbp-drill-$REL-arm64-isolated-incoming
         PREFLIGHT_OK='recovery preflight OK; original receipts, identities and flat state are read-only' ;;
  smoke24) RECOVERY_LOCK_DIR=/root/cbp-smoke24-$REL-incoming
         PREFLIGHT_OK='smoke24 preflight OK; drill state protected; reused accounts equal the drill Stage 1 receipts' ;;
  *) printf 'STOP: unknown run record kind\n' >&2; exit 3 ;;
esac
lock_recovery(){
  safe_existing_dir /root
  safe_existing_dir "$RECOVERY_LOCK_DIR"
  exec 9<"$RECOVERY_LOCK_DIR" || die "cannot open recovery lock"
  require_recovery_lock
}
require_recovery_lock(){
  [[ "$RECOVERY_LOCK_DIR" -ef /proc/self/fd/9 ]] &&
    /usr/bin/flock --exclusive --nonblock 9 || die "recovery lock missing or held by another attempt"
}
require_recovery_attempt(){
  require_recovery_lock
  [[ ${CBP_RECOVERY_ATTEMPT:-} =~ ^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$ ]] || die "invalid recovery attempt"
}
recovery_marker(){
  printf 'RECOVERY_%s\t%s\n' "$1" "$CBP_RECOVERY_ATTEMPT"
}
mark_recovery(){ recovery_marker "$1" >>"$RECEIPT"; }
owns_recovery_journal(){
  local first f
  for f in "$LEDGER" "$RECEIPT"; do
    [[ -f "$f" && ! -L "$f" && $(stat -c '%u:%g:%a:%h' "$f") == 0:0:600:1 ]] || return 1
  done
  IFS= read -r first <"$RECEIPT" &&
    [[ "$first" == "$(recovery_marker ATTEMPT)" ]] &&
    grep -Fq "$PREFLIGHT_OK" "$RECEIPT"
}
manager_reload_settled(){
  # No submission by this attempt, or exactly one successfully acknowledged submission.
  awk -F '\t' -v id="$CBP_RECOVERY_ATTEMPT" '
    /^RECOVERY_RELOAD/ {
      if (NF != 2 || $2 != id) exit 1
      if ($1 == "RECOVERY_RELOAD_BEGIN" && state == 0) state = 1
      else if ($1 == "RECOVERY_RELOAD_DONE" && state == 1) state = 2
      else exit 1
    }
    END { if (state == 1) exit 1 }
  ' "$RECEIPT"
}
staging_budget(){
  local left
  left=$(staging_seconds_left) || return 3
  # End forward execution ahead of the wall cutoff, including its kill grace.
  (( left > 10 )) || die "not enough time before staging cutoff"
  left=$((left - 10))
  (( left <= 600 )) || left=600
  printf '%s\n' "$left"
}
sha(){ sha256sum "$1" | cut -d' ' -f1; }
tree_digest(){ (cd "$1" && find . "${@:2}" -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum | sha256sum | cut -d' ' -f1); }
# ledger: utc<TAB>kind<TAB>path-or-name<TAB>fingerprint. Written right after each successful create.
led(){ guard record "$LEDGER" "$1" "$2" "$3"; }
mkdir_new(){ # path owner group mode: create a NEW directory only; never touches an existing one
  [ ! -e "$1" ] && [ ! -L "$1" ] || die "refusing to reuse existing path $1"
  led intent "$1" mkdir; mkdir -m 0700 "$1"; chown "$2:$3" "$1"; chmod "$4" "$1"
  local fp; fp=$(guard fp "$1") || die "directory receipt"; led dir "$1" "$fp"; }
file_new(){ # src dest owner group mode
  [ ! -e "$2" ] && [ ! -L "$2" ] || die "refusing to overwrite $2"
  led intent "$2" file
  (umask 077; set -C; cat -- "$1" > "$2"); chown "$3:$4" "$2"; chmod "$5" "$2"
  local fp; fp=$(guard fp "$2") || die "file receipt"; led file "$2" "$fp"; }
safe_existing_dir(){ # existing ancestor must be a real root-owned dir, not group/other-writable; left untouched
  [ -d "$1" ] && [ ! -L "$1" ] && [ "$(stat -c %u "$1")" = 0 ] && [ $(( 0$(stat -c %a "$1") & 022 )) = 0 ] || die "unsafe existing ancestor $1"; }

preflight_paths(){
  local p
  safe_existing_dir /
  safe_existing_dir /srv
  safe_existing_dir /etc/systemd/system
  safe_existing_dir /etc/polkit-1/rules.d
  if [[ $1 = stage1 ]]; then
    for p in "$SMOKE_ROOT" "$LEDGER" "$RECEIPT"; do
      [[ ! -e $p && ! -L $p ]] || die "existing $p"
    done
  else
    for p in "$SMOKE_ROOT" "${R%/*}" "${S%/*}"; do safe_existing_dir "$p"; done
  fi
  [[ ! -e $RULE_DEST && ! -L $RULE_DEST ]] || die "policy exists"
}

preflight_collisions(){
  preflight_paths "$1"
  guard inventory "$1" $UNIT_DIRS || die "inventory incomplete or collision"
}
