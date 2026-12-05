#!/bin/bash
# Undo ONLY writes recorded in this attempt's ledger, newest first, and only if still unchanged.
# Never touches anything the ledger does not list (e.g. a pre-existing polkit rule). Keeps journals, and keeps any
# state file that changed after creation (processes ran) or any directory that is not empty. Prints the residual.
set -euo pipefail
. "$(dirname "$0")/drill_lib.sh"
[ "$(id -u)" = 0 ] || die "not root"; [ -s "$LEDGER" ] || die "no ledger: nothing attributable to undo"
if [ "$NO_SYSTEMD" != 1 ]; then
  for u in $($SYSTEMCTL list-units --all --plain --no-legend "cbp-smoke-$REL*" | awk '{print $1}'); do
    case "$($SYSTEMCTL show -P ActiveState "$u")" in inactive|failed) ;; *) die "$u is not inactive; stop it first (rollback never stops units)";; esac; done
fi
for u in $PAPER $STOPU; do if getent passwd $u >/dev/null && pgrep -u $u >/dev/null; then die "processes still running as $u"; fi; done
RES=(); reload=0
keep(){ RES+=("$1"); log "KEPT: $1"; }
tac "$LEDGER" | while IFS=$'\t' read -r ts kind path fp; do printf '%s\t%s\t%s\n' "$kind" "$path" "$fp"; done > "$LEDGER.undo"
while IFS=$'\t' read -r kind path fp; do
  case "$kind" in
    file) if [ ! -e "$path" ]; then log "gone already: $path"
          elif [ ! -L "$path" ] && [ "$(sha "$path")" = "$fp" ]; then rm -f -- "$path"; log "removed file $path"; case "$path" in /etc/systemd/*) reload=1;; esac
          else keep "$path changed since this attempt wrote it"; fi;;
    dir)  if [ ! -e "$path" ]; then log "gone already: $path"
          elif rmdir -- "$path" 2>/dev/null; then log "removed dir $path"; case "$path" in /etc/systemd/*) reload=1;; esac
          else keep "$path not empty: $(ls -A "$path" | head -5 | tr '\n' ' ')"; fi;;
    tree) want_rel=${fp#release=}; want_rel=${want_rel%%;*}; want_venv=${fp##*venv=}
          if [ -d "$path" ] && [ "$(tree_digest "$path" -path ./.venv -prune -o)" = "$want_rel" ] && [ "$(tree_digest "$path/.venv")" = "$want_venv" ]; then
            rm -rf -- "$path/.venv"; find "$path" -mindepth 1 -delete; log "emptied release tree $path (unchanged)"
          else keep "release tree $path changed or missing"; fi;;
    user|group) : ;;          # handled after files, below
    *) : ;;
  esac
done < "$LEDGER.undo"
# release root dir is ledgered as 'dir' and is removed in the loop above once emptied; re-run loop order guarantees tree before dir
for n in $(awk -F'\t' '$2=="user"{print $3}' "$LEDGER"); do
  if getent passwd "$n" >/dev/null; then
    owned=$(find /srv /etc /var/lib /tmp -xdev -uid "$(id -u "$n")" 2>/dev/null | head -3)
    if [ -z "$owned" ]; then userdel "$n"; log "removed user $n"; else keep "user $n still owns files: $owned"; fi; fi; done
for g in $(awk -F'\t' '$2=="group"{print $3}' "$LEDGER"); do
  if getent group "$g" >/dev/null; then
    owned=$(find /srv /etc /var/lib /tmp -xdev -gid "$(getent group "$g" | cut -d: -f3)" 2>/dev/null | head -3)
    if [ -z "$owned" ]; then groupdel "$g" 2>/dev/null && log "removed group $g" || keep "group $g could not be removed"; else keep "group $g still owns files: $owned"; fi; fi; done
[ "$NO_SYSTEMD" = 1 ] || { [ $reload = 0 ] || $SYSTEMCTL daemon-reload; }
log "ROLLBACK DONE. Residual vs pre-attempt baseline:"
for p in $R $S $RULE_DEST; do [ -e "$p" ] && log "  present: $p" || true; done
find /etc/systemd/system -maxdepth 1 -name "cbp-smoke-$REL*" 2>/dev/null | sed 's/^/  present: /' | tee -a "$RECEIPT"
for n in $PAPER $STOPU $RS; do if getent passwd $n >/dev/null || getent group $n >/dev/null; then log "  present identity: $n"; fi; done
mv "$LEDGER" "$LEDGER.rolled-back.$(date -u +%Y%m%dT%H%M%SZ)"; rm -f "$LEDGER.undo"
