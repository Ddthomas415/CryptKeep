# Claude's continuous work queue (owner direction 2026-11-15T18:50Z). Updated as tasks move.

Legend: SAFE = execute independently now; REVIEW = Claude can do, result needs independent review before use;
OWNER = needs the owner's approval or decision; CODEX = implementation/server work; SERVER = needs server access;
EXT = blocked externally. Status: queued / in progress / done (self-checked) / verified.

| # | Task | Class | Status | Output |
|---|---|---|---|---|
| Q1 | Collector storage investigation | SAFE | done (self-checked) | `docs/research/collector_storage_20261115/` |
| Q2 | Simulation readiness audit (with Q15 hidden dependencies) | SAFE | done (self-checked) | `docs/research/simulation_readiness_20261115/README.md` |
| Q3 | Continuity runbook (backlog 27) | SAFE (doc) | done (self-checked); 6 owner decisions | `docs/runbooks/continuity_20261115.md` |
| Q4 | Quote-guard defaults (backlog 29): spec + isolated tests | REVIEW | done (self-checked); 6 fail-before cases shown | `docs/research/eng_quote_guard_spec_20261115/` |
| Q5 | BA-28 / patch 0076 assessment | REVIEW | done (self-checked); 0076 applies cleanly to HEAD (check only) | `docs/research/ba28_0076_assessment_20261115/` |
| Q6 | ES campaign (backlog 1-2) decision brief | SAFE | done (self-checked); 3 options for the owner | `docs/research/es_campaign_decision_brief_20261115.md` |
| Q7 | Credential rotation (OV-01) checklist | SAFE (doc) | done; NEW RISK: .env.docker still tracked | `docs/runbooks/credential_rotation_checklist_20261115.md` |
| Q8 | Store retention policy (hygiene 23) | SAFE | done; NEW BA-59 (journal 57 GiB vs 33 GB free) | same folder as Q1 |
| Q9 | Integration test drafts (blocker #1, BA-57, BA-58; BA-54 design) | REVIEW | done; 3 fail-before on HEAD | `docs/research/integration_test_drafts_20261115/` |
| Q10 | Monday: verify Nov 15 decision, freeze start-A baseline (repaired helpers), first weekly classification | SAFE | waiting for tonight's run | experiment folder |
| Q11 | Commit groups (prepared) | OWNER | waiting | `commit_plan_20261115` |
| Q12 | Apply BA-51 fix; implement item 9 / item 3; exit-stack study; pytest here | OWNER | waiting | specs ready |
| Q13 | R2 build, R3 deploy, provisioning run, profiles install, commissioning | CODEX + SERVER + OWNER | blocked on R10 and approvals | commissioning pack |
| Q14 | Codex independent verification of BA-40..BA-58 and of Claude's specs | CODEX | waiting | |
| Q15 | Hidden-dependency review | SAFE | done in Q2 section 2 | |
| Q16 | Repository security audit (owner 2026-11-15; .env.docker priority) | SAFE | done; SEC-01..07; no real credential exposed |
| Q17 | Market-rules refresh implementation spec for Codex | SAFE | done |
| Q18 | BA-59 alternatives comparison with measurements | SAFE | done; C=24.6 GiB, C+B=9.5 GiB measured |
| Q19 | Continuity runbook: recommendations for the six [DECIDE] items | SAFE | done (section E) |
| Q20 | Q15 reconciliation: six-step route vs commissioning pack | SAFE | done; F11 added; O-190 |
| Q21 | Legacy backlog sweep for further SAFE items | SAFE | done; Q22-Q27 added |
| Q22 | CI-ignored tests audit (hygiene 22) | SAFE | done; close item; 2 env-gated modules; `|| true` steps LOW |
| Q23 | Sample-mode provenance assessment (active 21, patches 0032-0034) | SAFE | done; not a simulation dependency |
| Q24a | BA-54 proper end-to-end Group B design (owner 11-15) | SAFE | done |
| Q24 | Kill-between coverage (substrate 4) | REVIEW | done; live DONE; paper D1-D3 for Codex |
| Q25 | Config-load broad-handler inventory (substrate 2) | SAFE | done; BA-60 LOW |
| Q26 | CORE.md currency check (hygiene 17) | SAFE | done; 6 unlisted packages, 4 on the critical path |
| Q27 | Loss-replay ritual design (hygiene 24) | SAFE | done; weekly replay step for the simulation |
| Q28 | Pack step-1 profile-validation row (BA-60) | SAFE | done |
| Q29 | R3 alert path audit | SAFE | done; BA-61 LOW, BA-62 MEDIUM, BA-64 INFO |
| Q30 | R2 stop roster check | SAFE | done; roster complete for Group A; no ctl script; BA-65, BA-66 |
| Q31 | Watcher condition coverage | SAFE | done; 11/11 present; 7 blind spots; 3 rules proposed |
| Q32 | PROJECT_STATE item 2 status paragraph | SAFE | done |
| Q33 | Publisher freshness/fault/log check | SAFE | done; O-191 (BA-57 → LOW), BA-67, BA-68 |
| Q34 | Watcher fault path | SAFE | done; exits only on own cursor I/O or clock/roster faults |
| Q35 | Owner decision digest (13 rows, defaults, unblocks) | SAFE | done |
| Q36 | No-overwrite-on-failure: exact lines + test seams | SAFE | done |
| Q37 | Pack: F4b, BA-61 expectation on F5, step 1b smoke run (proposed) | SAFE | done |
| Q38 | Group B roster outline (BA-66) | SAFE | done; publisher must batch-fetch 25 markets |
| Q39 | Entrypoint startup under env -i | SAFE | done; env-only confirmed; BA-69 LOW |
| Q40 | R10 resume requirements | SAFE | done; 4 accepted pieces, 5 gaps, 5-step sequence |
| Q41 | Tracker fallback rehearsal | SAFE | done within limits: compiles, --help OK; a real dry run fetches Coinbase candles (market-data run) → not executed without approval |
| Q42 | Fetch-path error vocabulary for the refresh spec | SAFE | done; keep-valid applies to transport exceptions only |
| Q43 | Remediation register BA-51..69 + T1-T5 + stop-controls table (owner 2026-11-15 directive) | SAFE | done |
| Q44 | T1-T5 verification drafts (7 tests, all FAIL on HEAD) | REVIEW | done |
| Q45 | Stop-controls unit-graph tests (5 tests: 3 PASS, 2 FAIL → BA-70, BA-71) | REVIEW | done |
| Q46 | F3/F5b/F10 command checklists | SAFE | done |
| Q47 | F4/F4b/F11 command checklists | SAFE | done |
| Q48 | Stream B review checklist for T1-T5 | SAFE | done |
| Q49 | BA-62 liveness design (A dead-man heartbeat + C WatchdogSec; cloud route impossible) | SAFE | done; digest row 16 |
| Q50 | BA-65 decision brief (recommend: support units exempt) | SAFE | done |
| Q51 | Profile activation bundle (4 increments on, 4 confirmed absent) | SAFE | done |
| Q52 | Smoke-run evidence template (10 files, verification per file) | SAFE | done |
| Q53 | RUNBOOKS.md index reconciled; O-193 (July continuity/retention docs not cited) | SAFE | done |
| Q54 | Prior-record check of the 11-15 documents: SEC-02 hash-lock part already deferred by SUPPLY_CHAIN_RELEASE_POLICY (now ACCEPTED-RISK for paper); others cited | SAFE | done |
| Q55 | Legacy stop/heartbeat planes vs Group A: invisible to the units; soft-stop lever = profile read_only_mode | SAFE | done |
| Q56 | Pack row F10c (soft stop) | SAFE | done |
| Q57 | Launch checklist vs pack: no contradiction; F13 rollback proposed; 3.1 not Group A evidence; 4.2 n/a | SAFE | done |
| Q58 | F13 rollback shape (BA-72: release-specific state roots) | SAFE | done |
| Q59 | Digest row 17 (rollback shape) | SAFE | done |
| Q61 | BA-55 disposition by reading (UMask 0077 + dedicated users; F9) → ACCEPTED-RISK pending F9 | SAFE | done |
| Q60/Q10 | Tracker run verified; baseline A frozen; week 1 ON_TIME | SAFE | done (verified) |
| Q62 | Owner 2026-11-16 items: Stream A ledger (why stalled), T1-T4 task cards + four empty local branches, consolidated stop-control acceptance test (A1-A12, B1-B8), BA-72 restore design (10 steps), decision summary rows 1-6/14-17, milestone definition (9 demonstrations) | SAFE | done |
| Q63 | A8 (both semantics) + A9 (Group B renderer) drafts; 22 draft tests in five files | REVIEW | done |
| Q64 | T8 Group B renderer spec | SAFE | done |
| Q65 | Stream B regression map per task | SAFE | done |
| Q66 | Base-count limit + five Mac commands recorded | SAFE | done |
| Q67 | Milestone row 1 test inventory (policy/path/scope covered; engine corrupt-YAML = T4; hash = procedure) | SAFE | done |
| Q68 | Smoke-run SQL verification queries (8 blocks) | SAFE | done |
| Q69 | Owner decisions 2026-11-16T08:4xZ recorded (PROJECT_STATE, digest); SEC-01 executed (cbbe9265f local); T5 option C design doc (schema v3, migration, 7 tests, rollback); BA-62 provider requirements + owner setup; R10 cores resume recorded | SAFE | done |
| Q70 | T5 draft updated to schema v3 (FAIL on HEAD as intended); R10 first independent tests listed (round trip on the smoke-run copy = BA-72 steps 2-4 = 'backup restored') | SAFE | done |
| Q72 | Milestone step 3: nine profiles validated offline (9/9 seal, parse, scope refusal, no-write, key diff, live keys off; 2 explained source drifts) | SAFE | done (verified) |
| Q71 | Stream B: watch codex/t1-rules-refresh for the first commit; verify per checklist + regression map | REVIEW | next (gated on Codex) |
