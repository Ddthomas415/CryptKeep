#!/bin/bash
# Branch P stage 1, run by the owner in macOS Terminal (no tool time limit). Resumable; safe to stop with Ctrl-C and rerun.
# Stops by itself when: stage 1 completes, the daily estimated-credit cap is reached, or a fetch is aborted for any other reason.
set -u
cd "$(dirname "$0")"
export INFURA_KEY_FILE="$HOME/Documents/cryptkeep_data_archive/.secrets/infura_cryptkeep_research.key" PACE="${PACE:-1.0}"
DAILY_CAP="${DAILY_CAP:-1500000}"
used_today() { python3 -I -c "
import json,glob,datetime as d;t=d.datetime.now(d.timezone.utc).date().isoformat();u=0
for f in glob.glob('stage1_multi/requests_run*.json'):
  q=json.load(open(f));u+=q.get('est_credits',0) if q.get('started_utc','')[:10]==t else 0
print(u)"; }
while true; do
  USED=$(used_today); REMAIN=$((DAILY_CAP-USED)); TS=$(date -u +%FT%TZ)
  if [ "$REMAIN" -le 0 ]; then echo "$TS mac: daily cap reached (used=$USED); rerun tomorrow (UTC)" | tee -a stage1_multi.log; exit 4; fi
  CREDIT_BUDGET=$REMAIN python3 -I -B prefetch6.py tokens6.json 26531541 stage1_multi 0 1; RC=$?
  echo "$TS mac: prefetch exit=$RC used_before=$USED cache=$(ls stage1_multi/span_cache | wc -l | tr -d ' ')" | tee -a stage1_multi.log
  if [ "$RC" -eq 0 ]; then break; fi
  if [ "$RC" -ne 3 ]; then exit "$RC"; fi
  # exit 3 = budget reached or aborted fetch: inspect the newest requests file before deciding to loop
  python3 -I -c "
import json,glob,os,sys;f=max(glob.glob('stage1_multi/requests_runP*'),key=os.path.getmtime);q=json.load(open(f))
sys.exit(0 if any('budget' in str(x) for x in q.get('failures',[])) else 1)" && continue
  echo "$TS mac: fetch aborted (not budget); stopping for review" | tee -a stage1_multi.log; exit 3
done
CREDIT_BUDGET=$((DAILY_CAP-$(used_today))) python3 -I -B stage1_multi.py tokens6.json 26531541 stage1_multi; RC=$?
echo "$(date -u +%FT%TZ) mac: stage1 reconcile exit=$RC" | tee -a stage1_multi.log; exit $RC
