# Owner decision digest (Claude; created 2026-11-15, updated 2026-11-16T08:4xZ). One page.

**DECIDED 2026-11-16T08:4xZ (verbatim scope in PROJECT_STATE "OWNER DECISIONS"):** rows 2 (SEC-01), 3 (T1), 4 (R10 heartbeat + cores; MEGA stopped), 5 (profiles + provisioning + one 24 h single-account smoke run after T1), 6 (BA-59 option C provisional, design docs first), 14 (BA-65 exempt with five conditions), 15 (T1-T4 order), 16 (BA-62 prepare; owner creates the account), 17 (BA-72 approved).
**STILL OPEN:** 1 commit (~66 paths), 7 continuity 1-2 (before 2026-11-22), 9 SEC-02, 10-13.

## Decision summary requested 2026-11-16 (rows 1-6, 14-17). Four fields each. Affects: P = paper simulation, L = live, C = commissioning.
| Row | Recommended default | Unblocks | Cost of delay | Affects |
|---|---|---|---|---|
| 1 Commit | commit the ~55 doc/test paths as one docs group on `backup/2026-10-31`; push with the Nov 14 refspec | Codex (when resumed) and any reviewer read the specs/tests from Git; today's work survives the laptop | every hour of delay is unbacked work; task cards cannot be referenced by SHA | P, C (process) |
| 2 SEC-01 | run the six prepared commands (untrack `.env.docker`, ignore `.env.*`) | closes OV-01 permanently | none operationally (file is empty); a future edit on the Mac would commit real values | L (repo hygiene) |
| 3 T1 card | approve the refresh spec as written; Codex picks timer-vs-instances | blocker #1; F11; any run > 6 h sizes BUYs | no simulation can run longer than 6 h with BUYs; the smoke run is meaningless without it | P, C |
| 4 R10 | resume heartbeat + bundle/acquisition cores only (backups to MEGA can stay stopped) | BA-62 liveness (F12), F7, "backup restored", BA-72 restore path | commissioning cannot pass F7/backup rows; the alerter remains unwatched; no mid-window fix path | C |
| 5 Profiles + provisioning + smoke run | approve the nine profiles, the public-GET provisioning runs and one 24 h single-account smoke run on one release string | route steps 1-3; BA-59 measurement; first real execution of anything | the first-ever execution stays the 72 h commissioning itself (no rehearsal); BA-59 stays a design number | P, C |
| 6 BA-59 route | option C now (spec's own design, 54 → 25 GiB measured); B or D after the smoke-run measurement; price a bigger volume regardless | T5 card; the disk criterion | journals as designed cannot fit the 26 weeks; every day of design delay is a day the smoke run cannot size the fix | P, C |
| 14 BA-65 semantics | exempt publisher/watcher/backup from the whole-target stop (accounts idle safely; alerts keep flowing) | T2's drop-in text; F5b expectation; stop-acceptance A8 | T2 ships with the current (go-dark) semantics or waits | C |
| 15 T1-T5 order | approve as listed | Stream A starts on the four empty branches | none beyond Codex's own pause | P, C |
| 16 BA-62 heartbeat | pick a dead-man provider with email+SMS; you create the account; URL in `/run/credentials` | T9; F12; second alert channel (continuity 4) | the only observer of the 72 h run is itself unobserved | C |
| 17 BA-72 shape | (a) restore into a new immutable release root (design written) | F13; the first mid-window fix | a fix during the window would have to break the immutable-release rule or lose lineage | P, C |
A reply of "default for 1-6, 14-17" is sufficient; name any row you want otherwise.

Each row: the decision, the cheapest default if you say "default", what it unblocks, and where the material is.
Order = what it unblocks first. "Default" is a proposal, not a pre-selection; a reply of "default for 1-6" is enough.

| # | Decision | Cheapest default | Unblocks | Material |
|---|---|---|---|---|
| 1 | **Commit** the 38 uncommitted doc paths (groups prepared) | commit as one docs group on `backup/2026-10-31`; push with the postBuffer/HTTP1.1 refspec that worked on Nov 14 | today's work survives the laptop; Codex can read it from Git | `commit_plan_20261115/README.md` |
| 2 | **SEC-01** untrack `.env.docker`, add `.env.*` ignore | approve the six prepared commands | closes OV-01 for good | `repo_security_audit_20261115/README.md` section 5 |
| 3 | **Market-rules refresh** task card for Codex (HIGH) | approve the spec as written; Codex picks one timer vs per-account instances | blocker #1; pack F11; the first smoke run can last > 6 h | `market_rules_refresh_spec_20261115/README.md` |
| 4 | **R10**: resume, or waive F7/backup-restored in writing | resume R10 offline pieces (bundle + acquisition accepted); heartbeat provider still open | pack step 2, F7, "backup restored", BA-62 liveness | PROJECT_STATE R10 rows |
| 5 | **Profiles + provisioning runs** (public GETs: market rules, candles) and **one controlled smoke run** (single account, 24 h) | approve all three for one release string | route steps 1-3; BA-59 measurement; version freeze | `simulation_readiness_20261115/README.md` section 5 |
| 6 | **BA-59 storage route** | option C (layout → prefix reference; the spec's own design; 54 → 25 GiB measured) now, decide B/D after the smoke-run measurement; price a larger volume regardless | commissioning disk criterion | `collector_storage_20261115/ba59_alternatives_20261115.md` |
| 7 | **Continuity 1-2** (deadline: before Sunday 2026-11-22 20:47 NY) | launchd plist for the tracker on the Mac + a standing Monday 21:00Z missed-run check (cloud task); pause the app automation only after one proven launchd run | the frozen BTC+ETH window cannot lose a week to a closed app | `runbooks/continuity_20261115.md` section E |
| 8 | **Four written conflicts** (recurring refresh approval; R10 vs F7; R2 target vs dashboard stop; smoke run absent from the pack) | resolve as: approve the refresh timer; see #4; R2 target is the single stop authority, dashboard calls it; add the smoke run as pack step 1b | removes contradictions before the task cards are written | `simulation_readiness_20261115/route_vs_pack_reconciliation_20261115.md` section 3 |
| 9 | **SEC-02** CI hardening (SHA-pinned actions, `permissions:` blocks, hashed requirements) | one Codex task, no runtime effect | supply-chain gap closed | security audit SEC-02 |
| 10 | **Task cards A/B** (continuity, live quote guard) and **ES options A/B/C** | A: approve (overlaps #7); B and ES: defer until after commissioning | — | `task_card_proposals_20261115.md`; `es_campaign_decision_brief_20261115.md` |
| 11 | Continuity 3-6 (collector supervisor; second alert recipient; sealed access copy; pause procedure) | accept gaps / add recipient / owner-only / adopt with "never pause the tracker" | BA-62 partly | continuity section E |
| 12 | Retention proposals 2-5; `ops_intel.sqlite` (1.55 GB, dormant) archive | accept the policy; archive on your word only | local disk hygiene | `collector_storage_20261115/README.md` part 2 |
| 13 | Item 4 exit-variant decision; E1 freeze; auditor charter; audit scope | all defer until the simulation runs | — | PROJECT_STATE items |
| 14 | **Stop semantics (BA-65, added 2026-11-16):** should a flapping support unit (publisher/watcher) stop the whole Group A target after its restart burst, or be exempt so accounts keep running on stale quotes (BUYs refused, exits pending)? | exempt publisher/watcher/backup from the target-wide stop (accounts then idle safely on stale quotes with alerts flowing; brief in `r2_stop_roster_check_20261115.md`) | T2 drop-in text; F5b expectation | `remediation_register_20261115.md` stop table |
| 16 | **BA-62 alerter liveness (added 2026-11-16):** dead-man heartbeat provider for the watcher (spec section 8), scoped to heartbeat only even if R10 backups stay stopped | pick a provider with email+SMS; you create the account; the URL goes in `/run/credentials` like the Slack webhook | closes BA-62, gives the second alert channel (continuity 4); task T9 | `ba62_alerter_liveness_design_20261116.md` |
| 17 | **Rollback shape (BA-72, added 2026-11-16):** mid-window code fix via a new release root restored from the stopped state (a), or in-place repair on the same release (b) | (a): keeps the immutable-release rule and the journal lineage; needs the R10 bundle core (offline-accepted) | F13; the first fix after commissioning | `launch_checklist_vs_pack_20261116.md` |
| 15 | **Codex task order T1-T5** (refresh, stop ctl, publisher, strict profile, journal format) on isolated branches, Claude verifies | approve the order as written | Stream A starts | `remediation_register_20261115.md` |

Not decisions (information): no real credential exposed (security audit); BA-57 downgraded to LOW (O-191); tonight's
tracker run needs the Mac awake and the Codex app open at 20:47 NY, or the fallback command before Monday 19:00 NY.
