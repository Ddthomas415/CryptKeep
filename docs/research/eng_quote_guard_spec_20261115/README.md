# Backlog item 29: live market-quality guard defaults fail closed. Specification and fail-before evidence (Claude, 2026-11-15, queue Q4)

Status: investigation and specification complete; tests drafted in isolation and executed against current code
(6 of 8 proposed cases fail today, as intended for fail-before). Not wired into `tests/`, not applied to the live
path; implementation and independent review need the owner's approval (task card B). Bot relation: BOT_RULES.

## What the code does today (SHOWN, `services/risk/market_quality_guard.py`, read whole, 129 lines)
- Defaults when no `market_quality_guard` block is configured (lines 30-35): enabled, `max_tick_age_sec 600`,
  `max_spread_bps 500` (5%), `require_bid_ask False`, `block_when_unknown False`.
- Consequences on the live path (`live_intent_consumer.py` 332-342 calls `check` and rejects on `ok False`): with
  defaults, a live intent passes when there is **no quote at all** (lines 64-67, `ok True, reason no_quote_data`), when
  **bid or ask is missing** (78-79 only applies with `require_bid_ask`), when the **quote has no timestamp** (`ts_ms 0`
  skips the staleness test, lines 69-72 and 106), when the **spread is 1%** (under the 5% cap), and when the price is
  unusable (90-93). Garbage thresholds already fail closed (52-61); a guard exception is treated as rejection by the
  consumer (334-338). The paper engine uses the same `check` (`paper_engine.py` 15).
- A strict template already exists and is tested: `config/templates/market_quality_strict.yaml` (`block_when_unknown
  true, require_bid_ask true, max_spread_bps 50, max_tick_age_sec 120`, tighter per-symbol caps), with
  `tests/test_market_quality_strict_template.py`. Its header says "the code defaults remain permissive until one
  observed no-storm cycle is accepted" (a July condition never recorded as met).

## Specification (one module, no call-site change)
1. In `_cfg()`, choose the default set by mode: if `execution.live_enabled` is true in the loaded config, defaults are
   the strict template's values (`block_when_unknown True, require_bid_ask True, max_spread_bps 50, max_tick_age_sec 120`);
   otherwise today's values. Explicit keys still override, except as in 3.
2. Treat a quote with no usable timestamp (`ts_ms` missing or 0) as stale (`reason stale_tick`), in every mode.
   Today it is exempt from the age test (same class as BA-53 in `core/price_aggregator`).
3. Opt-out key `market_quality_guard.legacy_permissive: true` restores today's defaults for research/paper
   configurations; it is ignored (with a logged warning once) when `execution.live_enabled` is true, so live cannot opt
   out by configuration.
4. The returned payload gains `"mode": "strict"|"legacy"` so status files and evidence show which defaults applied.
5. No change to the per-symbol thresholds, the enabled flag, the paper engine's use, or the consumer's rejection
   handling. The simulation profiles are unaffected: they set `require_fresh_snapshot_quotes` and the paper engine's
   own snapshot gate, and `live_enabled false` keeps legacy defaults there unless the owner wants strict in paper too.

## Fail-before evidence (SHOWN, executed 2026-11-15T19:0xZ, `test_quote_guard_strict_defaults_draft.py`, isolated:
config loader and tick reader replaced in-process, no file or network)
| Case (live enabled unless stated) | Expected after | Current code |
|---|---|---|
| no quote, no config | refused | **passes** (`no_quote_data`) |
| bid present, ask missing | refused | **passes** |
| quote with `ts_ms 0` | refused (stale) | **passes** |
| spread 1% | refused | **passes** |
| bid/ask 0, last None | refused | **passes** (`no_usable_price`) |
| fresh tight quote | passes | passes |
| paper, `legacy_permissive`, no quote | passes | passes |
| live, `legacy_permissive`, no quote | refused | **passes** |
6 fail / 2 pass today. The draft replaces module globals directly so it runs without pytest here; the real tests
should use `monkeypatch` on `market_quality_guard.load_user_yaml` and `get_best_bid_ask_last` as the existing
template test does, and be added to `tests/test_market_quality_guard.py`.

## Risk and review
Live order path: HIGH trigger under AGENTS.md; independent review required; no activation of any live setting is
implied by the change (it only changes what a live-enabled configuration gets by default). Existing paper behaviour
is unchanged. Prior work: backlog 29 text; the strict template and its tests (July); CP-01; LP session 1; BA-53.
