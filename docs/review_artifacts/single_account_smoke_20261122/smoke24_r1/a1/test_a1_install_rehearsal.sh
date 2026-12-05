#!/bin/bash
# Install-and-rollback rehearsal of the ported A1 (items 4-5) with NO_SYSTEMD=1, as root, in a disposable container
# that has no running systemd. It creates the R4 layout pieces A1 depends on, runs health_stage.sh with the pinned
# drill run record, checks every write, runs health_rollback.sh and checks that nothing it added remains.
# Refuses to run anywhere else. Usage: A1_CONTAINER_REHEARSAL=1 bash test_a1_install_rehearsal.sh RECORD R4_PACKET_DIR
set -euo pipefail
[ "${A1_CONTAINER_REHEARSAL:-}" = 1 ] && [ "$(id -u)" = 0 ] && [ ! -d /run/systemd/system ] || { echo "REFUSED: container rehearsal only"; exit 3; }
PKG=$(cd "$(dirname "$0")" && pwd); RECORD=$(readlink -f "$1"); R4=$(readlink -f "$2"); SHA=$(sha256sum "$RECORD" | cut -d' ' -f1)
eval "$(python3 -I -B "$PKG/run_record.py" shell "$RECORD" "$SHA")"
pass=0; fail=0; ok(){ if eval "$2"; then echo "ok   $1"; pass=$((pass+1)); else echo "FAIL $1"; fail=$((fail+1)); fi; }
snap(){ { getent passwd | cut -d: -f1 | sort; getent group | cut -d: -f1 | sort; find /srv /etc/systemd/system /etc/cryptkeep /root -xdev \
          \( -path /root/.cache -o -path /root/.claude -o -path /root/.ccr -o -path /root/.npm -o -path /root/.local \) -prune -o -printf '%p %m %u %g\n' 2>/dev/null | sort; }; }
# ---- the R4 layout pieces A1 depends on (stage 1 and stage 2 results) ----
for p in "$SMOKE_ROOT" "/etc/systemd/system/$CUTOFF_TIMER" "/etc/systemd/system/$CUTOFF_SERVICE" "$HEALTH_LEDGER" "$(dirname "$SLACK_CRED")"; do
  [ ! -e "$p" ] || { echo "REFUSED: $p already exists"; exit 3; }; done
mkdir -p "$R/.venv" "$A/runtime/flags" "$S/support/publisher/runtime/snapshots" "$A/runtime/status"
chmod 0755 "$SMOKE_ROOT" "$SMOKE_ROOT/releases" "$SMOKE_ROOT/state" "$R" "$S" "$A" "$S/support" "$S/support/publisher" "$S/support/publisher/runtime"
chmod 1770 "$A/runtime"; chmod 0700 "$A/runtime/flags" "$S/support/publisher/runtime/snapshots"
# Stage 1 (item 6) creates the reader group and the health account and receipts them in the R3 ledger.
[ ! -e "$LEDGER" ] || { echo "REFUSED: $LEDGER already exists"; exit 3; }
groupadd --system "$RS"; groupadd --system "$HEALTHU"
useradd --system --no-user-group --gid "$HEALTHU" --groups "$RS" --no-create-home --home-dir /nonexistent --shell /usr/sbin/nologin "$HEALTHU"
(umask 077; printf 'x\tledger\t%s\tR3\nx\tgroup\t%s\t%s\nx\tgroup\t%s\t%s\nx\tuser\t%s\t%s\n' "$LEDGER" "$RS" "$(getent group "$RS")" \
  "$HEALTHU" "$(getent group "$HEALTHU")" "$HEALTHU" "$(getent passwd "$HEALTHU")" > "$LEDGER")
python3 - "$R4/$MANIFEST" "$CUTOFF_TIMER" "$CUTOFF_SERVICE" <<'PY'
import json, sys
m = json.load(open(sys.argv[1]))
for f in m["files"]:
    if f["path"].endswith((sys.argv[2], sys.argv[3])):
        open(f["path"], "w").write(f["utf8"])
PY
mkdir -p "$(dirname "$SLACK_CRED")"; printf 'dummy-not-a-webhook' > "$SLACK_CRED"; chmod 0600 "$SLACK_CRED"
before=$(snap)
# ---- refusal before install: a health account that differs from its Stage 1 receipt ----
cp "$LEDGER" "$LEDGER.orig"; sed -i "s|^\(x\tuser\t$HEALTHU\t[^:]*\):|\1X:|" "$LEDGER"
ok "install refuses a health account that differs from its Stage 1 receipt, writing nothing" \
   '! NO_SYSTEMD=1 HEALTH_SHA=x RR_SHA=x bash $PKG/health_stage.sh "$RECORD" "$SHA" "$PKG" > /tmp/a1r.out 2>&1 && grep -q "differs from its Stage 1 receipt" /tmp/a1r.out && [ ! -e "$HEALTH_LEDGER" ] && [ ! -e "$HEALTH_BASE" ]'
mv "$LEDGER.orig" "$LEDGER"; rm -f /tmp/a1r.out
# ---- install ----
out=$(NO_SYSTEMD=1 HEALTH_SHA=$(sha256sum "$PKG/smoke_health.py" | cut -d' ' -f1) RR_SHA=$(sha256sum "$PKG/run_record.py" | cut -d' ' -f1) \
      bash "$PKG/health_stage.sh" "$RECORD" "$SHA" "$PKG" 2>&1) || { echo "$out"; echo "FAIL install"; exit 1; }
echo "$out" | sed 's/^/   | /'
ok "health account (from Stage 1) unchanged, locked, only in its own group and the reader group" \
   '[ "$(id -Gn $HEALTHU | tr " " "\n" | sort | tr "\n" " ")" = "$(printf "%s\n" $HEALTHU $RS | sort | tr "\n" " ")" ] && passwd -S $HEALTHU | grep -qE " (L|LK) "'
ok "tree modes and owners" '[ "$(stat -c "%U %a" $HEALTH_BASE)" = "root 755" ] && [ "$(stat -c "%U %a" $HEALTH_BASE/log)" = "$HEALTHU 750" ] \
   && [ "$(stat -c "%U %a" $HEALTH_BASE/stop-request)" = "$HEALTHU 700" ] && [ "$(stat -c "%U %a" $HEALTH_BASE/stop-done)" = "root 700" ]'
ok "checker, record module and pinned record installed root 0644 with matching hashes" \
   'for f in smoke_health.py run_record.py; do cmp -s $PKG/$f $HEALTH_BASE/bin/$f || exit 1; done; cmp -s "$RECORD" $HEALTH_BASE/bin/run_record.json && [ "$(stat -c "%U %a" $HEALTH_BASE/bin/run_record.json)" = "root 644" ]'
ok "A1 emergency_stop.sh not installed (item E r2 is the emergency stop)" '[ ! -e $HEALTH_BASE/bin/emergency_stop.sh ]'
ok "four units installed root 0644; health service runs the pinned record" \
   'for u in $HS $HT $CP $CS; do [ "$(stat -c "%U %a" /etc/systemd/system/$u)" = "root 644" ] || exit 1; done; grep -Fq "check $HEALTH_BASE/bin/run_record.json $SHA" /etc/systemd/system/$HS'
ok "installed checker accepts its installed record" 'python3 -I -B $HEALTH_BASE/bin/run_record.py verify $HEALTH_BASE/bin/run_record.json $SHA >/dev/null'
ok "search-only modes on the three state dirs" '[ "$(stat -c %a $A/runtime)" = 1771 ] && [ "$(stat -c %a $A/runtime/flags)" = 701 ] && [ "$(stat -c %a $S/support/publisher/runtime/snapshots)" = 701 ]'
ok "ledger root 0600 with every write" '[ "$(stat -c "%U %a" $HEALTH_LEDGER)" = "root 600" ] && [ "$(grep -c $'"'"'\tfile\t'"'"' $HEALTH_LEDGER)" = 7 ] && [ "$(grep -c $'"'"'\tmode\t'"'"' $HEALTH_LEDGER)" = 3 ]'
ok "a second install refuses (ledger exists)" '! NO_SYSTEMD=1 HEALTH_SHA=x RR_SHA=x bash $PKG/health_stage.sh "$RECORD" "$SHA" "$PKG" >/dev/null 2>&1'
ok "install with a mismatched record hash refuses" '! NO_SYSTEMD=1 HEALTH_SHA=x RR_SHA=x bash $PKG/health_stage.sh "$RECORD" "$(printf %064d 0)" "$PKG" >/dev/null 2>&1'
# ---- rollback ----
rb=$(NO_SYSTEMD=1 bash "$PKG/health_rollback.sh" "$RECORD" "$SHA" "$PKG" 2>&1) || { echo "$rb"; echo "FAIL rollback"; exit 1; }
echo "$rb" | sed 's/^/   | /'
after=$(snap)
ok "rollback restores files, dirs and modes exactly and keeps the Stage 1 identities (only the rolled-back ledger remains)" \
   '[ "$(diff <(echo "$before") <(echo "$after") | grep "^>" | grep -v "rolled-back" | wc -l)" = 0 ] && [ "$(diff <(echo "$before") <(echo "$after") | grep -c "^<")" = 0 ]'
# ---- clean the rehearsal scaffolding ----
rm -rf "$SMOKE_ROOT" "/etc/systemd/system/$CUTOFF_TIMER" "/etc/systemd/system/$CUTOFF_SERVICE" "$(dirname "$SLACK_CRED")" "$HEALTH_LEDGER".rolled-back.*
userdel "$HEALTHU" 2>/dev/null || true; groupdel "$HEALTHU" 2>/dev/null || true; groupdel "$RS" 2>/dev/null || true
rm -f "$LEDGER"; rmdir /etc/cryptkeep/smoke /etc/cryptkeep 2>/dev/null || true
echo "$pass/$((pass+fail)) passed"; [ "$fail" = 0 ]
