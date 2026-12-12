# Smoke stop procedure R1: delta review of G1 (Claude, Stream B)

**Verdict (offline): G1 CLOSED; `SMOKE_STOP_AND_SUPERVISION_R1.md` sha256 89a1629105d1e1f93a7c740114e7d97c12627171761fd168f280fb62ec684e98
ACCEPTED_WITH_RISK.** The original (cd6f904e…5282) is preserved unchanged. Review 2026-11-23T07:34Z to 07:39Z (UTC). The `smoke_quiet` block
of both versions was extracted verbatim and run against the same mock `systemctl` as the original review. No host, services,
provisioning or procedure edits. F1 (manual stop) and G5 (no automatic deadline stop) remain owner acceptances.

## Delta
Code blocks 0, 1, 2 and 4 (release check and names, supervision, stop, journal) are byte-identical to the original. Only `smoke_quiet`
changed: `failed` is now terminal (named on stderr), and the function prints `ALL_INACTIVE` or `FAILED_PRESENT` on success. Prose adds:
- `FAILED_PRESENT` in either sample, or any earlier component, supervision or stop failure → `STOPPED_AFTER_FAILURE`, never `CLEAN_STOP`;
- no `reset-failed`; a failed stop command stays recorded even if later observations show quiescence;
- a cgroup-v2 emptiness check (`populated 0`, or verified removal of the recorded cgroup); unresolved or unreadable counts as unknown;
- explicit UTC suffixes on the journal bounds (G4), and wording fixes for G2 and G6.

## Mocked results (`harness_r1_output.txt`; same 12 cases on both versions)
| Case | Original | R1 |
|---|---|---|
| clean: six inactive, no jobs | 0 | 0, `ALL_INACTIVE` |
| crashed strategy `failed`, no jobs | 1 (blocked) | 0, `FAILED_PRESENT`, strategy named |
| last refresh exited 1 `failed`, no jobs | 1 (blocked) | 0, `FAILED_PRESENT`, refresh named |
| two failed units; failed target | 1 | 0, `FAILED_PRESENT`, each named |
| failed unit + pending stop job on it; failed unit + pending refresh start job | 1 | 1, no token |
| inactive + pending stop job | 1 | 1, no token |
| failed unit + publisher `deactivating` | 1 | 1, no token |
| one unit `not-found`; manager unreachable | 1 | 1, no token |
| job on an unrelated full-group unit only | 0 | 0, `ALL_INACTIVE` |
So clean stop, failed-but-quiescent, still-settling (job or non-terminal state) and failed inspection are separated as required; a
`failed` unit no longer blocks evidence collection, and it can never be reported as a clean stop.

## Residual notes (no change required for this verdict)
- **N1 (LOW, recommended):** cgroup paths must be "captured while services are active". The refresh service is a oneshot that is
  inactive except during each firing, so its path is easily never captured, and "unresolved membership is unknown" would then leave
  shutdown unverified. The rendered units set no `Slice=` (so the default system slice applies; host-unverified), and the timer and
  target have no cgroup. Saying how the refresh path is obtained (at a firing, or by that derivation) would remove the ambiguity.
- **N2 (LOW):** still-settling and failed inspection both return 1 with no token; they lead to the same required action (unverified,
  preserve output, escalate), and only the raw diagnostics tell them apart.
- **N3 (LOW, carried G3):** the cgroup and other-account baseline checks are still described, not given as exact commands.
- **N4 (LOW):** `CLEAN_STOP` is defined only by exclusion; the positive condition (two `ALL_INACTIVE` samples five seconds apart, empty
  service cgroups, stop exit 0, no earlier failure) is implied, not stated.
- Not verified: real systemd job and failed-state behaviour, cgroup layout, journald parsing, any host behaviour.
