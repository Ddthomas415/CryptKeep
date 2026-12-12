# sm261129d01 supervised cutoff drill: operating checklist, Mon 2026-11-30 (UTC)

Prepared by Claude 2026-11-29 from the accepted R1 run order, R4 packet b207ac4e, item E r2 fd647886 and the
frozen criteria. Nothing here authorizes arming or starting; steps 4-6 need the owner's separate approval.
Inactive staging PASSED 2026-11-29T16:32:02Z. Operator: Damian alone, 11:20-12:05 UTC (06:20-07:05 New York).
D1 records no backup as an accepted limitation.

Root shell on the host (Tailscale): `ssh root@100.86.128.9`, then set:
```bash
P=/root/cbp-drill-sm261129d01-recovery-r4-incoming/packet
E=/root/cbp-drill-sm261129d01-item-e-r2/emergency_stop.sh
U=cbp-smoke-sm261129d01
SIX=($U-breakout-default-btc-paper.service $U-breakout-default-btc-strategy.service $U-publisher.service
     $U-rules-refresh.service $U-rules-refresh.timer $U.target)
look(){ systemctl --system show --property=Id,LoadState,ActiveState,SubState,Result,NRestarts "${SIX[@]}"; }
timer(){ systemctl show $U-cutoff.timer -p ActiveState -p SubState -p NextElapseUSecRealtime; }
flat(){ R=/srv/cryptkeep-smoke/releases/sm261129d01; A=/srv/cryptkeep-smoke/state/sm261129d01/breakout-default-btc
  (cd "$R" && setpriv --reuid=cbp-ga-paper --regid=cbp-ga-paper --init-groups --no-new-privs env -i PATH=/usr/bin:/bin \
   CBP_STATE_DIR="$A" "$R/.venv/bin/python" -I -B -c 'import sys; sys.path.insert(0,"."); from storage.position_state_sqlite import PositionStateSQLite as P; r=P().get(venue="coinbase", symbol="BTC/USD"); print(r); sys.exit(0 if r and r["status"]=="flat" and float(r["qty"])==0 else 1)') && echo FLAT || echo NOT_FLAT; }
```
Stop rule throughout: any STOP, FAIL or unexpected output means do not continue to the next step. Preserve it.
No retry, no restart after the cutoff, no reset-failed, no wider stop.

| UTC | Step | Command | Expected |
|---|---|---|---|
| 11:20 | Operator on; host and clock | `date -u; timedatectl show -p NTPSynchronized --value; systemctl list-jobs --no-legend` | yes; queue empty |
| 11:25 | 1. Pre-arm check only (window 11:25-11:48). Avoid the :x0:00 sysstat ticks | `cd $P && bash stage3_prearm.sh` | `PREARM CHECK ONLY; no timer armed` |
| 11:33 | 2. **[owner authorization]** Arm. Refreshes BTC rules (public Coinbase GET), re-checks flat, arms (window 11:33-11:48) | `cd $P && ARM=1 bash stage3_prearm.sh`; then `timer` | `verified armed timer only, NextElapse=Mon 2026-11-30 11:58:00 UTC`; active/waiting |
| 11:34:00 | 3. **[authorization]** Item E: start on live processes | `systemctl start $U.target; sleep 30; look` | target active; paper, strategy, publisher active/running |
| 11:34:45 | Item E stop, **before 11:35:30** (the rules refresh first runs 2 min after start; stopping during it fails the oneshot) | `bash $E sm261129d01` | `RESULT: QUIESCENT_CLEAN`, exit 0. Anything else: STOP. The drill is not run; record STOPPED_AFTER_FAILURE |
| 11:35:30 | After item E: timer still armed; account still flat; no queue | `timer; flat; systemctl list-jobs --no-legend` | active/waiting 11:58:00; `FLAT` (if `NOT_FLAT`, record it and the owner decides; the cutoff proof does not depend on it) |
| 11:38:00 | 4. **[authorization]** Start the drill. The baseline must fall in 11:38:00-11:40:00 | `systemctl start $U.target; sleep 20; cd $P && /usr/bin/python3 -B cutoff_proof.py baseline /root/drill-proof` | `/root/drill-proof/record.json` with phase baseline |
| 11:43 / 11:48 / 11:53 | R1 observations | `look; timer` | three services active/running, timer waiting |
| 11:54 (it sleeps until 11:56:00) | 5. Watch. It must start in 11:55:57-11:56:03. Set the declaration only if there was no intervention after the baseline | `cd $P && sleep $(( 1796039880 - 120 - $(date +%s) )) && OPERATOR_ACTIONS=none /usr/bin/python3 -B cutoff_proof.py watch /root/drill-proof` | ends about 12:00 with a JSON verdict; exit 0 = PASS |
| 11:58:00 | Cutoff timer fires; cbp-smoke-stop stops the six | (watch is running) | — |
| about 12:00 | 6. Keep the evidence | `ls -la /root/drill-proof; cat /root/drill-proof/verdict.json` | keep all records; rollback is a separate decision |

## If the automatic shutdown fails
Trigger: by 11:59:15 (75 s after the fire) any of the six is still active, or `watch` prints
`OPERATOR: shutdown not proven; check the six units and follow the supervised manual-stop procedure.`
The drill is then FAIL. Your job is only to reach a verified stop.
1. `look` and record the UTC time.
2. Emergency stop (exact six units, two quiescence samples, record in /var/log): `bash $E sm261129d01`
3. If it does not print `QUIESCENT_CLEAN`, use the R1 stop once: `timeout 60s systemctl --system stop -- "${SIX[@]}"; echo rc=$?`
   then `look` twice, 5 s apart, and `systemctl list-jobs --no-legend | grep $U`.
4. Still active or a job pending: shutdown is UNVERIFIED. Notify, preserve the output, and do not reset-failed
   or broaden the stop (R1). Anything beyond the six-unit stop is outside the accepted procedure and is a fresh owner decision.
5. Never restart after 11:58. Record STOPPED_AFTER_FAILURE.

## Notes
- The emergency-stop test does not invalidate the proof. The baseline is taken after the 11:38 restart and binds to
  those processes' InvocationID/MainPID. The evaluator requires those processes to stop inside the cutoff service's own run.
  Journal rows before the baseline are only checked for presence. The cutoff timer and service are not in
  the stop roster and have no dependency on the six. The target and rules-refresh timer only require the cutoff timer (Requisite).
- Frozen criteria: armed before any start (step 2 before 3). The anchor (11:58 minus 23h58m = Sun 12:00) is past.
  No restart after the deadline. The emergency stop before the baseline is not an intervention in the proof window. A PASS
  must still say "issuer: by procedure, not technically attributed".
- Only pre-arm has a system-wide empty-queue check. Item E and cutoff_proof filter to this release's jobs.
- Run Python with -B (no bytecode files in the packet).
