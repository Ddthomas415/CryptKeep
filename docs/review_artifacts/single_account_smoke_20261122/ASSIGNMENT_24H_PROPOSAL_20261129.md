# Proposed consolidated assignment: single-account 24 h paper smoke run (after drill sm261129d01)

Status: PROPOSED, accepted in principle by the owner 2026-11-29 and the authoritative assignment for Claude and Codex;
conditional on the drill outcome and a separate implementation authorization. Not yet authorized. Owner, 2026-11-29: "No implementation or additional host operations are authorized
by this message." Reconcile with the drill's actual result before approval. Recorded by Claude.
Governing: ACCEPTANCE_FREEZE_20261127.md (criteria unchanged); AMENDMENT_A1.md (approach approved). Reused unchanged:
R4 packet b207ac4e (recovery, atomic rule publication, NSS/identity readers, owner option A), item E r2 fd647886,
the timer-quiet staging wrapper pattern, cutoff_proof evaluator logic, wheel lock, profile, trading behaviour, grading.

## Owner decisions (preferred, 2026-11-29)
- D4 option B: reuse cbp-ga-paper and cbp-smoke-stop after verification against their drill Stage 1 receipts.
- A new release-specific reader group; no unnecessary access to historical experiment state.
- The A1 health account cbp-smoke-health is created through R4's accepted identity-verification path.
- Item E r2 is the emergency stop; A1's own emergency_stop.sh is not used.
- Drill evidence and state are preserved. Removal of obsolete drill units and policy is a separate authorization.
- One authoritative frozen run record supplies every release-specific value.
- The existing timer-quiet wrapper is reused; no new scheduling machinery.
- One consolidated independent review of the changed components and their integration.
- The release window is assigned only after implementation and operational prerequisites are ready.

## Work items (narrow; each with its offline proof)
1. **A1 target property.** Read and judge `Result` only for unit types that define it (systemd 255 Target has none).
   Proof: a healthy target with no Result is not critical; a failed service is still critical.
2. **Disk-full stop request.** The critical stop request must not depend on free space or on writing evidence.
   Request first, evidence second; an evidence-write failure is reported but cannot block or replace the request,
   and a failed request is itself critical. Proof: an offline test on a full filesystem (size-limited tmpfs)
   shows the request still triggers when evidence writes fail with ENOSPC. The exact systemd .path trigger
   semantics are confirmed against v255 during implementation and on the host in the operational phase.
3. **Arming and Slack test order.** Pre-arm, then arm, then the Slack test alert, then the critical-stop path and
   health timer, then the target. Proof: a sequence test, plus the order in the operating checklist.
4. **Port A1 to the R4 isolated layout.** Replace the hard-coded /srv/cryptkeep/{releases,state,smoke-health} with
   /srv/cryptkeep-smoke paths from the run record. Parents must be root-owned and not writable by others (O-204).
   Ledger-owned install and rollback, as in R4.
5. **Frozen run record.** One JSON record, hash-pinned, read and verified by every script. It supplies the release ID,
   anchor and cutoff (anchor + 23h58m), staging cutoff, pre-arm windows, cutoff_proof baseline and watch timing,
   rendered manifest hash, rendered rule bytes and hash, publish_rule destination, reader-group name, ledger and
   receipt paths, and A1 unit names. Today these are hard-coded across drill_lib.sh, stage3_prearm.sh,
   stage2_verify.py, r2_guard.py, cutoff_proof.py, publish_rule.py, the rule file and A1. No duplicated literals.
   Proof: rendering with the drill's values reproduces the accepted drill bytes for deterministic deployment
   artifacts only (unit files, drop-ins, rule, manifest); a mismatched record stops first. Legitimately variable
   metadata (timestamps, inode numbers, attempt IDs, ledger times) is out of scope; no machinery to reproduce it.
6. **D4 option B (Stage 1 variant).**
   - Reuse the two accounts only if UID/GID, locked password, nologin shell, single primary group and Stage 1
     receipts match (extend the accepted retained-identity reader). Otherwise stop. No usermod repair.
   - Create the new reader group, and cbp-smoke-health with its membership, through R4's NSS/identity gate, with
     ledger receipts.
   - Fresh isolated state under /srv/cryptkeep-smoke/state/<new release> with the D2 one-time flat seed.
   - Historical state (owner 2026-11-29: mode 0700 alone is not enough while the paper account owns it): the drill
     state directory /srv/cryptkeep-smoke/state/sm261129d01 becomes root:root 0700, so no non-root account,
     including the reused cbp-ga-paper, can traverse it. Contents are not changed. Files below it keep their
     existing ownership and modes, which suffices because they cannot be reached through a root-only parent.
     Before the change, record a complete metadata manifest (path, type, owner, group, mode, size, mtime) and
     SHA-256 of every file. After it, prove that the contents and checksums are identical and that only the
     top-level directory's owner and mode changed. The original metadata records are kept with the drill evidence.
   - The new rule names only the new six units. The drill rule stays until its removal is authorized.

## Integration and review
- Operational order: drill-state protection, Stage 1 (B), Stage 2 (R4 mechanism, timer-quiet wrapper), A1 install,
  Slack credential install, pre-arm check, arm, Slack test (receipt confirmed by the owner), start the critical-stop
  path and health timer, start the target, 24 h, cutoff, A1 and R1 review.
- One independent review agent, not the author, reviews items 1-6 and their integration against this text,
  AMENDMENT_A1 and the frozen criteria. Accepted components are reopened only on a demonstrated regression.
- Verified in the authorized operational phase, not offline: Slack delivery, .path trigger behaviour under disk
  pressure, A1 checks on the real units, host NSS for the new group and the health account.

## Owner prerequisites (not engineering)
- The Slack webhook, installed as a root-only credential, and confirmation of the test alert.
- Coverage for A1's 30-minute warning response across the 24 h window.
- Assignment of the new release ID and window once ready.
- The separate decision on removing the drill's units and policy.

## Not in scope
New monitoring platforms, generalized frameworks, strategy or grading changes, additional acceptance criteria,
R10, the nine-account study. A 24 h single-account run is infrastructure evidence and may show no natural trade
(R1: report operational coverage separately). Strategy evidence comes from the subsequent comparative simulation.
