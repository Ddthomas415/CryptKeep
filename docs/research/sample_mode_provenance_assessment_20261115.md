# Sample-mode provenance (active backlog 21; patches 0032-0034; queue Q23; 2026-11-15T19:36Z)

Question: does the simulation depend on the three "not in code" rev88 patches (0032 sample-OHLCV short run gets its own
state dir; 0033 sample snapshots not returned to research readers; 0034 fills carry sample-label origin fields)?
Read: `strategy_runner.py` 771-772, 938-950; `signal_input_capture.py` 639-641; `paper_evidence_qualification.py`
134-137, 179-182; `_executor_submit.py` 213; `run_group_a_quote_publisher.py` 27-31; `group_a_account_units.py` 55-72.
Nothing run.

## Finding: the simulation is insulated from sample mode by construction; the patches address the ES/live evidence path
| Guard | Where | Effect |
|---|---|---|
| Publisher refuses sample mode | `run_group_a_quote_publisher.py` 30: `"CBP_USE_SAMPLE_OHLCV" in os.environ` → `invalid_publisher_environment` | the quote source cannot be sample-fed, whatever the value |
| Account units start with `env -i` and an explicit list | `group_a_account_units.py` 55-72: no `CBP_USE_SAMPLE_OHLCV`; `CBP_STRATEGY_SIGNAL_SOURCE=public_ohlcv_1h` | the runner's sample branch (`_sample_ohlcv_env_enabled`, 771) is unreachable inside a unit |
| Decision record names its source | `signal_input_capture.py` 639-641 (`public_ohlcv`/`sample_ohlcv`/`unknown`) and the record's `signal_source` | replay can prove the source per decision |
| Fills carry `ohlcv_sample_mode` | `_executor_submit.py` 213 | the field 0034 wanted exists on the paper fill path; qualification refuses fills without an explicit non-sample value (`paper_evidence_qualification.py` 179-182) |
Residual (not simulation): 0032's separate state dir for sample short runs and 0033's reader filter concern the ES
daily-trend research path and `services/analytics` readers; the CI step that runs a 10-second ES campaign on every push
(ci_ignored_tests_audit, `|| true`) is the one place sample/public mixing could still reach a research reader. LOW.

## Disposition
Active 21: not a simulation dependency; leave OPEN for the research path at LOW, or close with a one-line reader test
(0033) when ES research resumes. No commissioning action. No change to PROJECT_STATE item ordering.
