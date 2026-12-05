# Legacy `docs/LAUNCH_CHECKLIST.md` vs the simulation commissioning pack (Stream C, queue Q57; 2026-11-16T00:3xZ)

The launch checklist (216 lines; sections 1-6) is the **live-money** gate: environment, configuration, seven drills
(kill switch, restart, stale data, reconciliation drift, WebSocket reconnect, rollback, full-state backup/restore), a
paper-trading gate (4.1-4.8), first live notional cap, sign-off. The commissioning pack is the **paper simulation's**
72 h gate. Reading both for contradictions and overlaps:

| Launch checklist item | Pack counterpart | Relation |
|---|---|---|
| 3.1 kill-switch drill: dashboard halt → no orders, system guard HALTED within 2 ticks | F10 / F10c | **Different planes.** 3.1 tests the legacy plane (system guard + kill switch), which no Group A process reads (Q55). For the simulation the equivalent is F10 (R2 target stop) and F10c (profile `read_only_mode`). Not a contradiction, but 3.1 must not be cited as evidence that Group A can be stopped. |
| 3.2 restart drill (`kill -9` the live executor) | F1/F2 | same intent; pack is per process kind (R2) |
| 3.3 stale data drill | F4/F4b/F5 | same intent; pack adds the publisher and the 5 s snapshot budget |
| 3.4 reconciliation drift | F2, R8 5-minute reconciliation | same |
| 3.5 WebSocket reconnect | none | n/a: Group A uses the REST publisher, no WS surface (`ws_*` deferred, hygiene 4) |
| 3.6 rollback drill | none in the pack | **gap for the simulation:** the pack freezes a version but has no "roll back to the previous release" step. Add F13: stop target, switch `/srv/cryptkeep/releases/<rel>` symlink or unit release string to the previous release, start, state unchanged (R2 state dirs are per release → a rollback needs a state copy or the same state dir; decide). LOW until two releases exist. |
| 3.7 full-state backup/restore | pack "backup restored" (R10) | same; R10 STOPPED |
| 4.1 ≥ 7 days continuous paper | 72 h commissioning + 26-week window | the simulation exceeds it |
| 4.2 fill rate ≥ 80% of expected signals | none | **not applicable as written** (sized BUYs refuse by design on stale rules/quotes); the simulation's measure is R6 replay + refusal reasons. Note so nobody applies 4.2 to the simulation. |
| 4.3 / 4.4 reconciliation exceptions / duplicate fills | F2, F6 | same |
| 4.5 PnL "not deeply negative" | R7 frozen evaluation rules | the pack's criterion is the frozen rules, not this wording |
| 4.6-4.8 build-plan tasks, evidence-write failure status (BA-28!), execution-cost packet | pack excludes; live gate only | 4.7 is BA-28/patch 0076 (live path), already in the register as a live item |
| Section 5 first live notional cap; Section 6 sign-off | none | live only; untouched |

Conclusions: no contradiction; one pack gap (rollback, proposed F13, LOW); one caution (3.1 is not Group A evidence);
one non-applicability note (4.2). The launch checklist stays the live gate and is not modified.

## F13 rollback: how state relates to releases (queue Q58; 2026-11-16T00:3xZ; read-only)
SHOWN: every state path is release-specific — `/srv/cryptkeep/state/<release>/<account>` (`group_a_account_units.py`
58), `…/state/<release>/support/publisher` (`group_a_quote_routing.py` 22), `…/alert-state/<release>`
(`group_a_alert_units.py` 9); the deployment boundary (`group_a_release_candidate_20261104/DEPLOYMENT_BOUNDARY.md`
"Mutable state": "new release-specific root … do not point it at an existing operating state root"; "Stop And
Rollback": stop candidate-owned units only, preserve databases, "do not restore older state over an active ledger";
"No … operational rollback has been verified by this plan").
Consequence: a **code** rollback inside the 26-week window is not a unit-pointer switch — the previous release owns a
different state root, so starting it would resume a stale ledger (a second, divergent history), which the boundary
forbids. The only consistent rollback shapes are: (a) a new release string whose source is the previous code and whose
state root is a verified copy of the current release's state taken while stopped (bundle `restore_to_new` from R10's
core); or (b) in-place repair on the same release string (hot-fix source under the same `/srv/cryptkeep/releases/<rel>`
path, units restarted, state untouched) — which the boundary's hash checks must then re-record. (a) keeps the R6
journal lineage explicit (new session ids, `commit` identity changes in every record); (b) is faster but breaks the
"release = immutable source" rule. F13 should therefore read: "stop target; `restore_to_new` the stopped state into
`state/<new-release>`; start `<new-release>` on the previous source; verify ledger hashes equal the stopped copy and
decision journals continue with new session ids." It depends on the R10 bundle core (offline-accepted) and on T2.
Severity stays LOW now; it becomes MEDIUM the first time a code fix is needed mid-window (BA-57/T3 makes that
likely). Register row added as BA-72 (IDENTIFIED; owner decides (a) or (b) when the first release exists).
