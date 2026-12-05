# What the Group A profile approval activates (digest row 5 support; Stream C, queue Q51; 2026-11-16T00:5xZ)

Read: the nine candidate profiles (`paper_profile_candidate_20261114/profiles/*.yaml`, 31 lines each, identical except
strategy/asset), their tests (`test_profiles.py`: exact roster, disjoint state paths, loader guards, cash carry-forward,
fresh-account sizing, policy-mutation refusal), and the increment receipts. Nothing run.

| Increment (default-off today) | Profile key that turns it on | Receipt | Proof it is off without the profile |
|---|---|---|---|
| Available-cash sizing (`available_cash_v1`) | `strategy_runner.paper_entry_sizing: available_cash_v1` + `paper_trading` policy block (`enabled`, `quote_currency: USD`, `require_fresh_snapshot_quotes: true`, `use_ccxt_fallback: false`) | `paper_cash_sizing_20261113` | `test_configuration_resolves_only_explicit_opt_in_and_never_mutates_it` (`test_paper_cash_entry.py` 253) |
| Fresh-account currency certification | `paper_trading.quote_currency: USD`, `starting_cash_quote: 1000` on a fresh ledger | `paper_account_currency_20261114` | fresh-only path (`initialize_account` 213-250); legacy ledgers untouched |
| Outcomes under the state dir (0067) | none; path follows `CBP_STATE_DIR` | `paper_outcomes_0067_20261113` | cwd-relative only when unset (BA-44) |
| Fee at the account rate | `paper_trading.fee_bps: 50` (engine default 7.5) | profile receipt | engine `_cfg` default 7.5 |
| Public hourly candles, fresh-candle gate | `strategy_runner.signal_source: public_ohlcv_1h`, `require_fresh_hourly_candles: true` | R4 receipts (`paper_candle_freshness_r4_20261103`) | unit env sets `CBP_STRATEGY_SIGNAL_SOURCE`; sample path refused by the publisher |
Not activated by these profiles (confirmed by grep on the 31 lines): Group B (`group_b_selection` absent), exit-variant
presets (absent; default `False` literal per O-167), decision capture (env `CBP_CAPTURE_RUNNER_DECISIONS=1` from the
unit, not the profile), live keys (`execution.live_enabled: false`, `live_execution.armed: false`).

Consequence for the approval: approving the nine profiles turns on sizing + currency + fee + public-candle gating
together, and the first time they run together is the smoke run (route step 3 / pack step 1b). ED-002's sixteen-
account integration covered the runner side of this combination synthetically; the engine side (fee 50 bps against
cash sizing's fee-inclusive quantity) has `test_actual_paper_fill_charges_fees_and_next_budget_uses_remaining_cash`
(`test_paper_cash_entry.py` 218) at the unit level. No new finding; this closes the "profile approval is a bundle"
dependency (reconciliation section 2, item 6) with the list the pack needed.
