# `docs/CORE.md` currency check (hygiene 17; queue Q26; 2026-11-15T19:5xZ)

`docs/CORE.md` is dated 2026-07-03 and lists 13 core surfaces, pinned by `tests/test_operational_core_scope.py`.
Checked (import grep, not run) which `services/` packages the simulation entrypoints import directly:
`run_strategy_runner` → execution, logging; `run_paper_engine` → execution; `run_group_a_quote_publisher` → control,
market_data; `run_group_a_alert` → alerts, control; `refresh_market_rules` → markets. One level down (strategy runner,
paper engine, cash entry, paper runner, Group A modules): execution 22, market_data 14, control 14, strategies 13,
risk 9, os 4, markets 4, admin 4, security 2, logging 2, validation 1, live_router 1, alerts 1.

## Drift found
| Package | Used by the simulation for | In CORE.md? |
|---|---|---|
| `services/markets/` | market-rules cache (`rules.py`, `fetch_coinbase_ccxt.py`): the sizer's only metadata source; blocker #1 lives here | no |
| `services/alerts/` | R3 alert supervisor (`run_group_a_alert.py`) | no |
| `services/os/` | `data_dir()`: every state path under `CBP_STATE_DIR` | no |
| `services/logging/` | component logging for units | no |
| `services/validation/`, `services/live_router/` | imported by the runner path (live_router: one import, live boundary) | no |
| `services/audit/` | backup artifact secret scan (R10 bundle) | no |
Fifty-five `services/` packages exist; CORE.md names nine of them plus storage/scripts/dashboard/config. The quarantine
policy says each non-core surface gets an explicit state; none of the six above has one, and four of them are on the
simulation's critical path.

## Disposition (owner/Codex; doc change + guard-test update)
Add `services/markets/`, `services/alerts/`, `services/os/`, `services/logging/` to "Current Core" with one-line roles,
classify `services/audit/` as core (backup) and `services/validation/`, `services/live_router/` as `compatibility`
or `core` after Codex confirms the import is load-bearing; update `test_operational_core_scope.py`'s pinned list in
the same change (the test would otherwise fail). Hygiene 17 stays OPEN until then. No runtime effect.
