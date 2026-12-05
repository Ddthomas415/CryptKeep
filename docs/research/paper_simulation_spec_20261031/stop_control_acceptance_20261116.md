# Consolidated stop-control acceptance test (owner request 2026-11-16; Claude). Covers all accounts and dependent services.

Status of each row today is in the last column: PASS/FAIL means executed offline on the renderer (2026-11-16,
`integration_test_drafts_20261115/run_output_stop_controls_20261116.txt`); NOT RUN means server/commissioning;
NO ROSTER means Group B. Nothing on the server was enabled or disabled; all offline checks run on rendered text.

## A. Offline (runs on any checkout; pass criteria are exact)
| # | Check | Pass criterion | Today |
|---|---|---|---|
| A1 | Every Group A service has `PartOf=<target>`, `OnFailure=<its failure instance>`, `OnFailureJobMode=fail`, `KillMode=control-group`, `SendSIGKILL=yes` | all 21 | PASS |
| A2 | `stop_argv` = `systemctl --system stop -- <target> <21 services> <21 failure instances>` and nothing else | exact set | PASS |
| A3 | Restart policy bounded (`Restart=on-failure`, burst 4 / 300 s, backoff 2-12 s) | present | PASS |
| A4 | Worst-case stop budget `JobTimeoutSec + TimeoutStopSec ≤ 60 s` (spec R2) | ≤ 60 | **FAIL (70 s; BA-70; T2)** |
| A5 | Target has no `[Install]` section, or the ctl stop disables it (no automatic restart after a deliberate stop) | one of the two | **FAIL (BA-71; T2)** |
| A6 | A reviewed entrypoint executes `stop_argv` verbatim and reports per unit (`scripts/run_group_a_ctl.py`) | test `test_t2_stop_everything_step_uses_rendered_stop_argv` | **FAIL (missing; T2)** |
| A7 | Dashboard `op.py _stop_everything` includes the Group A step in `precedence` | test BA-58 draft | **FAIL (BA-58; T2)** |
| A8 | Support-unit failure semantics match the owner's decision (digest row 14): exempt → support `OnFailure` non-propagating; whole-target → as composed | `test_a8_support_unit_failure_semantics[exempt|whole_target]` (written 2026-11-16; today: whole_target PASS, exempt FAIL) | DECISION PENDING (BA-65); test ready for either |
| A9 | Group B: a policy/roster exists with its own target, services, failure instances and `stop_argv`; A1-A7 repeated for it | `test_a9_group_b_roster_exists_with_its_own_target_and_stop_argv` (FAIL: no renderer) | **NO ROSTER (BA-66; T8)** |
| A10 | A failed stop produces a `stop_failed` finding (alert path) and non-zero exit | test in T2 | **FAIL (missing; T2)** |
| A11 | Legacy kill switch / system guard / watchdog are not part of the Group A stop path and are not enabled in the release roster | grep: no imports (done); roster excludes them | PASS (by reading, Q55) |
| A12 | Soft stop: `safety.read_only_mode: true` in an account profile refuses orders without stopping the unit (BA-04 fence) | existing BA-04 tests | PASS (unit level) |

## B. Server (commissioning day; procedures in `commissioning_procedures_f3_f5b_f10_20261116.md`)
| # | Check | Pass criterion | Today |
|---|---|---|---|
| B1 | F10: ctl stop → 21 units inactive within 60 s; no status/intent activity after the stop; `is-enabled` = disabled | all | NOT RUN |
| B2 | F10 via dashboard: same result through `op.py` | same | NOT RUN |
| B3 | F10 negative: one masked unit → ctl exit non-zero, alert received | both | NOT RUN |
| B4 | F10c: soft stop on one account → refusals, journals continue, finding raised; revert resumes | all | NOT RUN |
| B5 | F3: reboot → 21 units back ≤ 5 min, ledgers unchanged; **reboot after a stop → 0 units** | both | NOT RUN (second half expected FAIL until A5) |
| B6 | F5b: publisher I/O fault → restart ≤ 1 min; HTTP block → no exit; flapping burst → behaviour per A8 decision; alerts received | all | NOT RUN |
| B7 | F12: watcher stopped 6 min → dead-man page received (BA-62 heartbeat, T9) | page | NOT RUN (T9 not built) |
| B8 | Group B: B1-B7 on one Group B slot | all | NO ROSTER |
Acceptance: all A rows PASS (A8/A9 after their decisions) and B1-B7 PASS on the commissioning release; Group B rows
when Group B is approved. Owner sign-off recorded with the receipt folder and UTC time.
