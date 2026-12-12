"""AFC-004 A-1: Coinbase four-leg EUR/USD currency cycle measured on archived E1 order books (no new data).
Books: E1 v5 product_book snapshots (limit 50 levels) for BTC-EUR, BTC-USD, ETH-EUR, ETH-USD at T0, A (T0+2 s), T1 (T0+1 h),
2026-12-03..12-12. Cycles start and end in EUR:
  D1: EUR->BTC (BTC-EUR asks) ->USD (BTC-USD bids) ->ETH (ETH-USD asks) ->EUR (ETH-EUR bids)
  D2: EUR->ETH (ETH-EUR asks) ->USD (ETH-USD bids) ->BTC (BTC-USD asks) ->EUR (BTC-EUR bids)
Taker: walk each book level by level at EUR 100 and EUR 1,000 start; fee charged on every leg (multiplicative, compounded).
Maker (conditional): every leg rests at its own touch (buy at best bid, sell at best ask) and fills fully; fee per leg.
Also: mid-price parity deviation = (BTCUSD/BTCEUR)/(ETHUSD/ETHEUR) - 1 (implied EUR/USD inconsistency, no spreads).
Usage: python3 -I -B a1_cycle.py BOOK_ROOT OUT_JSON"""
import json, os, sys, glob, datetime as dt

root, out = sys.argv[1], sys.argv[2]
TAKER, MAKER = 0.0050, 0.0025          # observed Coinbase account tier, 2026-10-08 (research/coinbase_fee_observation_20261008.json)
P = ("BTC-EUR", "BTC-USD", "ETH-EUR", "ETH-USD")

def load(day, prod, tag):
    fs = glob.glob(os.path.join(root, day, prod, f"*_book_{tag}.body"))
    if len(fs) != 1: return None
    b = json.load(open(fs[0])); pb = b["pricebook"]
    m = json.load(open(fs[0][:-5] + ".json"))
    bids = [(float(x["price"]), float(x["size"])) for x in pb["bids"]]
    asks = [(float(x["price"]), float(x["size"])) for x in pb["asks"]]
    return {"bids": bids, "asks": asks, "time": pb.get("time"), "request_ns": m.get("request_ns"), "receipt_ns": m.get("receipt_ns")}

def buy(book, quote_amt):
    """spend quote_amt (quote ccy) on asks; returns base received or None if depth insufficient"""
    got, left = 0.0, quote_amt
    for px, sz in book["asks"]:
        take = min(left, px * sz); got += take / px; left -= take
        if left <= 1e-12: return got
    return None

def sell(book, base_amt):
    got, left = 0.0, base_amt
    for px, sz in book["bids"]:
        take = min(left, sz); got += take * px; left -= take
        if left <= 1e-15: return got
    return None

def cycle(b, d, eur, fee):
    f = 1 - fee
    if d == "D1":
        x = buy(b["BTC-EUR"], eur);      x = x and x * f
        x = x and sell(b["BTC-USD"], x); x = x and x * f
        x = x and buy(b["ETH-USD"], x);  x = x and x * f
        x = x and sell(b["ETH-EUR"], x); x = x and x * f
    else:
        x = buy(b["ETH-EUR"], eur);      x = x and x * f
        x = x and sell(b["ETH-USD"], x); x = x and x * f
        x = x and buy(b["BTC-USD"], x);  x = x and x * f
        x = x and sell(b["BTC-EUR"], x); x = x and x * f
    return None if x is None else x / eur - 1

def maker_cycle(b, d, fee):
    bb = lambda p: b[p]["bids"][0][0]; aa = lambda p: b[p]["asks"][0][0]; f = 1 - fee
    if d == "D1":   # buy BTC@BTC-EUR bid, sell BTC@BTC-USD ask, buy ETH@ETH-USD bid, sell ETH@ETH-EUR ask
        r = (1 / bb("BTC-EUR")) * aa("BTC-USD") * (1 / bb("ETH-USD")) * aa("ETH-EUR")
    else:
        r = (1 / bb("ETH-EUR")) * aa("ETH-USD") * (1 / bb("BTC-USD")) * aa("BTC-EUR")
    return r * f ** 4 - 1, r - 1

def depth_eur(b, prod, side, bps):
    """notional within bps of touch, in quote ccy"""
    lv = b[prod]["asks" if side == "ask" else "bids"]; t = lv[0][0]
    lim = t * (1 + bps / 1e4) if side == "ask" else t * (1 - bps / 1e4)
    return sum(p * s for p, s in lv if (p <= lim if side == "ask" else p >= lim))

rows, missing = [], []
for day in sorted(os.listdir(root)):
    if not day.startswith("2026-"): continue
    for tag in ("T0", "A", "T1"):
        b = {p: load(day, p, tag) for p in P}
        if any(v is None for v in b.values()):
            missing.append(f"{day} {tag}: " + ",".join(p for p, v in b.items() if v is None)); continue
        mid = {p: (b[p]["bids"][0][0] + b[p]["asks"][0][0]) / 2 for p in P}
        req = [b[p]["request_ns"] for p in P]; rec = [b[p]["receipt_ns"] for p in P]
        times = [dt.datetime.fromisoformat(b[p]["time"].replace("Z", "+00:00")).timestamp() for p in P]
        r = {"day": day, "tag": tag, "book_time_skew_ms": (max(times) - min(times)) * 1e3,
             "request_spread_ms": (max(req) - min(req)) / 1e6, "receipt_spread_ms": (max(rec) - min(rec)) / 1e6,
             "parity_dev_bps": ((mid["BTC-USD"] / mid["BTC-EUR"]) / (mid["ETH-USD"] / mid["ETH-EUR"]) - 1) * 1e4,
             "spread_bps": {p: (b[p]["asks"][0][0] / b[p]["bids"][0][0] - 1) * 1e4 for p in P},
             "depth_quote_10bps": {p: {"bid": depth_eur(b, p, "bid", 10), "ask": depth_eur(b, p, "ask", 10)} for p in P},
             "levels_notional_quote": {p: {"bid": sum(x * y for x, y in b[p]["bids"]), "ask": sum(x * y for x, y in b[p]["asks"])} for p in P}}
        for d in ("D1", "D2"):
            for eur in (100, 1000):
                g = cycle(b, d, eur, 0.0); n = cycle(b, d, eur, TAKER)
                r[f"taker_{d}_{eur}_gross_bps"] = None if g is None else g * 1e4
                r[f"taker_{d}_{eur}_net_bps"] = None if n is None else n * 1e4
            mn, mg = maker_cycle(b, d, MAKER)
            r[f"maker_{d}_gross_bps"], r[f"maker_{d}_net_bps"] = mg * 1e4, mn * 1e4
        rows.append(r)

def stat(k):
    v = [x[k] for x in rows if x.get(k) is not None]
    return {"n": len(v), "min": min(v), "max": max(v), "mean": sum(v) / len(v), "n_positive": sum(1 for z in v if z > 0)} if v else {"n": 0}
keys = [k for k in rows[0] if k.endswith("_bps") and k != "spread_bps"] + ["book_time_skew_ms", "request_spread_ms", "receipt_spread_ms"]
res = {"generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "fees": {"taker": TAKER, "maker": MAKER},
       "taker_hurdle_bps_compounded_4_legs": ((1 / (1 - TAKER) ** 4) - 1) * 1e4,
       "maker_hurdle_bps_compounded_4_legs": ((1 / (1 - MAKER) ** 4) - 1) * 1e4,
       "n_snapshot_sets": len(rows), "missing": missing, "summary": {k: stat(k) for k in keys}, "rows": rows}
json.dump(res, open(out, "w"), indent=1)
print(json.dumps({k: res[k] for k in ("n_snapshot_sets", "missing", "taker_hurdle_bps_compounded_4_legs", "maker_hurdle_bps_compounded_4_legs")}))
for k, v in res["summary"].items(): print(k, {a: (round(b, 3) if isinstance(b, float) else b) for a, b in v.items()})
