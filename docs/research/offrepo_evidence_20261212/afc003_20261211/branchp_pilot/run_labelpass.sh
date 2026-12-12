#!/bin/bash
# One foreground chunk of the label pass; daily cap counts every request file of the UTC day plus that day's usage ledger.
cd "$(dirname "$0")"
export INFURA_KEY_FILE="$HOME/mnt/cryptkeep_data_archive/.secrets/infura_cryptkeep_research.key" PACE=${PACE:-0.5}
DAILY_CAP=${DAILY_CAP:-1400000}
USED=$(python3 -I -c "
import json,glob,datetime as d;t=d.datetime.now(d.timezone.utc).date().isoformat();u=0
for f in glob.glob('stage1_multi/requests_run*.json')+glob.glob('trace*/*/requests_runT_*.json')+glob.glob('labelpass_v1/requests_runL_*.json')+glob.glob('beigen_v1/requests_runB_*.json')+glob.glob('ldo_governance/requests_*.json'):
  q=json.load(open(f));u+=q.get('est_credits',0) if q.get('started_utc','')[:10]==t else 0
try:
  L=json.load(open('usage_ledger_'+t.replace('-','')+'.json'));u+=L['total_est_credits']
except FileNotFoundError: pass
print(u)")
REMAIN=$((DAILY_CAP-USED)); TS=$(date -u +%FT%TZ)
if [ "$REMAIN" -le 0 ]; then echo "$TS labelpass: daily cap reached used=$USED" | tee -a labelpass.log; exit 4; fi
CREDIT_BUDGET=$REMAIN timeout -k 10 -s TERM 150 python3 -I -B labelpass.py labels_v1.json tokens6.json 26531541 labelpass_v1; RC=$?
echo "$TS labelpass chunk exit=$RC used_before=$USED" | tee -a labelpass.log; exit $RC
