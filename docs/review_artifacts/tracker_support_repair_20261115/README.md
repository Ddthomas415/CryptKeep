# Bounded tracker-support repair

Bot relation: STANDALONE; runtime configuration not checked.

Status: READY_FOR_INDEPENDENT_REVIEW, author self-checked2026-11-15T13:50:38Z. Not source acceptance,
study activation, a frozen start-A record, new observation, or profitability evidence.
Owner: "carry out the next recommended steps" after the explicit two-helper-only repair offer.

## Delivered behavior

Only `classify_weeks.py` and `freeze_baseline_a.py` implement this source increment. The baseline loads the
reviewed sibling's validation source explicitly without ambient import/bytecode lookup. Tracker/main, math,
criteria, primary records, configuration and schedules are unchanged. Original helpers are under `before/`;
the previous27probe/results/rejection remain unchanged in `tracker_support_review_20261115/`.

- Proper argparse handling supports default-now/explicit-now JSON, with normalized aware UTC dates and actual
  UTC Monday midnight validation. No changed26week/24h/48h/max3reconstructed rules.
- Canonical/unique JSON object keys and ledger/account/date identities, finite nonnegative numeric fields,
  valid targets/units, coherent execution dates, mandatory recording timestamps and as-of availability.
  Classification uses source-time lag, not rounded metadata. Reported2dp lag is cross-checked within its
  producer rounding plus whole-second timestamp truncation bound; that bound never relaxes24/48h classification.
- Read-only shared lock on the existing tracker .lock, nonblocking refusal if a writer holds it. No lock is
  created. Isolated copies without a lock require stable before/after file identities; capture is labeled
  stable_copy_no_lock, NOT proof of an operating producer. Bytes are read once, hashed and parsed together.
- Exclusive0600new output outside the input tree, no replacement of any existing file/symlink/hardlink. A failed
  write/fsync may leave a new unqualified artifact, but cannot overwrite prior evidence; errors are not success.
- Actual pre-A wallet quantities/cash are retained from the latest qualifying execution BEFORE A, linked to
  their source decision. hold_btc needs its original wallet; cash is explicitly the frozen constant1000control
  corroborated against all captured cash marks, not a reset of other accounts.
- Existing rule decision inputs.close supply both dated A valuation prices. All5marks reconcile with their
  carried wallets, using only producer6dp cash/NAV and12dp quantity error bounds (not a percentage tolerance).
  Missing/contradictory values/prices/targets give refusal or INCOMPLETE. Unknown debug fields are not exported.
- Output complete=True means a reconciled ledger-record assembly only. frozen=False always. No historical
  trade-by-trade strategy replay, source authentication, actual-fill proof or owner freeze is inferred.
  Decision-timeliness VALID_DATA_QUALITY is explicitly section6-only, not complete-study input certification.

## Self-check matrix before review

Common command: `env PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 ./.venv/bin/python -B -m pytest --noconftest -c /dev/null -p no:cacheprovider -q --tb=short tests/test_tracker_support_helpers.py`.

| Row | Exact checks / before-to-after evidence | Limits |
| --- | --- | --- |
| H1 no clobber | test_no_clobber10variants (input/existing/symlink/hardlink/inside-state across both helpers) failed on old helpers, pass after. test_partial_output_failure_never_overwrites_prior_evidence passes and refuses reuse of the failed artifact name. | Partial-write test uses new writer API, no old equivalent test; older collision failures supply actual causal defect proof. No actual primary output collision attempted. |
| H2 baseline | test_bad_baseline_not_complete9variants and good/control-wallet test; old falsely completed missing/null/nonfinite/negative/NAV/price/target/duplicate/lineage inputs. Current cases pass. Real October26record reconciles; missing November16record remains INCOMPLETE. Unknown-field marker failed on initial repair, then pass after explicit source-field whitelist. | Consistent fabricated ledgers are not authenticated; helper does not independently replay historical strategy trades. No new start-A ledger created. |
| H3 time | test_source_clock_not_rounded_lag4boundaries and invalid_records cases;24.0001h was ON_TIME before, now RECONSTRUCTED. Reported mismatch, missing/future/nonfinite/negative/bool clocks refused. Reconstruction3/4limit controls retained. | Metadata tolerance reflects format precision only; classification uses timestamp, not tolerance. No actual wall-clock/scheduler proof. |
| H4 identity/schema | invalid_records duplicate account/day, wrong ledger, duplicate JSON keys fail before/pass after; baseline duplicate mark and execution/source lineage refused. | Not exhaustive fuzzing or full historical model replay. |
| H5 capture | Both test_hash_matches_parsed_bytes cases actually failed against before helpers, pass after. snapshot_refuses_changed_files and snapshot_refuses_active_writer tests pass; no absent lock created; input symlink refused. | New snapshot API tests have no old API equivalent; original race/hash counterexamples give before-failure proof. Stable-copy mode is not a writer attestation. |
| H6 CLI/UTC | default-now JSON invocation failed before, now works; actual isolated -I -B CLI smoke for both helpers succeeds. Nonzero-offset local midnight and naive timestamps refused; equivalent UTC instants normalized. | Old wrong-weekday already refused via SystemExit; new ValueError behavior is API consistency, not a newly fixed financial bug. |
| H7 preservation | test_saved_october_and_missing_future_baseline_read_only hashes7primary/frozen/sourcefiles before/after, unchanged; all tests deny network/subprocess/database work. Final manual7pins match original review. | No failing-before restriction test expected; protected files were never supposed to change. Runtime/host/full-suite/forward outcome uninspected. |

Before evidence: first42case run on preserved originals37failed/5passed0.54s (includes added output/error-contract
checks, NOT37distinct bugs). The two hash/parse cases separately2failed0.20s. Initial corrected42cases41passed/
1controlled-error failure, corrected. Unknown-field test then failed on initial repair; exact-marker case fixed
without reading any real credentials. Final focused run **50passed0.46s**. Not a full-suite or market-data run.

Original27observations are preserved rather than relabeled green. The correction suite uses a valid producer-shaped
fixture, an output path outside inputs and explicit as-of times where appropriate; stronger refusal of malformed
metadata is acceptable, not an attempt to force the old harness's precise result shape. See exact tests and original
RESULTS.json for correspondence. No bad-input counterexample was weakened to improve a result.

## 2026-11-15 correction after initial independent review

SHOWN: initial review BLOCKED, not accepted; see INITIAL_REVIEW.md. Preserved initial_review/ sources/tests/
manifest retain the exact initial submission. Revision2 changes only the two helper sources and their test file;
the other13manifest pins (including7primary/frozen inputs) are unchanged. No primary record or criterion corrected.

Self-check before delta review (same H1-H7 matrix): all58cases passed0.51s. H1/H4/H5/H6/H7 unchanged checks
executed again. H2 additionally tests missing prior execution despite an older wallet (failed before, pass after)
and cross-ledger payload fields (failed before, pass after). H3 additionally tests both producer-shaped+0.5s
deadline cases (failed before, pass after) and four safely off-boundary controls (pass). Existing whole-second
24/48h equality tests now require controlled ambiguity; frozen criteria still use their original exact deadlines.
The first source version's point-clock assumption could not justify equality from truncated records.

At submission source status was READY_FOR_INDEPENDENT_REVIEW, self-checked only. No full-suite, live scheduler or market experiment.

SHOWN independent delta GATE2026-11-15T14:15:35Z: ACCEPTED_WITH_RISK for the pinned two-helper source/synthetic
repair.13selected correction/control cases passed0.25s and original reviewer counterexamples retested;
all16pins matched before/after. See GATE_REVIEW.md for exact scope/pins/limits. No new-window certification.

## CLI and operator use (after independent acceptance)

```sh
./.venv/bin/python -I -B docs/research/btc_eth_forward_experiment_20261112/classify_weeks.py STATE_DIR 2026-11-16T00:00:00Z --json NEW_REPORT_OUTSIDE_STATE.json
./.venv/bin/python -I -B docs/research/btc_eth_forward_experiment_20261112/freeze_baseline_a.py STATE_DIR 2026-11-16T00:00:00Z --json NEW_BASELINE_OUTSIDE_STATE.json
```

These are invocation forms, not permission to run a job or freeze the study. Baseline --now supplies an explicitly
declared diagnostic as-of timestamp; generated_utc remains actual tool execution time. Existing destinations refuse;
choose a NEW artifact path, never replace a prior baseline. Invalid source data refuses rather than editing it.

The two saved CLI artifacts here concern ONLY historical October records, frozen=False, not actual November A.
First new-window output is still future. Tonight's tracker/criteria and R10 STOPPED remain unchanged.

What could overturn source acceptance: independent counterexamples, changed bound code/inputs, unsupported older
schema or missing authentic future records. No host/cost/actual fills/financial viability established.

What do I know that could change the owner's decision that I have not yet said?
This now provides an auditable record assembler and timing diagnostic, not automatic experiment certification.
Missing genuine November observations still cannot be repaired by this code or by reusing October's output.
