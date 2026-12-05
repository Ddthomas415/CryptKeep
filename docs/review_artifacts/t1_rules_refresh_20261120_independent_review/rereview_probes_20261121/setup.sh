set -e; REL=$1; MODE=$2
G=$(/opt/venv312/bin/python -c "import sys;sys.path.insert(0,'/opt/t1r');from services.control.group_a_systemd_policy import refresh_reader_group as g;print(g('$REL'))")
getent group $G >/dev/null || groupadd $G
id cbpwriter >/dev/null 2>&1 || useradd -M -s /usr/sbin/nologin cbpwriter
id cbpwatcher >/dev/null 2>&1 || useradd -M -s /usr/sbin/nologin cbpwatcher
usermod -aG $G cbpwatcher
R=/srv/cryptkeep/state/$REL; rm -rf $R; mkdir -p $R/support; chmod 755 /srv /srv/cryptkeep /srv/cryptkeep/state
for a in breakout-default ema-cross-default mean-reversion-default; do for c in btc eth sol; do
  A=$R/$a-$c; mkdir -p $A/runtime/config $A/runtime/status $A/data
  /opt/venv312/bin/python -c "import sys,json;sys.path.insert(0,'/opt/t1r');from tests.test_refresh_paper_market_rules import config;c=config();c['strategy_runner']['symbols']=['${c^^}/USD'];print(json.dumps(c))" > $A/runtime/config/user.yaml
done; done
TRAV=${3:-0750}   # traversal mode for release root, account dir and runtime/ (group = status group)
chown -R cbpwriter:cbpwriter $R; chgrp $G $R; chmod $TRAV $R
for A in $R/*-*/; do chgrp $G $A $A/runtime; chmod $TRAV $A $A/runtime; chmod 700 $A/data; chgrp $G $A/runtime/status; chmod $MODE $A/runtime/status; done
echo "group=$G status_mode=$MODE traversal=$TRAV"
