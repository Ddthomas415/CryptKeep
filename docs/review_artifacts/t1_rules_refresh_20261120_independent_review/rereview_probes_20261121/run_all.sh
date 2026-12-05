#!/bin/bash
# Reproduces every R1/R2 re-review scenario in order. Run as root on a disposable Linux box with /opt/t1r and /opt/venv312.
REL=rereview42; R=/srv/cryptkeep/state/$REL; P=/opt/venv312/bin/python; D=/opt/rr_probe
W(){ runuser -u cbpwriter -- $P -B $D/driver.py "$1" $REL | tail -2 | cut -c1-240; }
WN(){ unshare -n runuser -u cbpwriter -- $P -B $D/driver.py network $REL | tail -2 | cut -c1-240; }
V(){ runuser -u cbpwatcher -- $P -B $D/watch.py $REL; }
echo "## S1 R1: status dirs 0750 (no setgid)"; bash $D/setup.sh $REL 0750; touch $D/mark; W synthetic
echo "files created by S1: $(find $R -newer $D/mark -type f | wc -l)"
echo "## S2 R1: publication error after preflight"; bash $D/setup.sh $REL 2750 >/dev/null
mkdir $R/breakout-default-btc/runtime/status/rules_refresh.json; chown cbpwriter:cbpwriter $R/breakout-default-btc/runtime/status/rules_refresh.json
W synthetic; echo "regular status files: $(find $R -path '*runtime/status/rules_refresh.json' -type f | wc -l)/9; receipts: $($P $D/receipts.py $R | grep -c usable)/9"
A=$R/breakout-default-eth; stat -c '%n %U:%G %a' $A/runtime/status $A/runtime/status/rules_refresh.json $A/data $A/data/execution.sqlite | sed "s#$R/##"
runuser -u cbpwatcher -- bash -c "cat $A/runtime/status/rules_refresh.json >/dev/null && echo 'watcher reads status: yes'; if echo x >> $A/runtime/status/rules_refresh.json 2>/dev/null; then echo 'watcher writes status: YES'; else echo 'watcher writes status: denied'; fi; if touch $A/runtime/status/x 2>/dev/null; then echo 'watcher creates: YES'; else echo 'watcher creates: denied'; fi; if cat $A/data/execution.sqlite >/dev/null 2>&1; then echo 'watcher reads DB: YES'; else echo 'watcher reads DB: denied'; fi; if ls $A/data >/dev/null 2>&1; then echo 'watcher lists data/: YES'; else echo 'watcher lists data/: denied'; fi"
echo "## S3 R2: thresholds (fresh tree)"; bash $D/setup.sh $REL 2750 >/dev/null
echo -n "before any status: "; V
echo "- success"; W synthetic; V
echo "- failure 1 (real ccxt, no network)"; WN; V
echo "- failure 2"; WN; V; echo "eth status: $(python3 -c "import json;d=json.load(open('$A/runtime/status/rules_refresh.json'));print('ok',d['ok'],'failures',d['consecutive_failures'])")"
echo "- recovery"; W synthetic; V
echo "## S4 R2: missing receipt"; F=$R/breakout-default-btc/data/execution.sqlite; chmod 400 $F; WN; W synthetic; chmod 600 $F
echo "btc status after receipt failure: $(python3 -c "import json;d=json.load(open('$R/breakout-default-btc/runtime/status/rules_refresh.json'));print('ok',d['ok'],'failures',d['consecutive_failures'],'last_success_ts',d['last_success_ts'])")"
echo "## S5 residual: symlinked per-account lock"; L=$R/breakout-default-btc/data/rules_refresh.flock; rm -f $L; ln -s /tmp/elsewhere $L; chown -h cbpwriter:cbpwriter $L; W synthetic; rm -f $L
echo "## S6 N3: non-transport per-symbol error on BTC accounts"; bash $D/setup.sh $REL 2750 >/dev/null; W synthetic >/dev/null; W invalid_btc
$P - <<PY
import sqlite3, json
for a in ("breakout-default-btc","breakout-default-eth"):
    c=sqlite3.connect("file:$R/"+a+"/data/execution.sqlite?mode=ro",uri=True)
    active=json.loads(c.execute("select rules_json from market_rules_cache").fetchone()[0])["active"]
    st=c.execute("select ok,reason_code,consecutive_failures from market_rules_refresh_status").fetchone(); c.close()
    print(a, "cached rules active:", active, "| refresh status:", st)
PY
