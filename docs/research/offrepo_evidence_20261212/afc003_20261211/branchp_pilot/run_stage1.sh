#!/bin/bash
# Stage 1: mint / burn logs and supply identity, deploy block -> end block, no labels. Sequential, paced.
cd "$(dirname "$0")"
export INFURA_KEY_FILE="$HOME/mnt/cryptkeep_data_archive/.secrets/infura_cryptkeep_research.key" MAXSPAN=2000000 PACE=0.3
END=26531541
for spec in "UNI 0x1f9840a85d5af5bf1d1762f925bdaddc4201f984 10861674" "CRV 0xD533a949740bb3306d119CC777fa900bA034cd52 10647806" "LDO 0x5a98fcbea516cf06857215779fd812ca3bef1b32 11473216" "ENA 0x57e114B691Db790C35207b2e685D4A43181e6061 19371662" "ZRO 0x6985884C4392D348587B19cb9eAAf157F13271cd 19678360" "EIGEN 0xec53bF9167f50cDEB3Ae105f56099aaaB9061F83 18366276"; do
  set -- $spec
  echo "$(date -u +%FT%TZ) start $1" >> stage1.log
  python3 -I -B pilot_logs_v2.py $2 $3 $END stage1/$1 >> stage1.log 2>&1
  echo "$(date -u +%FT%TZ) end $1 exit=$?" >> stage1.log
done
echo "$(date -u +%FT%TZ) ALL DONE" >> stage1.log
