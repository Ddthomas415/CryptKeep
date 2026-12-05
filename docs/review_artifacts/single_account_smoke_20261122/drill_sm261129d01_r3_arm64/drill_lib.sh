# Shared by stage1/stage2/prearm/rollback for drill sm261129d01. Source only; not executable on its own.
REL=sm261129d01
PAPER=cbp-ga-paper; STOPU=cbp-smoke-stop; RS=cbp-rs-a4653e91113030a802ec
R=/srv/cryptkeep/releases/$REL; S=/srv/cryptkeep/state/$REL; A=$S/breakout-default-btc
FULL_DIGEST=1f9d4f7762918fc7b9b16e60e809a3052c659a91053057279d653b4ec0603d46
PROFILE_SHA256=a7a7daeefa540a833fcc0259a4bb4d8aa7605390e11d9bd214fb712cc774a382
RULE_DEST=/etc/polkit-1/rules.d/49-cbp-smoke-$REL-stop.rules
if [[ -n ${LEDGER+x}${RECEIPT+x}${SYSTEMCTL+x}${PKCHECK+x} || ${NO_SYSTEMD:-0} != 0 ]]; then
  printf 'STOP: rehearsal overrides not accepted\n' >&2; exit 3
fi
export PATH=/usr/sbin:/usr/bin:/sbin:/bin LC_ALL=C
LEDGER=/root/cbp-drill-$REL-ledger.tsv
RECEIPT=/root/cbp-drill-$REL-receipt.log
SYSTEMCTL=/usr/bin/systemctl; PKCHECK=/usr/bin/pkcheck; NO_SYSTEMD=0
GUARD=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/r2_guard.py
guard(){ /usr/bin/python3 -IB "$GUARD" "$@"; }
UNIT_DIRS="/etc/systemd/system /etc/systemd/system.control /etc/systemd/system.attached /run/systemd/system /run/systemd/system.control
 /run/systemd/transient /run/systemd/generator /run/systemd/generator.early /run/systemd/generator.late /usr/local/lib/systemd/system
 /usr/lib/systemd/system /lib/systemd/system /etc/systemd/user /usr/lib/systemd/user"
PREFIXES="cbp-smoke-$REL cbp-group-a-$REL"

log(){ printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" | tee -a "$RECEIPT"; }
die(){ printf 'STOP: %s\n' "$*" >&2; exit 3; }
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

preflight_collisions(){
  local p
  for p in /srv /srv/cryptkeep /srv/cryptkeep/releases /srv/cryptkeep/state /etc/systemd/system /etc/polkit-1/rules.d; do
    if [[ -L $p || -e $p ]]; then safe_existing_dir "$p"; fi
  done
  if [[ $1 = stage1 ]]; then
    for p in "$R" "$S" "$LEDGER" "$RECEIPT"; do
      [[ ! -e $p && ! -L $p ]] || die "existing $p"
    done
  fi
  [[ ! -e $RULE_DEST && ! -L $RULE_DEST ]] || die "policy exists"
  guard inventory "$1" $UNIT_DIRS || die "inventory incomplete or collision"
}
