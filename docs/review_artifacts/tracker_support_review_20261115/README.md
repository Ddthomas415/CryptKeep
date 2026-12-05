# Independent tracker support-tool review

Bot relation: STANDALONE; runtime configuration not checked.

**REJECTED for baseline/data-quality certification**, Codex independent review2026-11-15T12:43:00Z.
Scope: Claude's two new research helpers, NOT the frozen tracker, study criteria, schedules or trading bot.
Both scripts were read in full against frozen v3.3 sections2-3/6 and the tracker record producer/schema.
No helper/tracker/criteria/primary-ledger code or data was changed. This is a review, not a repair.

## Material findings

| ID / severity | SHOWN source and reproducer | Impact / minimum correction |
| --- | --- | --- |
| F1 / P1 / O178 | `freeze_baseline_a.py:74-75`, `classify_weeks.py:86-87`: setting --json to an input ledger overwrites it. Both reproduced ONLY in disposable invented directories. | Possible evidence loss; exclude input/frozen paths and aliases, refuse existing destinations, create a new output exclusively. No actual primary file lost. |
| F2 / P1 / O179 | `freeze_baseline_a.py:46-69`: a missing hold_btc wallet, null NAV/cash/units/targets, or cash-only rule wallet1000 with marked NAV2000 still gives complete=True. | A presence-only dictionary is not an established baseline. Require BTC's original carried units, valid typed finite financial values, unique source events and valuation/price provenance; reconcile NAV or return INCOMPLETE. Cash has no execution row by design, but its balance/source must still be explicit. |
| F3 / P1 / O180 | `classify_weeks.py:59-69`: actual receipt E+40h with declared lag1 gives ON_TIME;26weeks with no recorded_utc give VALID_DATA_QUALITY; future receipts and a NaN lag can also give ON_TIME. | Violates section6 requirement to check source timestamps against reported lag. Validate mandatory UTC timestamps, finite nonnegative typed lag and as-of availability; derive classification from source timing with documented tracker rounding correspondence, not trusting the field. |
| F4 / P2 / O181 | `classify_weeks.py:44-48`: duplicate account/day rows silently last-win;26weeks tagged ledger=marks are accepted as valid decisions. | Require canonical ledger/event identity and unique keys; refuse contradictions. Baseline similarly chooses last marks/listed targets without uniqueness checks (source inspection; no separate duplicate-baseline probe). |
| F5 / P2 / O182 | Classifier39-48 and baseline35-42 hash files first, then separately read/parse them. Injecting a change between those calls in OWNED fixtures yields reports bound to the old hash but using new contents, in BOTH helpers. | Read/hash/parse the same captured bytes and establish a coherent snapshot across required ledgers; use the existing tracker lock or refuse a changing capture. This is a deterministic race counterexample, not proof a real run already raced. |
| F6 / P2 / O183 | `classify_weeks.py:29-33`: the documented state A --json output invocation treats output as optional now and raises ValueError. | Proper argument parsing: option values are not positional timestamps. Actual command with explicit now works, so the original self-check did not exercise documented default-now JSON use. |
| F7 / P2 / O184 | Baseline29-31 (same validation pattern classifier32-35): Monday00:00-05:00 passes as Monday00:00UTC, despite being05:00UTC. Baseline probe reproduced acceptance. | Normalize/validate an aware UTC instant and require the actual UTC Monday00:00 boundary. Explicit-Z examples are not affected; no evidence an actual window used the wrong offset. |

These are seven bug classes, not fifteen independent defects or a measured defect rate. The raw twenty-seven
cases include twelve expected narrow/control observations and fifteen counterexample observations.
The baseline shape-only control and saved October output match are NOT independent financial acceptance.

## Failure matrix and execution proof

Command (no network, subprocess or SQLite access; all output-collision/race injections in owned temporary fixtures):

```sh
env PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 ./.venv/bin/python -B docs/review_artifacts/tracker_support_review_20261115/probe_support.py
```

`RESULTS.json` contains all expected/actual observations and eight before/after protected file hashes.
The probe command exits0 to emit its findings; this DOES NOT mean the reviewed helpers passed.
No fix was made, so there is no invented fail-before/pass-after correction claim.

| Task-card row | Executed evidence | Disposition / untested limit |
| --- | --- | --- |
| T1 dates/deadlines | FUTURE/PENDING, absent at48h, exactly24/48h,49h,3/4reconstructed cases match; offset boundary falsely accepted | Core threshold examples work; UTC validation incomplete. No actual scheduler execution checked. |
| T2 identity/timing | contradictory/missing/future/nonfinite timestamps/lag, duplicate/wrong ledger and documented CLI all exercised; torn JSON refused | False valid/on-time outputs reproduced. Not exhaustive arbitrary-JSON fuzzing; no source or clock repair. |
| T3 baseline | field-presence control, absent BTC wallet, null financial values and explicit cash/NAV contradiction exercised | complete=True is not a trustworthy frozen-baseline assertion. Full source-price/carry replay not possible from these helper inputs; missing evidence must remain INCOMPLETE. |
| T4 preservation | both output collisions and both hash/parse interpositions exercised on owned fixtures; all eight actual protected hashes unchanged; external APIs denied | Existing primary ledgers, criteria, tracker and helpers unchanged. No OS-wide/process-history or real concurrent-writer claim. |
| T5 saved examples | October26 helper baseline reports complete; October18missing168.87h, October25on-time0.87h, November1/8missing agree with saved records | Reproduces author's declared examples only, not proof of a complete baseline, forward profit or holdout validity. No new market/backtest run. |

Reviewed source pins:

```text
16092ce994497fa8747438745df67d4ba1a648d697c5d0dbb7583947bc9805a3  classify_weeks.py
c4692e4e31cf875680667b991a93192c7f92fed50103dcf6c025e82acec48ea9  freeze_baseline_a.py
8414bbcf00883f74e1cfa49c4c3161e4a742e19282b28235dc48a4a2ac1aaad6  CRITERIA_DRAFT_V3_3.md
572118ad9e829e3df7f508814ee79697d273e3b988e571a33eef87ed9761e0e2  tracker.py
```

## Bounded handback - no broader project stop

Recommended next scope: repair ONLY these two research helpers, preserving originals; strict input/clock/identity
validation, captured-byte provenance, actual baseline reconciliation or explicit incompleteness, documented CLI
and no-clobber output; targeted failing-before/passing-after cases and one independent changed-lines review.
Keep probe observations intact; any assertion/output-schema adaptation must be explicit and reviewed rather than
weakening bad-input fixtures. No new controller, statistical method, collector or scheduler is needed.

This review does not authorize that implementation, alter queue order or start unapproved backlog proposals.
Claude can repair under a separately approved bounded scope, then Codex can independently check the correction.
Do not use current helper complete/valid flags as certification; preserve original observations for independent
inspection. The existing tracker source/schedule and frozen window continue unchanged. The intended first run is
Sunday November15 at8:47pm New York (November16 01:47UTC), not observed yet. No authentic new-window baseline
has been captured here; helper defects do NOT by themselves invalidate a future authentic observation.

What could overturn these findings: changed source hashes plus unchanged counterexamples demonstrating correct
safe behavior, or evidence the stated accepted inputs/contracts differ. No such correction exists in this review.
Unknown: current scheduler/host state, future dispatch, price-record availability and actual account execution.
R10 remains STOPPED. No account/credential/server/service/market/installation/commit/push action.

What do I know that could change the owner's decision that I have not yet said?
The tracker itself is untouched and need not be stopped because its two new support tools failed review.
The immediate repair is small and confined to research evidence handling, not another trading-system rewrite.
