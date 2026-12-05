# Stream A task ledger (assignment / start / completion / verification record). Claude, 2026-11-16T07:5xZ.

## Why Stream A has not moved (owner question 1) — SHOWN from the work log and PROJECT_STATE
- **Availability:** the owner idled Codex at 2026-11-15T00:39Z (PROJECT_STATE line 296) and on 2026-11-16T07:4xZ said
  "Codex will be on pause until further notice". Codex activity since the idle: two owner-requested items only
  (helper review/repair 12:34-14:16Z Nov 15; the scheduled tracker automation 02:03Z Nov 16).
- **Assignment:** no task card for T1-T5 has been assigned to Codex; they exist as register rows and specs. Under
  AGENTS.md "Authority and scope" a register row is not an assignment; the owner moves a card into the engineering
  queue ("For Codex when resumed" is a staging list, not the queue).
- **Authorization:** T1-T4 need no owner decision to start on an isolated branch (they touch no live path, no server,
  no credentials); T5 waits for the BA-59 route (digest row 6). Commit/merge/deploy stay gated.
So: availability (paused) and assignment (no card moved into the queue), not authorization.

## Ledger (UTC; blank = not happened; nothing here is inferred)
| Task | Card prepared | Branch created (local, empty) | Assigned to Codex | Started | Completed (self-check record) | Verified (Stream B) | State |
|---|---|---|---|---|---|---|---|
| T1 market-rules refresh | 2026-11-16 (`task_cards_t1_t4_20261116.md`) | `codex/t1-rules-refresh` @ a167d88c6 (work in temp worktree `/private/tmp/cryptkeep-t1-20261120`, uncommitted) | 2026-11-16T08:4xZ owner authorization | per Codex packet | 2026-11-20 self-check, READY_FOR_INDEPENDENT_REVIEW | **2026-11-21 RETURNED** (R1 per-account isolation / 2750 pre-check; R2 exit code): `docs/review_artifacts/t1_rules_refresh_20261120_independent_review/` | R1/R2 corrections ACCEPTED_WITH_RISK 2026-11-21 (re-review section of the same record); card/spec traceability in its "Task-card traceability" section: all six scope items SHOWN offline, open items are commissioning/smoke-run only; still uncommitted in /private/tmp + rereview packet |
| T2 stop ctl + failure notification | 2026-11-16 | `codex/t2-group-a-ctl-stop` @ a167d88c6 | 2026-11-16T08:4xZ (queued after T1) | 2026-11-21 09:44Z | 2026-11-21 16:44Z (offline self-check) | 2026-11-21 16:55Z (Claude, source only) | offline patch eed1aa82 (2026-11-21) source review ACCEPTED_WITH_RISK by Claude: `review_artifacts/t2_offline_closeout_20261121/claude_review/`; F1 durable stop-failure record is an owner decision before commissioning; not merged, not host-accepted |
| T3 publisher hardening + logging | 2026-11-16 | `codex/t3-publisher-hardening` @ a167d88c6 | 2026-11-16T08:4xZ (queued after T1) | 2026-11-21 (work log) | 2026-11-22T01:01:10Z offline self-check | — | ACCEPTED (source only) 2026-11-22 by Claude for fd91b017 + r1 0cc6b1f3 (R1 closed: failing fallback no longer blanks other markets; record claude_review/r1/); earlier RETURNED for R1; record `review_artifacts/t3_publisher_offline_20261121/claude_review/`; isolated packet docs/review_artifacts/t3_publisher_offline_20261121/ |
| T4 strict profile validation | 2026-11-16 | `codex/t4-strict-profile-load` @ a167d88c6 | 2026-11-16T08:4xZ (queued after T1) | 2026-11-22 UTC (task card in work log) | 2026-11-22T01:30:14Z | — | ACCEPTED (source only) 2026-11-22 by Claude for patch dcbc36c2; record docs/review_artifacts/t4_profile_offline_20261122/claude_review/; not merged, not host-accepted |
| T5 journal storage (BA-59 option C) | spec only; card after the owner's route | — | — | — | — | — | SPEC (owner) |
Rules: Codex fills "Started/Completed" with work-log timestamps; Claude fills "Verified" only with a receipt under
`docs/review_artifacts/<task>_<date>/INDEPENDENT_REVIEW.md` per `stream_b_review_checklist_20261116.md`.
