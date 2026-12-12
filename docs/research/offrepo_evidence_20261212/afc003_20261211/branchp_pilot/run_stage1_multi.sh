#!/bin/bash
# One foreground chunk (<=150 s) of stage 1; resumes from the span cache. Daily estimated-credit cap enforced across chunks.
cd "$(dirname "$0")"
export INFURA_KEY_FILE="$HOME/mnt/cryptkeep_data_archive/.secrets/infura_cryptkeep_research.key" PACE=${PACE:-0.25}
DAILY_CAP=${DAILY_CAP:-1500000}
USED=$(python3 -I -c "
import json,glob,datetime as d;t=d.datetime.now(d.timezone.utc).date().isoformat();u=0
for f in glob.glob('stage1_multi/requests_run*.json')+glob.glob('stage1/*/requests_run*.json'):
  q=json.load(open(f));u+=q.get('est_credits') or sum((255 if m=='eth_getLogs' else 80)*n for m,n in q['attempts_by_method'].items()) if q.get('started_utc','')[:10]==t else 0
print(u)")
REMAIN=$((DAILY_CAP-USED)); TS=$(date -u +%FT%TZ)
if [ "$REMAIN" -le 0 ]; then echo "$TS daily cap reached used=$USED" | tee -a stage1_multi.log; exit 4; fi
CREDIT_BUDGET=$REMAIN timeout -k 10 -s TERM 155 python3 -I -B stage1_multi.py tokens6.json 26531541 stage1_multi; RC=$?
echo "$TS chunk exit=$RC used_before=$USED" | tee -a stage1_multi.log; exit $RC
