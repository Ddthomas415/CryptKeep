# Commit groups prepared 2026-11-15T05:00Z (Claude; plan item 12). Not committed; owner's word "commit" executes them.

Base: HEAD a167d88c6 on backup/2026-10-31 (ahead of origin by 1: a167d88c6 itself). Dirty tree: 5 modified, 4 untracked
paths (10 files in the review folder). Explicit lists only; no `git add -A`; ignored files untouched. Fixed-pattern
secret scan of these paths: run before committing (same patterns as 2026-11-14).

| Group | Owner | Paths | Review state | Note |
|---|---|---|---|---|
| A governance/log | Codex + Claude | docs/PROJECT_STATE.md (Codex handoff 04:51Z + Claude plan 04:31Z + research item 1 session 15), docs/work_log/review_stabilized_work_log.md | records | commit first |
| B research | Claude | docs/research/bot_audit_20261031/README.md (session 15, BA-54), docs/research/paper_simulation_spec_20261031/commissioning_pack_20261114.md (revision 2026-11-15) | self-checked | |
| C review evidence | Codex | docs/review_artifacts/ed002_sixteen_integration_20261115/ (10 files: README, SELF_CHECK, INITIAL_REVIEW, INDEPENDENT_REVIEW, SOURCE_MANIFEST, before/, initial_review/) | Nash ACCEPTED_WITH_RISK 00:39:34Z | |
| D source/tests | Codex | services/backtest/shared_cash_research.py (+40/-5, opt-in), services/backtest/dual_exit_comparison.py, services/backtest/dual_exit_report.py, tests/test_dual_exit_comparison.py | Nash ACCEPTED_WITH_RISK 00:39:34Z (synthetic scope; 312 passed author-observed, 4 reviewer cases) | message must say: synthetic ED-002 comparison, default-off, not a study run |

Suggested messages: A "governance: Codex workload handoff, Claude four-day plan, audit session 15 record"; B "research: audit
session 15 (BA-54); commissioning pack step-1 receipts"; C "review evidence: ED-002 sixteen-account integration (Nash
accepted with risk)"; D "source/tests: ED-002 sixteen-account synthetic comparison and report, opt-in permissions in
shared_cash_research (accepted with risk, synthetic scope)". Trailer per session: Co-Authored-By Claude.

Push after commit needs the per-command transport fix (http.postBuffer 157286400, HTTP/1.1, pinned refspec), on the Mac.
