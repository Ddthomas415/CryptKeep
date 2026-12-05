# CI ignored-tests audit (hygiene item 22; queue Q22; 2026-11-15T19:35Z)

Read: `.github/workflows/ci.yml`, `ci-ignored-tests.yml`, `Makefile` 491-497, `docs/CI_IGNORED_TEST_POLICY.md`,
`tests/test_ci_ignored_tests_policy.py` (exists), skip markers across `tests/`. Nothing run.

## Finding: the item is closed in substance; two residual gates are opt-out by environment, not by `--ignore`
| Check | Result |
|---|---|
| Required CI pytest step | `python -m pytest tests/ -q --tb=short` (ci.yml 104): no `--ignore`, no `--deselect`; the four former files are in the normal suite as the policy says |
| `ci-ignored-tests.yml` | `workflow_dispatch` only; runs the same four files; harmless duplicate |
| Guard | `tests/test_ci_ignored_tests_policy.py` present (not run here) |
| Environment-gated skips | `test_companion_installed_cli_interfaces.py` (whole module) needs `CRYPTKEEP_SYNTHETIC_CLI_CHECK=1`; `test_companion_memory_persistence.py` needs `CBP_TEST_MEMORY_PERSISTENCE=1`. Neither variable is set in any workflow, so both are permanently skipped in CI. Both are companion/dashboard, not simulation paths. |
| Platform skips | three `skipif(sys.platform ...)` and one `mkfifo` guard: legitimate |
| Soft-fail steps in required CI | `mypy ... \|\| true` (ci.yml 97) and `timeout 60 python scripts/run_es_daily_trend_paper.py \|\| true` (138): type errors and an ES paper campaign failure cannot fail CI. The ES step runs a 10-second campaign in CI on every push (public market data) — a market-data run that the owner's directive would not permit an agent to start by hand, running automatically in CI. |

## Disposition
- Hygiene 22: CLOSE (policy and guard in place; no permanent `--ignore`). Record the two env-gated modules as the
  residual "optional slice" in the policy doc (one-line edit, owner/Codex).
- New, LOW: the two `|| true` steps. Recommend `mypy` be made non-blocking explicitly via `continue-on-error: true` with
  its output as an artifact (same effect, visible), and the ES 10-second campaign step be moved to `nightly.yml` or
  gated behind `workflow_dispatch`, because it fetches market data on every push and cannot fail. Not a simulation gate.
