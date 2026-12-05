# Single-operator continuity runbook (the former research AI, 2026-11-15; backlog item 27, queue Q3). Owner decisions marked [DECIDE].

**Prior record (added 2026-11-16, O-193):** `docs/SINGLE_OPERATOR_CONTINUITY.md` (2026-07-03, "written, not drilled") already sets the absence principles (one day / one week / one month), the emergency-delegate may/may-not lists, access minimums and three open proofs (backup restore rehearsal, stopped-campaign recovery rehearsal, dead-man alert test). This 2026-11-15 runbook does not replace it: it adds the concrete November inventory (which schedulers, automations, status files and alerts exist today), the six decisions and section E's recommendations. The delegate rules and access minimums there still apply; its three open proofs map to R10 (restore), F3/F10 (recovery) and BA-62/F12 (dead-man).

Purpose: what keeps running, what stops, what alerts fire and what a second person would need if the owner is
unreachable for 1, 7 or 30 days. Facts are SHOWN from the scheduled-task definitions, the automation file, the status
files and the receipts read on 2026-11-15; nothing here changes any process. Gaps are listed, not solved.

## A. What runs today, and on what it depends
| Process | Where | Trigger | Needs from the operator | Stops/degrades after | Alerts? |
|---|---|---|---|---|---|
| Tracker v2 (frozen BTC+ETH forward test) | Existing Lead AI app automation on the Mac, Sunday 20:47 NY | That app open, Mac awake, linked thread reachable | Mac/app up weekly; manual fallback within 24 h | 1 missed Sunday = window INVALID per criteria section 6 | The automation notifies the owner's thread on run; the Monday 12:31Z status reports the lag; no missed-run alarm (only the one-off 2026-11-16 check) |
| Tracker v1 (older paper test) | Claude scheduled task, Monday 00:47Z, runs on the Mac via the connected folder | Mac on, desktop app linked | none | silent on failure except the task's own report | task push/email |
| Weekly status (POP) and research scout | Claude scheduled tasks, Monday 12:31Z / 11:43Z, Mac | Mac on, app linked | none | they report "unreachable" and stop | push (+email for scout) |
| CMC daily log | Claude scheduled task, 13:52Z daily, Mac | Mac on, app linked | none | missing days break the fixed-window analysis (Nov 10/11 already missing) | notifies only on failure |
| Market-context collector | native process on the Mac (PID 51426), 300 s loop | Mac on; restart by hand after a reboot (no launchd job) | restart approval after any outage | data gap from the first missed cycle; nothing restarts it | none (dashboard status only) |
| Paper strategy evidence collector | Mac, status idle since 2026-10-29 | - | not running | - | none |
| Simulation (Group A/B) | not running | - | - | - | R3 designed, not deployed |
| Server (Hetzner) | reachable; nothing of ours running | - | - | - | - |

## B. Timeline without the operator
- Day 1: nothing changes if the Mac stays awake and the apps open. If the Mac sleeps: every Mac-hosted task
  reports "unreachable" (Claude tasks) or silently skips (tracker v2 automation, collector).
- Day 7: the tracker misses a Sunday unless the Mac/app are up: the forward-test window is INVALID (section 6; the
  fallback needs a person). The collector has a week-long gap. The status and scout tasks have reported failure once.
- Day 30: four tracker weeks missing; the window is dead and must be re-registered by the owner. The collector gap is
  a month. No simulation impact (not running). If the simulation were running on the server: no human receives R3
  alerts unless the webhook channel reaches a second person; R10 heartbeats (when they exist) notify the owner only.

## C. Who else could act, and with what
Today nobody but the owner has: the Mac login, the Lead AI's and Claude's app sessions, the GitHub login, the server SSH
key (`cryptkeep@100.86.128.9` over Tailscale), the Coinbase account, and the alert webhook. Credentials live in the
Mac keychain, `.env*` files and `/run/credentials` on the server (names only; values never in the repo). A second
person would need, at minimum: Mac access or a second machine with the repo and `.venv` to run the tracker fallback by
hand; the server key to read status files; nothing else is needed to keep the research running.

## D. Gaps and owner decisions
1. [DECIDE] The tracker's only scheduler is an app automation on a laptop. Options: (a) accept and keep the Mac/app
   up on Sundays; (b) move the weekly run to launchd on the Mac (survives app closure, not sleep/shutdown); (c) move it
   to a server cron/timer once the server is provisioned (survives everything but the server). (b) or (c) is a
   scheduling change: task card, proof on a dry run, then pause the existing tracker v2 automation (no duplicate job).
2. [DECIDE] Missed-run alarm for the tracker ("create the check", open since 11-13): a standing weekly check at
   Monday 21:00Z like the one-off created for 2026-11-16. One task, read-only.
3. [DECIDE] The collector has no supervisor; a reboot ends it. Options: launchd KeepAlive on the Mac, or accept gaps.
4. [DECIDE] Second recipient for alerts (R3 webhook, scheduled-task notifications): a second email/phone, or accept
   single-recipient.
5. [DECIDE] Emergency access: whether anyone else should hold a sealed copy of the server key and Mac access; how
   the owner's absence would be known (no dead-man for the operator exists).
6. [DECIDE] Documented "pause everything" procedure for a planned absence: pause the existing tracker v2 automation, note the
   missed weeks as planned, stop the collector cleanly (`--stop`), and a dated note in the work log; versus letting
   things run.
7. No decision needed: the simulation, once commissioned, is designed to run unattended (R2 restarts, R3 alerts, R10
   heartbeats/backups); those are the operational safeguards, and they are exactly the items not yet built.

## E. Minimal procedures a second person could follow (read-only unless stated)
- Check the tracker ran: `ls -la docs/research/paper_btc_eth_trend_v2_20261012/state/` and
  `python3 -I docs/research/btc_eth_forward_experiment_20261112/classify_weeks.py <state> 2026-11-16T00:00:00Z`.
- Run the tracker fallback (one invocation, before Monday 19:00 NY): the command in the automation file / README.
- Check the collector: `python3 scripts/data/run_crypto_edge_collector_loop.py --status`; stop cleanly with `--stop`.
- Check scheduled tasks: the Claude app's scheduled-task list (six tasks listed in the work log 2026-11-14T13:44Z).
Nothing above places orders or touches live settings; the kill switch on the server is armed by default (CP-07).

## E. Recommendations for the six decisions (the former research AI, 2026-11-15, queue Q19; owner decides)
Each recommendation names the cheapest option that removes a single point of failure the frozen criteria care about
(section 6: a MISSING week invalidates the first window). Already-considered: all six were listed in D on 11-15 with
options; nothing here widens scope.
| # | Recommend | Why | Cost / what it needs |
|---|---|---|---|
| 1 | **(b) launchd on the Mac now; (c) server timer after provisioning; then pause the app automation** | The Nov 1 and Nov 8 runs were missed by the app-only scheduler; the first included decision (Nov 15) is inside the frozen window, where one MISSING week invalidates it. launchd needs only the Mac on; it does not need the existing Lead AI app to be open. | One task card: a `LaunchAgent` plist calling the fallback command with the same `--state`/`--start`; dry run against a copy of the state dir; pause automation only after one proven launchd run. Approval: scheduling change. |
| 2 | **Create the standing Monday 21:00Z missed-run check** | The one-off for 2026-11-16 covers one week; 25 more remain. Read-only; the check compares the state's latest decision day to the expected Sunday and reports. | One scheduled task (cloud), prompt = the one-off's prompt made recurring. Approval: scheduled-task creation (owner). |
| 3 | **Accept gaps for the collector until the server exists; then a systemd unit there** | The collector feeds research (ES/crypto-edge), not the frozen test; a reboot gap costs data, not validity. launchd KeepAlive on the Mac would add a second always-on process to a laptop. | None now; a unit in the server roster later. |
| 4 | **Add a second recipient (SMS or a second mailbox you check from a phone) for R3 and scheduled-task notifications** | Every alert path today ends at one address; if that mailbox is unavailable the R3 design has no observer. | Owner-side setting; no code. |
| 5 | **Sealed-copy of server access held by one named person, plus a written "if you don't hear from me by <date>" instruction** | No dead-man exists; the test is 26 weeks. The copy need not be used to be useful. | Owner-only; nothing in the repo (do not commit the key). The runbook section C already lists what the person would need to know. |
| 6 | **Adopt the documented pause procedure, with one change: never pause the tracker** | A planned absence should not create MISSING weeks; the tracker (after #1) runs without the owner. Pause only the collector and any manual campaigns. | Add the procedure to section C; one work-log note per absence. |
Decisions 1 and 2 are the ones with a deadline: before Sunday 2026-11-22's run.
