#!/bin/bash
cd "$(dirname "$0")"
export INFURA_KEY_FILE="$HOME/mnt/cryptkeep_data_archive/.secrets/infura_cryptkeep_research.key" PACE=${PACE:-0.25}
DAILY_CAP=${DAILY_CAP:-1500000}; N=${N:-3}
USED=$(python3 -I -c "
import json,glob,datetime as d;t=d.datetime.now(d.timezone.utc).date().isoformat();u=0
for f in glob.glob('stage1_multi/requests_run*.json')+glob.glob('trace*/*/requests_runT_*.json'):
  q=json.load(open(f));u+=q.get('est_credits',0) if q.get('started_utc','')[:10]==t else 0
try:
  L=json.load(open('usage_ledger_'+t.replace('-','')+'.json'));u+=L['total_est_credits']
except FileNotFoundError: pass
print(u)")
REMAIN=$((DAILY_CAP-USED)); TS=$(date -u +%FT%TZ)
if [ "$REMAIN" -le 0 ]; then echo "$TS daily cap reached used=$USED" | tee -a stage1_multi.log; exit 4; fi
for w in $(seq 0 $((N-1))); do CREDIT_BUDGET=$((REMAIN/N)) timeout -k 10 -s TERM 155 python3 -I -B prefetch6.py tokens6.json 26531541 stage1_multi $w $N & done
wait; echo "$TS prefetch chunk N=$N used_before=$USED cache=$(ls stage1_multi/span_cache | wc -l)" | tee -a stage1_multi.log
