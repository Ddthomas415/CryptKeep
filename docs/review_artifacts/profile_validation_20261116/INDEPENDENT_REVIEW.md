# Nine Group A profiles — independent validation (milestone step 3; owner decision 2 of 2026-11-16). Claude, 2026-11-16T15:2xZ

Scope: offline, against HEAD cbbe9265f source; no fetch (socket connect disabled in the validator), no database
created, no account state touched. Tool: `validate_profiles.py` (this folder); output `validation.json`.

| Check | Result |
|---|---|
| Profile bytes equal the sealed candidate (`paper_profile_candidate_20261114/SOURCE_SHA256SUMS`) | PASS, 9/9 |
| Provisioning parser (`refresh_market_rules._paper_target`, strict YAML, `_paper_only` policy, single-account, symbol scope) accepts each profile with its own `<ASSET>-USD` and resolves `<state>/data/execution.sqlite` | PASS, 9/9 |
| Same parser refuses a symbol outside the account (`symbol_outside_account_scope`) | PASS, 9/9 |
| No `execution.sqlite` created by validation (refusal happens before any write) | PASS, 9/9 |
| Profiles differ from breakout-default-btc only in `strategy_runner.symbols` and the strategy identity keys (`strategy_id`, `strategy_name`, `strategy_preset`, `paper_trading.strategy_id`) | PASS |
| Live/secret keys: `execution.live_enabled: false`, `live_execution.armed: false`, `use_ccxt_fallback: false` (both sections); no credential-named key present | PASS |
| Candidate source seal vs current source | 13 OK / **2 drifted**: `storage/paper_trading_sqlite.py` and `services/strategies/presets.py` changed after the candidate's acceptance (2026-11-14T12:02Z). Both current hashes equal later accepted increments: currency repair (`paper_account_currency_20261114`, 12:19Z) and exit-variant presets (`exit_unblocked_variants_20261114`). Expected, not a defect. |

Limits (named): the candidate's own pytest suite (`test_profiles.py`: loader guards, cash carry-forward, fresh-account
sizing) was accepted against the pre-drift source and has **not been re-run on current source** — VM has no pytest;
command for the Mac: `./.venv/bin/python -B -m pytest -q docs/review_artifacts/paper_profile_candidate_20261114/test_profiles.py`.
The engine-side corrupt-profile case remains T4. My first validator run reported "own: False" for all nine because
the validator expected `BTC/USD`; the parser's canonical form is `BTC-USD` — validator bug, fixed and re-run; the
profiles were never at fault.
Verdict: profiles VALIDATED for provisioning (step 3, offline half); re-run of `test_profiles.py` on current source
outstanding before the smoke run.
