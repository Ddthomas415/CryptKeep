# R3 alert path audit (queue Q29; 2026-11-15T19:4xZ; read-only)

Read: `scripts/run_group_a_alert.py` (157 lines), `services/alerts/group_a_slack.py` (125), `group_a_delivery.py`
(246), `group_a_supervisor.py` 200-232. Prior records: session 18 (supervisor exit-on-fault, folded into BA-57);
pack row R3 (INCOMPLETE: no startup directive, no send tested); readiness route step 4; continuity decision 4 (second
recipient). Nothing run; no credential read (the path reads `/run/credentials/<unit>/slack-webhook`, which does not
exist on this Mac).

## What is sound (SHOWN by reading)
- Credential handling: webhook read from a systemd credential directory that must be a read-only mount, regular
  file, single link, non-writable mode, ≤ 421 bytes; the path alone is validated (`_webhook_path`); the worker
  subprocess runs with `env={}` and `-I`; nothing from the request or upstream response is logged.
- Send discipline: exactly one HTTPS POST per finding per cycle to a literal host, no redirects, acknowledgement only
  on a complete `ok` body; a timeout is treated as unconfirmed, never as delivered; no retry inside the adapter.
- Persist-then-send: findings are staged in SQLite under `BEGIN IMMEDIATE` before the send; an unconfirmed send leaves
  `pending=1` with `last_attempt_ms` bumped, so the next 30-second cycle retries the oldest pending finding; the
  acknowledgement row is re-read before commit (`DeliveryUnconfirmed` otherwise).
- Cadence: 30-second slots, 40-second worker budget, suppression mask so a repeated finding is not re-sent each cycle.

## Findings
| ID | Finding | Severity | Evidence |
|---|---|---|---|
| BA-61 | **One pending finding per cycle.** `_deliver_cycle` sends only the oldest pending finding (`LIMIT 1`) each 30 s cycle. With nine accounts raising findings in the same minute (e.g. publisher down → nine `quotes_stale`), the ninth alert is delivered ≥ 4 minutes after the first; with Slack unconfirmed, a backlog grows one retry per cycle. Spec R3 "each condition triggered once" is met; the commissioning F4/F5 expectation "alerted" is met late. | LOW | `group_a_delivery.py` 215-219 |
| BA-62 | **Single channel, single recipient, no dead-man for the alerter itself.** Slack webhook is the only channel (`send_group_a_slack` docstring: "no secondary channel"); an outage of Slack, of the webhook, or of the alert unit yields `group_a_alert_delivery_unconfirmed` on stderr and nothing else; R10 heartbeats (STOPPED) were the external liveness signal. Continuity decision 4 covers the recipient; this row covers the channel and the alerter's own liveness. | MEDIUM at commissioning (the alerter is the only observer of F1-F11 outcomes) | `group_a_slack.py` 45-50; supervisor 227-228 |
| BA-63 | **Supervisor exits on `fault`, `cursor_unavailable`, `cursor_capacity`** (`run_cadence` 223-226 returns 1) with R2 not built: same pattern as BA-57 (already noted in session 18). Listed here only so the R3 row of the pack carries it; no new severity. | — (BA-57) | supervisor 223-226 |
| BA-64 | **No test of a real send is possible offline, and the pack's R3 row requires "owner confirms, date and channel".** The worker's HTTP path (`_post`, `accepted_response`) has unit tests on synthetic responses (per session 18); the first real POST happens at commissioning. Recommend a one-off manual send on the server with a test payload before the 72 h run (route step 4 already says "one real alert received"). | INFO | pack row R3 |

## Recommendations (no code change proposed here)
1. BA-61: raise the per-cycle send cap to N findings with a per-cycle byte budget, or accept the delay and write it into
   the pack's F4/F5 expected-time column (≤ 5 min for nine accounts). Owner choice; Codex if changed.
2. BA-62: add an external liveness check that does not depend on the alerter: the cloud scheduled task that already
   checks the tracker can also fetch the watcher status file's age through the read-only route when the server exists
   (continuity item 2 extension); or resume R10 heartbeats. Owner decision; no secret involved.
3. Add BA-61/62/64 to the pack's R3 row "still to attach".
