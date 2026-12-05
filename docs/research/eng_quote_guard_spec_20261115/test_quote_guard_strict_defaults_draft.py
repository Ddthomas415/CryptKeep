"""DRAFT fail-before tests for backlog item 29 (live market-quality guard defaults fail closed). NOT in tests/.
Runs standalone: python3 -I <this file> <repo root>   (prints which cases FAIL on current code = the before state).
Isolation: the guard's config loader and tick reader are replaced in-process; no file, config, network or live path
is touched. Claude (Cowork), 2026-11-15, queue Q4."""
import sys, time
sys.path.insert(0, sys.argv[1])
from services.risk import market_quality_guard as g

RESULTS = []

def case(name, cfg, quote, expect_ok, live_enabled=True):
    g.load_user_yaml = lambda: {"market_quality_guard": cfg, "execution": {"live_enabled": live_enabled}}
    g.get_best_bid_ask_last = lambda venue, sym: quote
    out = g.check("coinbase", "BTC/USD")
    ok = bool(out.get("ok")) == expect_ok
    RESULTS.append((name, ok, out.get("reason")))

NOW_MS = int(time.time() * 1000)
# Proposed strict defaults with NO guard config present (live enabled): all of these should REFUSE after the change.
case("live_default_no_quote_refused",          {}, None, expect_ok=False)
case("live_default_missing_ask_refused",       {}, {"bid": 100.0, "ask": None, "last": 100.0, "ts_ms": NOW_MS}, expect_ok=False)
case("live_default_no_timestamp_refused",      {}, {"bid": 100.0, "ask": 100.1, "last": 100.05, "ts_ms": 0}, expect_ok=False)
case("live_default_wide_spread_1pct_refused",  {}, {"bid": 100.0, "ask": 101.0, "last": 100.5, "ts_ms": NOW_MS}, expect_ok=False)
case("live_default_bad_price_refused",         {}, {"bid": 0.0, "ask": 0.0, "last": None, "ts_ms": NOW_MS}, expect_ok=False)
# A good quote still passes.
case("live_default_fresh_tight_quote_passes",  {}, {"bid": 100.0, "ask": 100.02, "last": 100.01, "ts_ms": NOW_MS}, expect_ok=True)
# Explicit opt-out is honoured only when live is NOT enabled.
case("paper_optout_no_quote_passes",           {"legacy_permissive": True}, None, expect_ok=True, live_enabled=False)
case("live_optout_ignored_no_quote_refused",   {"legacy_permissive": True}, None, expect_ok=False, live_enabled=True)

if __name__ == "__main__":
    bad = [r for r in RESULTS if not r[1]]
    for name, ok, reason in RESULTS:
        print(("PASS " if ok else "FAIL ") + name + "  reason=" + str(reason))
    print(f"{len(RESULTS)-len(bad)} pass / {len(bad)} fail (fail = current code does not meet the proposed contract)")
