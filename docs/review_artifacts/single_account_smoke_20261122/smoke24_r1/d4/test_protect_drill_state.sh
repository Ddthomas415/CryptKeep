#!/bin/bash
# Rehearsal of protect_drill_state.py (item 6 drill-state protection) as root in a disposable container without systemd.
# Usage: bash test_protect_drill_state.sh RECORD
set -uo pipefail
[ "$(id -u)" = 0 ] && [ ! -d /run/systemd/system ] || { echo "REFUSED: container rehearsal only"; exit 3; }
HERE=$(cd "$(dirname "$0")" && pwd); RECORD=$(readlink -f "$1"); SHA=$(sha256sum "$RECORD" | cut -d' ' -f1)
T=$(mktemp -d); chmod 0755 "$T"; trap 'rm -rf "$T"; userdel cbptestpaper 2>/dev/null' EXIT
pass=0; fail=0; ok(){ if eval "$2"; then echo "ok   $1"; pass=$((pass+1)); else echo "FAIL $1"; fail=$((fail+1)); fi; }
P(){ PROTECT_REHEARSAL_ROOT=${ROOT:-$T/state} python3 -I -B "$HERE/protect_drill_state.py" "$@"; }
useradd --system --no-create-home --shell /usr/sbin/nologin cbptestpaper
mk(){ local X=${1:-$T/state}; mkdir -p "$X/breakout-default-btc/runtime/flags" "$X/breakout-default-btc/data" "$X/support/publisher/runtime/snapshots"
  printf '{"x":1}' > "$X/breakout-default-btc/runtime/flags/strategy_runner.status.json"
  head -c 70000 /dev/urandom > "$X/breakout-default-btc/data/paper_trading.sqlite"
  ln -s ../data/paper_trading.sqlite "$X/breakout-default-btc/runtime/db-link"
  chown -R cbptestpaper:cbptestpaper "$X/breakout-default-btc" "$X/support/publisher/runtime/snapshots"
  chown cbptestpaper:cbptestpaper "$X"; chmod 0755 "$X"; chmod 1770 "$X/breakout-default-btc/runtime"
  chmod 0700 "$X/breakout-default-btc/runtime/flags" "$X/breakout-default-btc/data"
  chmod 0600 "$X/breakout-default-btc/runtime/flags/strategy_runner.status.json"; }
mk; mkdir -m 0700 "$T/out" "$T/out2"
contents(){ (cd "$T/state" && find . -mindepth 1 -printf '%p %y %u %g %m %s %T@\n' | sort; find . -type f -exec sha256sum {} + | sort); }
c0=$(contents)
ok "plan succeeds read-only" 'P plan "$RECORD" "$SHA" "$T/out" >/dev/null && [ "$(contents)" = "$c0" ] && [ "$(stat -c "%U %a" $T/state)" = "cbptestpaper 755" ]'
ok "the reused paper account can traverse before" 'setpriv --reuid=cbptestpaper --regid=cbptestpaper --clear-groups ls "$T/state/breakout-default-btc" >/dev/null 2>&1'
ok "plan does not overwrite an existing plan" '! P plan "$RECORD" "$SHA" "$T/out" 2>/dev/null'
ok "wrong record hash refused" '! P plan "$RECORD" "$(printf %064d 0)" "$T/out2" 2>/dev/null'
chmod 0755 "$T/out2"; ok "OUT_DIR readable by others refused" '! P plan "$RECORD" "$SHA" "$T/out2" 2>/dev/null'; chmod 0700 "$T/out2"
# tamper between plan and apply, on a second identical tree
mk "$T/state2"; mkdir -m 0700 "$T/out3"
mkdir -m 0700 "$T/state2/evidence-in-tree"; ok "OUT_DIR inside the protected tree refused" '! ROOT=$T/state2 P plan "$RECORD" "$SHA" "$T/state2/evidence-in-tree" 2>/dev/null'; rmdir "$T/state2/evidence-in-tree"
ROOT=$T/state2 P plan "$RECORD" "$SHA" "$T/out3" >/dev/null; printf 'y' >> "$T/state2/breakout-default-btc/runtime/flags/strategy_runner.status.json"
ok "a tree changed after the plan is refused, and nothing changes" '! ROOT=$T/state2 P apply "$RECORD" "$SHA" "$T/out3" 2>/dev/null && [ "$(stat -c "%U %a" $T/state2)" = "cbptestpaper 755" ]'
# apply on the untouched plan
ok "apply reports PROTECTED" 'P apply "$RECORD" "$SHA" "$T/out" | grep -q "\"verdict\": \"PROTECTED\""'
ok "top directory is now root:root 0700" '[ "$(stat -c "%u %g %a" $T/state)" = "0 0 700" ]'
ok "contents, owners, modes, sizes, mtimes and hashes below the top are unchanged" '[ "$(contents)" = "$c0" ]'
ok "the reused paper account can no longer traverse" '! setpriv --reuid=cbptestpaper --regid=cbptestpaper --clear-groups ls "$T/state/breakout-default-btc" >/dev/null 2>&1'
ok "before, after and verdict records written root 0600" 'for f in before after verdict; do [ "$(stat -c "%u %a" $T/out/$f.json)" = "0 600" ] || exit 1; done'
ok "verdict lists only the top directory as changed and counts hashed files" 'python3 -c "import json,sys; v=json.load(open(sys.argv[1])); sys.exit(0 if v[\"changed\"]==[\".\"] and v[\"files_hashed\"]==2 and v[\"top_before\"][\"mode\"]==0o755 else 1)" $T/out/verdict.json'
ok "a second apply is refused" '! P apply "$RECORD" "$SHA" "$T/out" 2>/dev/null'
echo "$pass/$((pass+fail)) passed"; [ "$fail" = 0 ]
