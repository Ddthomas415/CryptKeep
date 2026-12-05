# Single-account paper smoke: supervision and stop

Offline procedure for step 1b only. No start, install or scheduling instruction.
Applies to smoke.patch f4ef67d57637e180662a60a04666c3bb904ea174b66f3f332784f3b6bfb68023 on 109177b0d.
Does not replace full-group controls, commissioning criteria or the evidence template.

## Before any authorized run

- Record the named operator, backup operator, tested contact method, coverage through final verification,
  deadline in UTC (start plus 24 h), and who owns the stop at each handover. Acknowledged handover only.
  If supervision or timely stop cannot be assured, do not start; there is no automatic deadline stop.
- Before provisioning, require an unused release ID: check both release and state roots, unit files,
  drop-ins, loaded units and queued jobs in BOTH namespaces. Reject collisions, existing paths (including
  dangling symlinks), ambiguous identity or incomplete inventory. Do not reuse an old release to save setup.
  After provisioning, verify exclusive roots, paper-only BTC profile, effective unit files/overrides, exact
  stop privileges and roster. Abort if anything points to a full-group target, shared state or other accounts.
- Use Bash in the approved host context only. Set RELEASE to the verified ID, not a sample or a wildcard.
  Initialize and inspect these six exact names before any operation:

```bash
[[ ${RELEASE:-} =~ ^[a-z0-9]{8,40}$ ]] || exit 1
p="cbp-smoke-$RELEASE"
units=("$p.target" "$p-rules-refresh.timer" "$p-rules-refresh.service"
       "$p-breakout-default-btc-strategy.service" "$p-breakout-default-btc-paper.service"
       "$p-publisher.service")
printf '%s\n' "${units[@]}"
```

## During the run

Record actual start, UTC deadline and each observation in RUN.md. At start, every five minutes,
at handover and before stopping, inspect all six by name:

```bash
systemctl --system show --property=Id,LoadState,ActiveState,SubState,Result,NRestarts "${units[@]}"
```

Require the target active, timer active/waiting and the three long-running services active/running.
The refresh oneshot can be inactive between firings: verify timer next/last trigger, last service
result and actual fresh BTC receipt at breakout-default-btc/runtime/status/rules_refresh.json.
Record runner/engine status advance, quote age and the evidence samples in the step 1b template;
an active target or zero restarts is not proof that the account is progressing. Missing observations,
failed/stale components, lost supervision or scope drift: record time and reason and stop early;
no automatic restart or silent extension. No forced trades. Watcher/alert evidence: NOT COLLECTED.

## Stop and verify

Start shutdown early enough for the reviewed 60-second stop budget plus verification margin
before the deadline; record actual elapsed observation time, even if less than 24 h. If already
late, stop immediately and record the overrun. Use the approved operator and exact smoke names,
not op.py stop-everything, the full-group target, a wildcard or a global stop. Submit one transaction:

```bash
timeout 60s systemctl --system stop -- "${units[@]}"
```

Record exit code, UTC and diagnostics even on timeout. A client timeout does not cancel the manager job.
Verify independently of the stop result. This read-only Bash function succeeds only for six loaded,
inactive units with no listed jobs for them; failures to inspect are not evidence of shutdown.

```bash
smoke_quiet() {
    local u jobs value
    [[ ${#units[@]} == 6 ]] || return 1
    for u in "${units[@]}"; do
        value=$(systemctl --system show -p LoadState --value "$u") || return 1
        [[ $value == loaded ]] || return 1
        value=$(systemctl --system show -p ActiveState --value "$u") || return 1
        [[ $value == inactive ]] || return 1
    done
    jobs=$(systemctl --system list-jobs --no-legend --plain --full --no-pager) || return 1
    for u in "${units[@]}"; do
        awk -v unit="$u" '$2 == unit { found=1 } END { exit found ? 1 : 0 }' <<<"$jobs" || return 1
    done
}
smoke_quiet
```

Capture two successful observations separated by five seconds and confirm no remaining processes in the
six units' cgroups. Check other Group A accounts against the inactive pre-run baseline. A failed stop,
missing unit, pending job, process, ambiguous result or unavailable host means shutdown is unverified:
notify the owner immediately, preserve output and do not declare success, clear failure state, or broaden
the stop. Only collect final ledger copies after verified quiescence.

For journal evidence use the bounded run interval and one exact unit filter per name:

```bash
filters=()
for u in "${units[@]}"; do filters+=(-u "$u"); done
journalctl --since "$START_UTC" --until "$STOP_UTC" --utc --no-pager "${filters[@]}"
```

Retain receipts, missed observations and failure states. Report operational coverage separately from
whether a natural buy and exit occurred. No host behavior, alert delivery or profitability is certified here.
