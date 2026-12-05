# Config-load fail-closed inventory for the simulation entrypoints (substrate 2; queue Q25; 2026-11-15T19:4xZ)

Read, not run: `services/admin/config_editor.py` 22-39; `strategy_runner.py` 357-358, 1033, 1076, 1440;
`paper_runner.py` 359; `paper_engine.py` 83-120; `storage/paper_trading_sqlite.py` 213-250;
`scripts/run_group_a_quote_publisher.py` 25-31. Prior records checked: BA-04 (master read-only makes the engine refuse
orders on an unreadable config), BA-26/item 29 (market-quality guard fail-open defaults), O-163 / currency repair
2026-11-14.

| Entrypoint | Load | On corrupt or non-mapping `user.yaml` | Fail-closed? |
|---|---|---|---|
| strategy runner (`_cfg`, three other sites) | `load_user_yaml(strict=True)` | `ConfigLoadError` raised; process exits | yes |
| quote publisher | no config; env + policy only | n/a (refuses on env mismatch) | yes |
| paper runner (`run_forever`, 359) | `load_user_yaml()` non-strict | `{}` → venue/symbols from env (set by the unit) → continues | partial: it runs, but orders are fenced by `master_read_only` (BA-04) |
| paper engine (`PaperEngine.__init__` → `_cfg`, 84) | `load_user_yaml()` non-strict | `{}` → defaults `quote_currency "USDT"`, `starting_cash_quote 10000`, `fee_bps 7.5`, `slippage_bps 5`, `use_ccxt_fallback True`, `require_fresh_snapshot_quotes False`, no `group_b_guard`; then `_ensure_cash_initialized` → `initialize_account(10000, "USDT")` | **no, on first start only**: a fresh ledger is certified with USDT and 10,000 before any order is refused (`initialize_account` writes `quote_currency` when fresh, 245-248). Orders are refused afterwards (BA-04), but the ledger is now "not fresh" with the wrong currency; the currency repair deliberately added no migration, so the account needs state surgery (delete the state dir) before a correct profile can initialise it. |

## Finding BA-60 (LOW; first-start only; no runtime effect on a correctly provisioned account)
Consequence verified by reading: `paper_engine._cfg` defaults + `initialize_account` fresh-path write. Trigger needs a
corrupt (not missing: `AssertPathExists` covers missing) profile at the paper runner's first start. Fix (one line, Codex):
`load_user_yaml(strict=True)` in `paper_engine._cfg` and `paper_runner.run_forever`, matching the strategy runner; the
engine then never initialises a ledger from defaults. Test: corrupt `user.yaml` → `PaperEngine()` raises
`ConfigLoadError` and the ledger stays uninitialised. Commissioning relevance: add to the pack step-1 "profile
validation" row as a check the provisioning script performs (`refresh_market_rules.py --paper-state-dir` already
parses the profile strictly, so running it before first start is an existing guard).

Scope exclusions: dashboard and companion config loaders; the legacy `config/trading.yaml` path; `.env` precedence.
