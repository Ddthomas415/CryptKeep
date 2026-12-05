# Forensic checklist: the whole project (owner direction, 2026-12-04)

Owner: "The entire project needs to be mapped out with a check list. This isn't a surface level investigation. This is a forensic crime scene followed by court proceedings."
Every item below produces findings under `AUDIT_PROTOCOL.md` (traceable records, checked by `validate_findings.py`). Nothing is examined before Phase 0 is sealed. No examination is authorized yet beyond Phases 0 and 1; scope is set by the owner (entire project), the examiner and independent reviewer are still to be named.

## Phase 0. Preserve the scene (chain of custody)
- [x] Inventory every file with SHA-256 at one moment: `snapshot_<UTC>/manifest.csv` (git-tracked, untracked, git-ignored runtime state, attic, data, generated builds and environments).
- [x] Secret-named files listed by name and size only, never opened.
- [x] Seal: manifest SHA-256 recorded in `CUSTODY.md` and the work log.
- [ ] Owner decision: an off-laptop copy of the untracked and ignored evidence (git holds only tracked files; 1,241 untracked files and 2.3 GB of runtime state exist only on the Mac).
- [ ] Re-verify before every examination session: `python3 -B docs/audit/verify_snapshot.py <snapshot>` reports every file changed, added or removed since the seal. Changes after the seal are themselves evidence.

## Phase 1. Map (exhibit list)
- [x] Classify every file: area, tier (T0 money and decisions; T1 code, tests, research; T2 data, docs, attic; T3 generated), checklist ID (column `checklist`).
- [ ] Exhibits outside the repo, each needing its own inventory before examination (owner access or approval required): git history and the GitHub remote; server `ubuntu-4gb-nbg1-3` (E1 collector, Monday quote observer, timers, journals); `~/Documents/cryptkeep_data_archive`; `~/.codex/automations`; the research agent's scheduled tasks; Claude-hosted documents (proposals, handover); `$HOME/xsdata/candles` and other data outside the repo; the exchange account (owner only, read-only screenshots).

## Phase 2. Examine, by checklist ID (each file's depth goes in `coverage.csv`)
**CODE-T0 (money path; 234 files): line by line.**
- [ ] Every order, cancel, transfer and arm/halt path traced from caller to exchange call; every guard proven by a test that fails without it.
- [ ] Failure modes: exchange error, timeout, partial fill, restart mid-order, stale data, clock skew; fail-open versus fail-closed proven.
- [ ] Limits enforced where claimed (position cap, daily loss, exposure, kill switch); bypass paths searched.
- [ ] Credentials: where read, never logged or printed, never sent elsewhere.
**CONF (11) and SECRET (28): configuration and secrets.**
- [ ] Each config key traced to the code that reads it; defaults versus runtime values (runtime values only through the reviewed whitelist script).
- [ ] Secret files: names, permissions, git history exposure (`git log --all -- <name>`), never contents.
**STATE (18,924 files, 2.3 GB): runtime state.**
- [ ] Databases and ledgers: schema, row counts, time ranges, which code writes them, whether paper results in reports match these stores.
- [ ] Any live-order or fill records reconciled to claims made in reports.
**CODE (908) and TEST (1,208).**
- [ ] Each module: purpose, callers, dead code, error handling, consistency with docs.
- [ ] Tests: does each critical test fail when the code it protects is broken (mutation or targeted break)? Tests that cannot fail are findings.
**RES (1,068) and RES-SCRIPT (129): research.**
- [ ] Every registered study re-run from its saved inputs with hash checks; numbers in its README matched to its result file; verdict matched to its pre-registration.
- [ ] Pre-registration written before the run (file times, work-log order, hashes); post-hoc changes found.
- [ ] Trial counts reconciled with the trial ledger; data reuse recorded.
**REC-CORE (7): the records.**
- [ ] Every decision-relevant claim in the work log, PROJECT_STATE, REMAINING_TASKS and AGENTS.md checked against the evidence it cites; owner quotes checked against their source where available.
- [ ] Every claimed approval checked for the owner's actual words; actions without approval found.
- [ ] Omission register complete: omissions found in examination but missing from the register.
**BUILD (95), DOC (2,642), DATA (9,541), ATTIC (755), OTHER (35), GEN (32,007).**
- [ ] Build and deploy scripts: what they install, run and publish; CI workflows.
- [ ] Docs: claims about the bot checked against code; stale docs listed.
- [ ] Data: provenance, hashes against SHA256SUMS, gaps.
- [ ] Attic and generated files: anything executed from them; packaged app built from which source.
**Git history (2,215 commits).**
- [ ] Each commit's author, message and diff against the work log; unreviewed or unexplained changes; secrets ever committed.

## Phase 3. Independent verification
- [ ] A reviewer who wrote none of the examined work re-runs a random 10% of each batch (at least 5, seed recorded). One material mismatch rejects the batch.
- [ ] Each agent's own past work is examined by someone else, never by itself.

## Phase 4. Proceedings (owner rulings)
- [ ] Each finding presented with its record, evidence and the strongest counter-argument (AGENTS.md "Decision review").
- [ ] Owner rules on each: fix (by whom, with a test that fails before and passes after), accept the risk (quoted), or not a defect. Rulings recorded in `findings.jsonl` and the work log; nothing closed without a ruling.
- [ ] Accountability: for each defect, who introduced it (git blame, work log), when, and whether it was disclosed; recorded as fact, not judgment.

## Phase 5. Remediation and re-verification
- [ ] Fixes made under the normal approval rules; each re-verified independently; coverage and findings updated; a final report generated from the records only.
