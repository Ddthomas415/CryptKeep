"""Bind the public refresh response to the exact cache row used by the paper runner."""
import json
import math
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def validate(refresh, db, rules, evidence, since, now, ttl):
    require(refresh.get("scope") == "paper_cache_provisioning" and refresh.get("ok") is True
            and refresh.get("exec_db") == str(db), "not_this_successful_refresh")
    rows = refresh.get("results")
    require(isinstance(rows, list) and len(rows) == 1 and isinstance(rows[0], dict), "wrong_result_count")
    row = rows[0]
    require(row.get("symbol") == row.get("native") == "BTC-USD" and row.get("active") is True
            and row.get("ok") is True and row.get("consecutive_failures") == 0, "invalid_refresh_result")
    stamp, success = evidence["updated_ts"], row.get("last_success_ts")
    require(all(number(x) for x in (stamp, success, since, now))
            and since <= stamp <= success <= now and now - stamp <= ttl, "old_or_future_refresh")
    require(row.get("updated_ts") == stamp and row.get("rules_sha256") == evidence["sha256"], "cache_changed")
    require(rules.active is True and rules.venue == "coinbase"
            and rules.native_symbol == rules.canonical_symbol == "BTC-USD", "wrong_rules")
    require(all(number(x) and x > 0 for x in (rules.qty_step, rules.price_tick)), "invalid_precision")
    # Frozen cash sizing consumes both minima, including explicit zero (no minimum).
    require(all(number(x) and x >= 0 for x in (rules.min_qty, rules.min_notional)), "invalid_minimum")


def main():
    from scripts.refresh_market_rules import _paper_target
    from services.execution.paper_cash_entry import _cached_rules
    from services.markets.rules import DEFAULT_TTL_S
    db, _ = _paper_target(Path(os.environ["CBP_STATE_DIR"]), "coinbase", "BTC-USD")
    now = time.time()
    rules, evidence = _cached_rules("coinbase", "BTC/USD", datetime.fromtimestamp(now, timezone.utc).isoformat(), cache_path=db)
    validate(json.loads(sys.argv[2]), db, rules, evidence, float(sys.argv[1]), now, DEFAULT_TTL_S)
    print(json.dumps({"ok": True, "symbol": "BTC-USD", **evidence}))


if __name__ == "__main__":
    main()
