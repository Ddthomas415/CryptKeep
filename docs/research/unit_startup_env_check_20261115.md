# Entrypoint startup under `env -i` (queue Q39; 2026-11-15T20:2xZ; read-only)

Question: when the account units start `scripts/run_strategy_runner.py run` / `run_paper_engine.py run` with the
explicit environment from `group_a_account_units.py` (PATH, CBP_STATE_DIR, CBP_COMPONENT_VENUE, CBP_COMPONENT_SYMBOLS,
CBP_LOG_COMPONENT, plus the strategy variables) and nothing else, does anything read ambient state?

| Read | Where | Under the unit | Note |
|---|---|---|---|
| state root | `app_paths.state_root` 42-55: `CBP_STATE_DIR` override, else frozen user dir, else `<repo>/.cbp_state` | the override is set → all runtime/data/config paths resolve under the account's state dir | sound; a unit started **without** `CBP_STATE_DIR` would silently use the release tree's `.cbp_state` (ProtectSystem=strict makes that fail on first write, which is the right failure) |
| `user.yaml` | `config_editor.CONFIG_PATH = config_dir()/user.yaml` | the account's profile (`AssertPathExists`) | BA-60 for the non-strict loaders |
| `.env` files | none of strategy_runner, paper_runner, paper_engine, app_paths, config_editor, `_bootstrap` import dotenv or read `.env` | — | sound |
| cwd | `WorkingDirectory=<release>`; `_bootstrap` adds the repo root from `__file__`, not cwd | — | sound; outcomes file issue was 0067 (accepted) |
| HOME | not read by the entrypoints; `ProtectHome=yes` | — | sound |
| strategy runner kernel pre-check | `run_strategy_runner._kernel_pre_check` → `deployment_stage.get_current_stage` (reads the strategy's stage record under the state dir); **on any exception: "allowing runner start", `kernel_unavailable:fail_open`** | a fresh account has no stage record → the record defaults to PAPER (109-111), so the pre-check passes; an unreadable record also passes | **BA-69 (LOW):** fail-open pre-check. Consequence: SAFE_DEGRADED cannot be relied on to stop a unit from starting if its record is unreadable. Not a simulation gate (the simulation's stop authority is R2, not the stage machine); listed because BA-56 (runner stage check fails open) is the same family. |
| other `CBP_*` read by the runner | 19 variables (list in the check command); all optional with defaults; `CBP_USE_SAMPLE_OHLCV` absent → public path; `CBP_CAPTURE_RUNNER_DECISIONS=1` set by the unit → R6 journal on | — | the unit sets the five that matter; the rest default |
| glibc loader variables | `UnsetEnvironment=` list in the fragment | cleared | sound |

Conclusion: the entrypoints are env-only under the unit; no ambient config, dotenv, cwd or HOME dependency found by
reading. One LOW row (BA-69) added to the audit; no change to the readiness route.
