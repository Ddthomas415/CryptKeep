# BA-72: correcting a defect mid-window by restoring into a new immutable release root (design; Claude, 2026-11-16)

Goal: fix code during the 26-week test without losing ledger continuity, replay integrity or audit history, while
keeping "release = immutable source + its own state root" (deployment boundary 2026-11-04).

## Invariants to preserve
1. Ledger continuity: cash, holdings, open intents, pending exits and cooldown state carry over byte-for-byte.
2. Replay integrity: every decision record remains replayable (CAS objects present; `completed_prefix` chain intact);
   the new release's records carry a new `commit`/`code_sha256` identity and new session ids, so the code change is
   visible in the journal at the exact boundary.
3. Audit history: the old release's state root is never written again; the restore is a receipt-bearing copy.

## Procedure (each step produces a file in `docs/review_artifacts/release_restore_<old>_<new>_<date>/`)
| Step | Action | Evidence |
|---|---|---|
| 0 | Owner approves the fix (reviewed branch, Stream B verified) and the new release string `<new>` | approval line |
| 1 | `run_group_a_ctl.py stop <old>` (T2); verify 21 inactive; `systemctl disable <old>.target` | ctl output |
| 2 | Quiescent hashes of `<old>` state: every SQLite file (`PRAGMA integrity_check`, sha256), journals, CAS, status | `SHA256SUMS.old` |
| 3 | `acquire_bundle` (R10 acquisition core, accepted 2026-11-11) over the nine `<old>` account roots + support + alert-state → bundle + manifest | bundle hash |
| 4 | `restore_to_new` (R10 bundle core) into `/srv/cryptkeep/state/<new>/…` with the same account directory names; `verify_bundle`; compare `SHA256SUMS.new` of restored files to `.old` (identical for ledgers/journals/CAS; status files excluded) | diff = empty |
| 5 | Install `/srv/cryptkeep/releases/<new>` from the fixed source (hash manifest), render policy + units for `<new>` (same users, new paths), profiles copied unchanged (hash) | unit text, hashes |
| 6 | Market-rules provisioning for `<new>` (T1 service once) so the first loop sizes | refresh JSON |
| 7 | `systemctl start <new>.target`; first status within 1 min; first decision record shows `commit=<new sha>` and a new `session_id`; cash/holdings equal step 2 | status, first records |
| 8 | Replay check: `replay_runner_decisions.py` over the last `<old>` journal and the first `<new>` journal → 100%; the `completed_prefix` of the first `<new>` record equals the last `<old>` record's prefix (same candle history) | replay output |
| 9 | `<old>` state root set read-only (chmod/attr), never deleted; register the boundary in the run manifest (R6 "26-week manifest" gets a release-change row with both hashes) | manifest row |
| 10 | Independent review (Claude) of steps 2-8 receipts; owner sign-off | review record |

## Properties
- Downtime = steps 1-7 (minutes); the frozen criteria treat it as a recorded gap, not a MISSING week.
- Rollback of the rollback: start `<old>` again only after restoring its state from the step-3 bundle into a third
  root (never over the active ledger) — same procedure.
- Group B: identical, plus the selection artifact directory copied with hashes (producer identity will change with
  the source — the BA-51 record-only fix must be in place first or every slot halts after the restore).
- Dependencies: T2 (stop ctl), T1 (provisioning), R10 bundle/acquisition cores (accepted offline; need to run once
  on the server — this procedure is itself their first real exercise and can double as the "backup restored" proof).
- What this does not solve: a defect that corrupted ledger rows before it was found needs a separate correction
  record; this design moves state unchanged.
