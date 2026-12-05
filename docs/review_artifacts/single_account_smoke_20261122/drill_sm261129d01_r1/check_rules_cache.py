"""Run as the paper user with CBP_STATE_DIR set. Exit 0 only if the account's BTC-USD market-rules cache is
fresh (6 h TTL of services/markets/rules.py) AND usable: active, with min notional/qty, qty step and price tick."""
import json, os, sys, time
from pathlib import Path
state = Path(os.environ["CBP_STATE_DIR"])
from scripts.refresh_market_rules import _paper_target
from services.markets.cache_sqlite import is_fresh, get as cache_get
from services.markets.rules import DEFAULT_TTL_S
db, symbols = _paper_target(state, "coinbase", "BTC-USD")
row = {"exec_db": str(db), "symbols": symbols, "checked_at": time.time()}
fresh = bool(is_fresh(str(db), "coinbase", "BTC-USD", DEFAULT_TTL_S)) if db.exists() else False
rules = cache_get(str(db), "coinbase", "BTC-USD") if db.exists() else None
row.update(fresh=fresh, present=rules is not None)
if rules is not None:
    row.update(active=rules.active, min_notional=rules.min_notional, min_qty=rules.min_qty, qty_step=rules.qty_step, price_tick=rules.price_tick)
ok = fresh and rules is not None and rules.active and all(isinstance(v, (int, float)) and v > 0 for v in (rules.qty_step, rules.price_tick)) \
     and (rules.min_notional is not None or rules.min_qty is not None)
row["ok"] = bool(ok); print(json.dumps(row)); sys.exit(0 if ok else 1)
