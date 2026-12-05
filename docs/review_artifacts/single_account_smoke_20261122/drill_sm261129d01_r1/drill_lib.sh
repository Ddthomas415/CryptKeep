# Shared by stage1/stage2/prearm/rollback for drill sm261129d01. Source only; not executable on its own.
REL=sm261129d01
PAPER=cbp-ga-paper; STOPU=cbp-smoke-stop; RS=cbp-rs-a4653e91113030a802ec
R=/srv/cryptkeep/releases/$REL; S=/srv/cryptkeep/state/$REL; A=$S/breakout-default-btc
FULL_DIGEST=1f9d4f7762918fc7b9b16e60e809a3052c659a91053057279d653b4ec0603d46
PROFILE_SHA256=a7a7daeefa540a833fcc0259a4bb4d8aa7605390e11d9bd214fb712cc774a382
RULE_DEST=/etc/polkit-1/rules.d/49-cbp-smoke-$REL-stop.rules
LEDGER=${LEDGER:-/root/cbp-drill-$REL-ledger.tsv}          # append-only record of every write this attempt made
RECEIPT=${RECEIPT:-/root/cbp-drill-$REL-receipt.log}
NO_SYSTEMD=${NO_SYSTEMD:-0}                                   # 1 only in the container rehearsal (no systemd/polkit)
SYSTEMCTL=${SYSTEMCTL:-systemctl}; PKCHECK=${PKCHECK:-pkcheck}
UNIT_DIRS="/etc/systemd/system /etc/systemd/system.control /etc/systemd/system.attached /run/systemd/system /run/systemd/system.control
 /run/systemd/transient /run/systemd/generator /run/systemd/generator.early /run/systemd/generator.late /usr/local/lib/systemd/system
 /usr/lib/systemd/system /lib/systemd/system /etc/systemd/user /usr/lib/systemd/user"
PREFIXES="cbp-smoke-$REL cbp-group-a-$REL"

log(){ printf '%s %s\n' "$(date -u +%FT%TZ)" "$*" | tee -a "$RECEIPT"; }
die(){ log "STOP: $*"; exit 3; }
sha(){ sha256sum "$1" | cut -d' ' -f1; }
tree_digest(){ (cd "$1" && find . "${@:2}" -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum | sha256sum | cut -d' ' -f1); }
# ledger: utc<TAB>kind<TAB>path-or-name<TAB>fingerprint. Written right after each successful create.
led(){ printf '%s\t%s\t%s\t%s\n' "$(date -u +%FT%TZ)" "$1" "$2" "$3" >> "$LEDGER"; }
mkdir_new(){ # path owner group mode: create a NEW directory only; never touches an existing one
  [ ! -e "$1" ] && [ ! -L "$1" ] || die "refusing to reuse existing path $1"
  mkdir "$1"; led dir "$1" -; chown "$2:$3" "$1"; chmod "$4" "$1"; }
file_new(){ # src dest owner group mode
  [ ! -e "$2" ] && [ ! -L "$2" ] || die "refusing to overwrite $2"
  install -o "$3" -g "$4" -m "$5" "$1" "$2"; led file "$2" "$(sha "$2")"; }
safe_existing_dir(){ # existing ancestor must be a real root-owned dir, not group/other-writable; left untouched
  [ -d "$1" ] && [ ! -L "$1" ] && [ "$(stat -c %u "$1")" = 0 ] && [ $(( 0$(stat -c %a "$1") & 022 )) = 0 ] || die "unsafe existing ancestor $1"; }

preflight_collisions(){ # read-only; must pass before ANY write in stage 1 and again before stage 2
  local p d hits
  if [ "$1" = stage1 ]; then for p in $R $S; do [ ! -e "$p" ] && [ ! -L "$p" ] || die "path exists: $p"; done
    for n in $PAPER $STOPU $RS; do if getent passwd "$n" >/dev/null; then die "user exists: $n"; fi; if getent group "$n" >/dev/null; then die "group exists: $n"; fi; done; fi
  for p in /srv /srv/cryptkeep /srv/cryptkeep/releases /srv/cryptkeep/state; do if [ -e "$p" ]; then safe_existing_dir "$p"; fi; done
  for d in $UNIT_DIRS; do [ -d "$d" ] || continue; for p in $PREFIXES; do
    hits=$(find "$d" -maxdepth 2 -name "$p*" -print 2>/dev/null | head -5 || true); [ -z "$hits" ] || die "unit file/alias/drop-in collision: $hits"; done; done
  [ ! -e "$RULE_DEST" ] || die "polkit rule path exists: $RULE_DEST"
  hits=$(grep -l -E "$PAPER|$STOPU|cbp-smoke-$REL|cbp-group-a-$REL" /etc/polkit-1/rules.d/* /usr/share/polkit-1/rules.d/* /etc/sudoers /etc/sudoers.d/* 2>/dev/null || true)
  [ -z "$hits" ] || die "existing policy names our identities/units: $hits"
  if [ "$NO_SYSTEMD" != 1 ]; then
    for p in $PREFIXES; do
      [ -z "$($SYSTEMCTL list-units --all --plain --no-legend "$p*")" ] || die "loaded units with prefix $p"
      [ -z "$($SYSTEMCTL list-unit-files --no-legend "$p*")" ] || die "unit files with prefix $p"; done
    [ -z "$($SYSTEMCTL list-jobs --no-legend)" ] || die "systemd has queued jobs; not starting"
  fi
  return 0
}
