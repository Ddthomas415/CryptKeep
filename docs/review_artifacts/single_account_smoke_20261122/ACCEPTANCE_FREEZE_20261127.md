# Smoke cutoff drill: frozen acceptance criteria and finish line (owner decision 2026-11-27)

Recorded by Claude from the owner's instruction of 2026-11-27 (option A of `docs/research/sim_audit_20261127.md`,
sha256 a018ba9f2d09400025a74fe58890fb806c617a8b49260defaca86ab621f0cfdb). Applies to drill sm261129d01 and the
single-account smoke run.

## Governing documents (frozen)
| Document | sha256 | Approved |
|---|---|---|
| `docs/research/paper_simulation_spec_20261031/README.md` (the simulation spec) | as committed | owner, 2026-10-31 |
| `CUTOFF_REVIEW.md` (cutoff acceptance) | 7dfb70e9286ff7077aec7d160b2c40b2987a8c0372b8c362ea9ecca12b2d7ebb | owner "approve", 2026-11-23 (work log 11:02:06Z) |
| `SMOKE_STOP_AND_SUPERVISION_R1.md` (stop procedure) | 89a1629105d1e1f93a7c740114e7d97c12627171761fd168f280fb62ec684e98 | ACCEPTED_WITH_RISK, 2026-11-23 (Claude review 07:36:21Z; Codex GATE 10:55:40Z) |
| Owner decisions D1–D3 | work log 2026-11-26T14:04:56Z and 14:17:14Z | owner, 2026-11-26 |

Date note: the owner's message refers to criteria agreed on Oct 31. That is the simulation spec. The cutoff criteria
are the Nov 23 document above. Both are frozen.

## Frozen pass criteria (from CUTOFF_REVIEW.md, verbatim terms)
1. One frozen UTC earliest start, release ID and rendered bytes.
2. The timer is armed before any smoke unit is activated.
3. No start before the anchor, no reuse of an elapsed window, no re-anchoring, and no full 24 h after a late start.
4. The timer fires at anchor + 23 h 58 min.
5. The host test verifies all of:
   - trustworthy UTC and no sleep;
   - the exact effective overlay and unit roster;
   - the timer armed and waiting, with NextElapse in the future;
   - a **successful noninteractive stop by the dedicated service identity on only those six units**.
6. No root fallback. Full-group permissions are not smoke permissions. A missing grant is reported, not worked around.
7. No restart after an elapsed deadline or a missed cutoff.
8. Quiescence follows the R1 procedure. A timer firing or service success alone does not establish it. The cutoff
   timer and action journal and result are saved separately.
9. Denied, late or uncertain stops are preserved and reported, as FAIL.

## Limitations, documented as limitations, not proof
- **Other callers.** The drill evidence does not technically prove which caller issued the stop. This is covered by
  procedure only: the only principals able to stop the six units are root or administrators and `cbp-smoke-stop`; the
  runbook forbids manual stops before the cutoff; under D1 Damian is the sole operator. A PASS must say "issuer: by
  procedure, not technically attributed".
- **No backup (D1).** If the cutoff fails and the owner is unreachable, one paper process runs until stopped and the
  drill is FAIL.
- **Automatic cutoff** supplies no monitoring, alerts or final evidence capture (CUTOFF_REVIEW.md). The R1 procedure
  still applies.

## Change control
- No new requirement becomes a blocker without the owner's explicit approval.
- A concern outside the frozen criteria is written down as: concern, actual operational risk on this paper drill, and
  options. It goes to the owner as a decision.
- One offline change is proposed, and is authorized only when the owner sends the Codex instruction: the drill's
  shutdown evaluator must report its verdict against the frozen criteria above. R3 currently always returns FAIL or INCONCLUSIVE because it requires caller attribution
  (`cutoff_proof.py` lines 237–239). The attribution item stays in the record as the documented limitation; it is not
  a pass condition. No other behavior changes.

## Finish line
1. **One** final review of R3 (plus the evaluator change above) strictly against the frozen criteria. Result: PASS or
   FAIL, with a concise list of genuine blockers against these criteria. Out-of-scope concerns are listed separately
   as owner decisions.
2. No server writes, accounts, grants, uploads or starts until the owner, after that result, explicitly authorizes the
   host step.
3. Reporting keeps two questions apart:
   - **Infrastructure:** is the simulation safe and operationally ready? Judged only by the criteria above.
   - **Strategy:** a separate owner evaluation at a later stage. It does not change these criteria. Fees are
     relevant here only if they cause a specific technical failure in the simulation.
