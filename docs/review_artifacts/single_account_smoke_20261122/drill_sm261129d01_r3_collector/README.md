# R3 collector compatibility fix and final-review handoff

Bot relation: BOT_RULES. Offline only; the host and runtime configuration were
not inspected. No deployment, activation, or trading is authorized here.

## Bound review inputs

| Input | SHA-256 of file or SHA256SUMS |
| --- | --- |
| ../ACCEPTANCE_FREEZE_20261127.md | 710240d920d5338643679b53b1b78b87bc135142f50f5dcc08a2d2d281430fa5 |
| ../drill_sm261129d01_r3/SHA256SUMS | 5f424098e2f713f35fbacea8a28d206f0e0a67cc58b3f275baefedd84323a982 |
| ../drill_sm261129d01_r3_evaluator/SHA256SUMS | 902fdab6546d2ea092fc9056b0143d064cac8ab1da95fdd49e40dbfbce56f260 |
| ../automated_supervision_a1_item_e_r2/SHA256SUMS (accepted, unchanged) | fd64788615d9fa43a8321058272557d2e9a7c4c0cd2382d8ab493d5da846c41b |

Use original R3 for all other files. For the cutoff observer, review the
combined cutoff_proof.py in this directory: it contains the evaluator
revision and only the two collector changes below. Its evaluate() and
CLI report are identical to evaluator revision 902fdab6.

## Delta and evidence

- The absence of ControlGroup is handled only for the release target and
  rules-refresh timer. Their expected cgroup paths still go through the
  original recursive inspection. Missing service metadata and an
  unreadable hierarchy do not become empty evidence.
- The collector queries the cutoff timer's raw unsigned 64-bit
  LastTriggerUSecMonotonic over read-only busctl get-property, using the
  existing command deadline. It preserves exact microseconds in the
  original evidence field. Wrong types or unavailable values leave a
  partial record. A genuine zero remains a non-trigger, not a substitute.

The two focused positives fail on 902fdab6 (KeyError and saved display
timespan). On the combined copy, all 27 focused tests pass, including
original evaluator regressions, recursion, missing service metadata,
typed microsecond preservation, zero and bad/failed D-Bus responses.
Verify from this directory: shasum -a 256 -c SHA256SUMS and
python3 -B -m unittest -q. Tests use stand-ins, not actual systemd.

## Claude's one final review

Review original R3 with this combined observer against the acceptance
freeze. Return one PASS or FAIL and only blockers against that freeze;
list out-of-scope concerns separately. Do not re-review item E or start
anything. Keep reviewer/verdict, code compatibility, and real host proof
separate. Even a review PASS requires new explicit host authorization.

What do I know that could change the owner's decision that I have not yet said?
The packaged repair can collect both property shapes in offline fixtures, but
no live target, timer, clock, effective unit, privilege, or shutdown was checked.
