# Six-step readiness route reconciled against the commissioning pack (queue Q15/Q20, 2026-11-15T19:34Z)

Sources: `README.md` section 5 (route, steps 0-6); `commissioning_pack_20261114.md` sections 0-3 (step-1 table,
F1-F11, step 3); spec v2 section 9; audit rows BA-40..59; receipts named per row. Status words: NOT BUILT / BUILT,
UNTESTED / SOURCE ACCEPTED (synthetic) / NOT RUN (operations). Every claim here is a reading of those files; nothing
was executed.

## 1. Step-by-step
| Route step | Pack step / tests it must satisfy | Missing implementation | Missing tests | Incomplete evidence | Hidden dependencies | Conflicts | Could it prevent a successful 72 h run? |
|---|---|---|---|---|---|---|---|
| 0 Owner gate (R10, profiles, provisioning, smoke run) | Pack section 0 (five decisions) | — | — | Decisions undated | Profile approval also unlocks the cash sizer, Group B and the currency fix (all default-off) | None | Yes: nothing starts |
| 1 Refresh cadence | Step-1 row "market-rules cache provisioning"; **F11** (added today) | Timer+service, status file, watcher check, `fetch_and_cache` paper no-overwrite (spec `market_rules_refresh_spec_20261115`) | Spec tests (a)-(g); draft (d) exists and fails | None yet | Service user vs per-account DB ownership (spec section 4); Group B symbol source | Pack row says "a market-data run"; the spec needs an approved recurring run, which the 11-15 directive still forbids without approval | Yes: every BUY refuses from hour 7 |
| 2 Release package + `/srv` layout + one profile | Step-1 rows R2 (INCOMPLETE), BA-44/0067; F2 under ProtectSystem | `/srv/cryptkeep/releases/<release>` with `.venv`; `cbp-ga-*` users; `/run/credentials` mount for R3; root-owned watcher cursor dir | 0067 under ProtectSystem (needs systemd); unit-graph verification ("a drop-in is not proof of what a base unit executes", policy docstring) | Preflight 11-14 sampled versions only; no layout on the host | `render_group_a_account_units` emits fragments without ExecStart: a compositor step is still implied, not written (`group_a_unit_composition_20261111`, v3) | Account units reference `runtime/config/user.yaml` read-only, while the dashboard save rewrites user.yaml (BA-55, F9) | Yes |
| 3 24 h single-account smoke run | Pack step 2 preconditions (version frozen, nine accounts) are stronger than the route's one account: the smoke run is **not in the pack** | Measurement task for BA-59 (bytes/record, df); R6 manifest 26-week size | None formal | — | Publisher must run first (BA-57 exit-on-error with no R2 yet: a single transient error ends the smoke run's quote source) | The pack freezes the version before step 2; the smoke run will surface fixes (refresh, BA-57) that change the version → one more freeze | Indirectly: skipping it means the 72 h run is the first execution ever |
| 4 R2 built + R3 deployed | Step-1 rows R2, R3; F1, F3, F5, F5b, F10 | R2: unit composition v3 accepted offline, no installer, no stop roster proven; publisher/watcher exit-on-fault (BA-57); `_stop_everything` lacks Group A (BA-58, draft test fails). R3: `run_group_a_alert.py watch` named, no startup directive, no send tested | kill -9 each process kind; reboot; crash-loop stop; second copy refused; stop-all in 1 min; one real alert received | None of R2/R3 has an operations receipt | R3 needs a webhook credential mount (owner, credentials policy); F10 needs both the R2 one-stop and the dashboard stop | Spec R2 "one stop command stops everything in 1 minute" vs dashboard `_stop_everything` not reaching accounts (BA-58): two stop paths with different rosters | Yes: F1/F3/F5/F10 cannot pass |
| 5 Nine accounts, 72 h, F1-F11, independent review | Pack steps 2-3 | R10 (STOPPED) heartbeats/backups: F7 and "backup restored" need it; disk per BA-59 | F4 network cut, F6 duplicate, F7 disk-full, F8 R12 blockers: synthetic equivalents accepted; operations versions NOT RUN | R6 manifest size line; version hashes in the pack | Disk capacity (BA-59): the criterion "26-week projection under 60%" fails on the design numbers before day 1; Group B needs BA-51 record fix + BA-54 end-to-end test | Pack says R10 "per the spec" while owner STOPPED R10 on 11-12: either R10 resumes or the pack's F7/backup rows are waived in writing | Yes |
| 6 Start approval, official window, weekly classification | Spec section 9 last line; criteria v3.3 section 6 (frozen BTC+ETH test is separate) | — | `classify_weeks.py` repaired by Codex (tests added); not yet run on a real week | Baseline freeze for the BTC+ETH test tomorrow (Q10) | Tracker scheduler (continuity #1) | None | No (administrative) |

## 2. Hidden dependencies not previously listed as blockers
1. **Two stop rosters** (R2 target vs dashboard `_stop_everything`): F10 tests both; today neither reaches the accounts.
2. **Version freeze timing**: the pack freezes before step 2, the smoke run will change source; plan two freezes or
   freeze after the smoke run (owner decision, add to pack section 0).
3. **Credential mount for R3** is the only credential the simulation needs; it is also the only step that touches
   the owner's credential policy.
4. **Refresh service identity** (which user may write each account's `execution.sqlite`): decides between one timer and
   nine instances before any unit is written.
5. **Disk** (BA-59) must be decided before step 5, and measured in step 3.
6. **Profile approval is a bundle** (list and proofs: `profile_activation_bundle_20261116.md`, 2026-11-16): it activates five default-off increments at once (cash sizing, Group B, currency,
   outcomes path, exit variants flag off); the pack should list them so the 72 h run is not the first time they run together
   (ED-002's sixteen-account integration covers the runner side only).

## 3. Conflicting specifications (to resolve in writing)
- Pack row "market-rules provisioning = a market-data run" vs owner directive (no market-data runs without approval):
  approve the recurring refresh explicitly in section 0.
- R10 STOPPED vs pack F7/backup-restored: resume or waive.
- Spec R2 one-stop vs BA-58: pick the R2 target as the single authority and make the dashboard call it.
- Pack step 2 "nine accounts" vs route step 3 "one account smoke run": add the smoke run to the pack as step 1b.

## 4. What is complete enough today
R1, R4, R5, R6/R9, R7, R8, R12, BA-44/0067, Eng 1: source accepted on synthetic suites with receipts; integration tests
for the runner (ED-002, 16 accounts) exist. Nothing has an operations result.
