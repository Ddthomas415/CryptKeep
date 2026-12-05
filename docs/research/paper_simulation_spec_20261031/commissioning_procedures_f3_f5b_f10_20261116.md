# Commissioning procedures F3, F5b, F10 as command checklists (Stream C, queue Q46; 2026-11-16T00:2xZ)

Server-side half of three pack tests, written so the operator (or Codex with server access) runs commands and records
outputs, instead of interpreting prose. Placeholders: `<rel>` = release string (8-40 lowercase alnum), `P` =
`cbp-group-a-<rel>`. Paths from `group_a_account_units.py` (`/srv/cryptkeep/state/<rel>/<account>`), status files from
`strategy_runner.py` 53-58 and `paper_runner.py` (`runtime/flags/strategy_runner.status.json`,
`runtime/flags/paper_engine.status.json` (paper_runner.py 28)). Prerequisites: T2 (ctl script), BA-71 decision, R2 installed. Nothing here
is to be run before the owner approves commissioning; it is the checklist for that day.

## F10 — one stop command stops everything within 1 minute (spec R2; BA-58, BA-70, BA-71)
| Step | Command (as the operator user with the polkit scope from T2) | Expected | Record |
|---|---|---|---|
| 1 | `systemctl --system list-units 'P-*' --no-legend \| wc -l` | 21 active units (+ 0 failure instances) | count |
| 2 | `date -u +%T.%N; ./.venv/bin/python -B scripts/run_group_a_ctl.py stop <rel>; date -u +%T.%N` | exit 0; per-unit lines all `inactive`; elapsed ≤ 60 s | both timestamps, output |
| 3 | `systemctl --system list-units 'P-*' --all --no-legend` | every unit `inactive (dead)`; none `failed`, none `activating` | listing |
| 4 | `for a in /srv/cryptkeep/state/<rel>/*/; do jq -r '.ts' $a/runtime/flags/strategy_runner.status.json; done` | no status timestamp newer than step 2's end time (no loop ran after the stop) | 9 timestamps |
| 5 | `sqlite3 -readonly /srv/cryptkeep/state/<rel>/<one account>/data/intent_queue.sqlite "select count(*) from intents where status in ('queued','claimed','submitted')"` | unchanged from before the stop (no intent created or advanced after it) | before/after counts |
| 6 | `systemctl is-enabled P.target` | `disabled` (BA-71): if `enabled`, the stop procedure must `systemctl disable P.target` and this test fails until T2 changes the target text | value |
| 7 | Dashboard "stop everything" with the units running again (restart target first: `systemctl start P.target`) | op.py `precedence` includes the Group A step; step 3 listing identical to above | op.py JSON, listing |
| 8 | Negative: `systemctl mask P-<one account>-paper.service` then stop | ctl script exits non-zero, names the unit, and a `stop_failed` finding reaches the alerter (T2 scope) | output, Slack receipt |
Pass: steps 2-6 and 7 green, 8 produces the alert. Fail: any unit still active at +60 s, or step 6 `enabled`.

## F3 — reboot: every account back within 5 minutes, state unchanged (R2); plus reboot-after-stop (BA-71)
| Step | Command | Expected | Record |
|---|---|---|---|
| 1 | `for a in …; do sha256sum $a/data/paper_trading.sqlite; done > /tmp/f3_before.txt` after `systemctl stop P.target` (quiescent copy) then `systemctl start P.target` and wait 2 loops | hashes captured | file |
| 2 | `sudo systemctl reboot` at T0 (record `date -u`) | — | T0 |
| 3 | after boot: `systemctl --system list-units 'P-*' --no-legend` within 5 min | 21 active; `journalctl -b -u 'P-*' --since "$T0"` shows one start per unit, no `failed` | listing, journal |
| 4 | `jq -r '.ts' …/strategy_runner.status.json` for all nine | all within 5 min of boot | timestamps |
| 5 | ledger continuity: `sqlite3 -readonly … "select cash_quote, quote_currency from state"` vs before; no new fill rows with ts between T0 and first status | unchanged | values |
| 6 | **Reboot after a stop (BA-71):** `systemctl stop P.target; sudo systemctl reboot`; after boot `systemctl --system list-units 'P-*' --no-legend` | **0 active units** | listing |
Pass: 3-5 green and 6 shows nothing running. Today's expectation for 6: FAIL if the target is enabled (register BA-71).

## F5b — publisher fault: survives or R2 restarts it within 1 minute; gap recorded and alerted (BA-57 corrected, BA-65)
| Step | Command | Expected | Record |
|---|---|---|---|
| 1 | `stat -c %Y /srv/cryptkeep/state/<rel>/support/publisher/runtime/snapshots/system_status.latest.json` every 2 s for 30 s | mtime advances every ~2 s | samples |
| 2 | Inject the I/O class (the only class that exits, O-191): `chattr +i …/runtime/snapshots` (or `chmod 500` as root) for 20 s, then revert | `journalctl -u P-publisher.service` shows `group_a_quote_publisher_failed`, then `Restart=on-failure` within 2-12 s; after revert, snapshot mtime advances again within one poll | journal lines with times |
| 3 | During step 2: `jq '.ticks \| length' …/system_status.latest.json` and one account's refusal reasons (`sqlite3 … intent/paper events`) | snapshot stale → accounts refuse BUYs `stale_quote` (R4); pending exits keep retrying (R12) | reasons |
| 4 | Watcher: cursor findings `quote_stale` for the affected accounts, then cleared | finding first_seen/clear times; Slack receipt (BA-61 delay ≤ 5 min) | receipts |
| 5 | **Flapping (BA-65):** keep the fault for > 5 restarts within 300 s (`StartLimitBurst=4`) | the publisher enters `failed`; `P-failed@P-publisher.service` runs; **the whole P.target stops** (`OnFailureJobMode=fail` + `PartOf`) — confirm this is the intended semantics (digest row 14); watcher `*_status_stale` for all nine after 10 min; alert received | listing, journal, Slack |
| 6 | HTTP class (expected NOT to exit): block `api.coinbase.com` with a host firewall rule for 60 s | publisher keeps running (`active`), `venues.coinbase.ok=false` in the snapshot, ticks empty → `missing_quote` refusals; no restart in the journal | journal, snapshot |
Pass: 2 restarts within a minute; 4 alert received; 5 matches the decided semantics; 6 no exit.

## F4 / F4b — network cut 10 min; slow venue (R4, R12, R3; BA-68) (added queue Q47)
| Step | Command | Expected | Record |
|---|---|---|---|
| 1 | Baseline: one account's loop cadence (`jq -r .ts …/strategy_runner.status.json` ×5 at 15 s) and the fetch-health file (`cat …/runtime/flags/group_a_candle_health.json`) | cadence 15 s; `streak` 0 | samples |
| 2 | T0: block outbound 443 to `api.coinbase.com` and `api.exchange.coinbase.com` on the host firewall (not the accounts' state) for 10 min | — | T0, rule text |
| 3 | During: fetch-health `streak` climbs each loop; after 10 failures the watcher raises `candle_fetch_failures`; publisher snapshot `venues.coinbase.ok=false`, ticks empty | runner keeps looping (BA-10 rule: skipped loops recorded with reason); BUYs refused `missing_quote`/`stale_quote`; any pending exit stays pending with retries (R12) | fetch-health file, refusal reasons, watcher finding |
| 4 | T0+10 min: remove the rule | within 2 polls the snapshot has ticks; next runner loop sizes normally; pending exits fill; `candle_fetch_failures` clears; alerts for raise and clear received | times, fill rows, Slack |
| F4b | Slow venue (BA-68): instead of a block, add 6 s latency to the same hosts (`tc qdisc … netem delay 6000ms` on the host, 2 min) | snapshot `ts_ms` lags > 5 s → all nine accounts `stale_quote`; after the delay is removed the snapshot recovers within one poll; watcher `quote_stale` ×9 raised and cleared; **with T3 applied** (timeout ≤ 1.5 s, batch fetch) the expected result changes to: snapshot marked stale explicitly, no 10 s hang | refusal reasons with timestamps; snapshot `ts_ms` series |
Pass: 3-4 as expected; F4b matches the pre- or post-T3 expectation stated at the time.

## F11 — market-rules cache expiry and refresh (blocker #1; T1)
| Step | Command | Expected | Record |
|---|---|---|---|
| 1 | Pick one flat account (no holding, no open intent). `sqlite3 -readonly …/data/execution.sqlite "select canonical_symbol, datetime(updated_ts,'unixepoch') from market_rules_cache"` | one row, fresh | value |
| 2 | Age it: with the account's paper runner stopped (`systemctl stop P-<acct>-paper.service`), `sqlite3 …/execution.sqlite "update market_rules_cache set updated_ts = updated_ts - 7*3600"`; restart the unit | — | before/after |
| 3 | Force a BUY signal path (commissioning test account with a seeded signal, as in F8) and read the refusal | `market_rules_stale_or_future` in the sizing evidence; no intent | reason |
| 4 | `systemctl start P-rules-refresh.service` (or wait for the timer) | refresh JSON `ok:true`, `updated_ts` now; `rules_refresh.json` `last_success_ts` set, `consecutive_failures 0` | outputs |
| 5 | Next loop with the signal | BUY sized; decision record `market_rules.age_s < 21600` | evidence |
| 6 | Inject one transport failure (block `api.coinbase.com` 443 for the next refresh) and run the service | exit non-zero or `ok:false`; **cache row unchanged** (T1 keep-valid); status `consecutive_failures 1`; no alert yet | row hash before/after |
| 7 | Second failure | watcher `RULES_REFRESH_FAILING`; Slack receipt | finding |
| 8 | Remove the block; run the service | success; counter 0; alert cleared | outputs |
Pass: 3 refuses, 5 sizes, 6 keeps the row, 7 alerts, 8 clears.
