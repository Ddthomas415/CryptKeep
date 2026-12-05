# Watcher condition coverage vs spec R3 and the pack's F-tests (queue Q31; 2026-11-15T19:5xZ; read-only)

Read: `services/alerts/group_a_watch.py` 44-60 (rules), spec README 133-139 (R3's eleven conditions), pack F1-F11.

## R3's eleven conditions → watcher rules
| Spec condition | Rule code | Present |
|---|---|---|
| status older than 10 min | `strategy_status_stale`, `paper_status_stale` (> 600 s) | yes (two rules) |
| kill_cooldown | `kill_cooldown` | yes |
| 10 failed candle fetches in a row | `candle_fetch_failures` (count 10) | yes |
| 5 HTTP 429 in 10 min | `http_429_burst` (count 5) | yes |
| quote snapshot stale | `quote_stale` (`quote_fresh` false) | yes |
| order refused / expires | `order_refused`, `order_expired` (also queue events) | yes |
| exit delayed > 2 min | `exit_delayed` (> 120 s) | yes |
| order at submitting > 1 min | `submitting_delayed` (> 60 s) | yes |
| disk > 80% | `disk_high` | yes |
| memory > 85% | `memory_high` | yes |
| backup fails | `backup_failed` | yes |
All eleven are present (confirms session 18). Thresholds match the spec text.

## What the watcher cannot see (gaps against the pack's tests and today's findings)
| Situation | Seen by a rule? | Consequence | Note |
|---|---|---|---|
| Market-rules cache expired / refresh failing (blocker #1) | **no** | sized BUYs refuse silently for the rest of the window; only `order_refused` fires if an intent reaches the queue, and the sizer refuses before an intent exists | refresh spec adds `RULES_REFRESH_STALE/FAILING` (status-file rule); must be added to `_ACCOUNT_RULES` or a new support rule set |
| Publisher process down (F5) | indirectly: `quote_stale` on every account after the freshness window | nine identical findings, one per cycle (BA-61) | a support-unit rule (`publisher_status_age_sec`) would be one finding |
| Watcher itself down or Slack unreachable (BA-62) | no (by construction) | silent | external liveness check |
| Disk projection (BA-59) | `disk_high` at 80% only | fires weeks before the 26-week end, not before commissioning | the pack's criterion, not a watcher rule |
| Decision journal not written / replay mismatch (R6) | no | undetected until the weekly replay ritual | weekly ritual (Q27) is the control |
| Group B rotation refused (`same_week_replacement_refused`, BA-51 producer mismatch) | only if it surfaces as `order_refused` | a halted Group B slot looks like "no signal" | add a `selection_refused` code from the slot state |
| Paper runner alive but engine ledger not fresh / wrong currency (BA-60) | no | first-start misconfiguration invisible | provisioning check (pack step 1 row) |

## Recommendation (for the R3 task card; no code here)
Add three status-file rules — `rules_refresh_stale` (> 4 h), `publisher_status_stale` (> 120 s), `selection_refused`
(Group B slot state reason not `current_ranking` for > 1 h) — and keep the eleven as frozen. Each is a one-line rule
tuple plus a status-file field the producing process must write; the refresh and publisher fields are in the refresh
spec and `system_status_publisher` respectively; the Group B field needs a small writer in the runner's slot path.
