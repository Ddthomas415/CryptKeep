"""AFC-004 B-1: Coinbase-Kraken BTC/USD discrepancies from the archived research collector (no new data).
Source: .cbp_state/data/crypto_edge_research.sqlite, table quote_snapshots, source='live_public' only (the six
'sample_bundle' fixture rows dated 2026-03-18 are excluded). A pair = Coinbase and Kraken rows with the same capture_ts.
Directions: CB->KR = buy at Coinbase ask, sell at Kraken bid: (KR_bid / CB_ask - 1); KR->CB = (CB_bid / KR_ask - 1).
Top-of-book only (no Kraken sizes in the archive). Coinbase depth from order_book_snapshots (5 levels) at the same capture_ts.
Clusters: consecutive pairs (<= 15 min apart) above a threshold. Usage: python3 -I -B b1_xvenue.py DB OUT_JSON"""
import sqlite3, json, sys, datetime as dt
db, out = sys.argv[1], sys.argv[2]
c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
q = """select a.capture_ts, a.bid, a.ask, b.bid, b.ask from quote_snapshots a join quote_snapshots b
       on a.capture_ts=b.capture_ts and a.symbol=b.symbol where a.venue='coinbase' and b.venue='kraken'
       and a.symbol='BTC/USD' and a.source='live_public' and b.source='live_public' order by a.capture_ts"""
pairs = [(dt.datetime.fromisoformat(t), cb_b, cb_a, kr_b, kr_a) for t, cb_b, cb_a, kr_b, kr_a in c.execute(q)
         if None not in (cb_b, cb_a, kr_b, kr_a)]
excluded = c.execute("select count(*) from quote_snapshots where source!='live_public'").fetchone()[0]
ob = {}
for t, depth, bb, ba, payload in c.execute("select capture_ts, depth, best_bid, best_ask, payload_json from order_book_snapshots where venue='coinbase' and symbol='BTC/USD' and source='live_public'"):
    ob[t] = payload
TH = (0, 10, 25, 50, 75, 90, 100, 150)
dirs = {"CB_to_KR": [], "KR_to_CB": []}
for t, cb_b, cb_a, kr_b, kr_a in pairs:
    dirs["CB_to_KR"].append((t, (kr_b / cb_a - 1) * 1e4))
    dirs["KR_to_CB"].append((t, (cb_b / kr_a - 1) * 1e4))
# coverage
gaps = [(pairs[i][0] - pairs[i - 1][0]).total_seconds() for i in range(1, len(pairs))]
cov = {"n_pairs": len(pairs), "first": pairs[0][0].isoformat(), "last": pairs[-1][0].isoformat(),
       "excluded_non_live_rows": excluded, "median_interval_s": sorted(gaps)[len(gaps) // 2],
       "intervals_over_1h": sum(1 for g in gaps if g > 3600), "longest_gap_h": max(gaps) / 3600,
       "longest_gap_end": pairs[gaps.index(max(gaps)) + 1][0].isoformat(),
       "covered_hours_est": sum(min(g, 600) for g in gaps) / 3600,
       "span_hours": (pairs[-1][0] - pairs[0][0]).total_seconds() / 3600}
res = {"generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "coverage": cov, "directions": {}}
for d, v in dirs.items():
    vals = sorted(x for _, x in v)
    pct = lambda p: vals[min(len(vals) - 1, int(p * len(vals)))]
    rec = {"p50": pct(.5), "p90": pct(.9), "p99": pct(.99), "p999": pct(.999), "max": vals[-1], "min": vals[0],
           "max_at": max(v, key=lambda z: z[1])[0].isoformat(), "counts_above": {}, "clusters": {}}
    for th in TH:
        hit = [(t, x) for t, x in v if x > th]
        rec["counts_above"][th] = len(hit)
        cl, cur = [], None
        for t, x in hit:
            if cur and (t - cur["end"]).total_seconds() <= 900:
                cur["end"] = t; cur["n"] += 1; cur["max_bps"] = max(cur["max_bps"], x)
            else:
                if cur: cl.append(cur)
                cur = {"start": t, "end": t, "n": 1, "max_bps": x}
        if cur: cl.append(cur)
        rec["clusters"][th] = {"n_clusters": len(cl), "multi_snapshot_clusters": sum(1 for z in cl if z["n"] >= 2),
                               "top": [{"start": z["start"].isoformat(), "end": z["end"].isoformat(), "n": z["n"], "max_bps": round(z["max_bps"], 1)}
                                       for z in sorted(cl, key=lambda z: -z["max_bps"])[:8]]}
    res["directions"][d] = rec
# Coinbase depth at top qualifying snapshots (>= 25 bp either direction)
top = sorted([(t, x, d) for d, v in dirs.items() for t, x in v if x > 25], key=lambda z: -z[1])[:20]
res["coinbase_depth_at_largest"] = []
for t, x, d in top:
    p = ob.get(t.isoformat())
    if p:
        j = json.loads(p); side = j.get("asks") if d == "CB_to_KR" else j.get("bids")
        res["coinbase_depth_at_largest"].append({"t": t.isoformat(), "dir": d, "gap_bps": round(x, 1),
            "coinbase_side_levels": side[:5] if side else None})
    else:
        res["coinbase_depth_at_largest"].append({"t": t.isoformat(), "dir": d, "gap_bps": round(x, 1), "coinbase_side_levels": "no book snapshot at this capture_ts"})
res["n_book_snapshots"] = len(ob)
json.dump(res, open(out, "w"), indent=1, default=str)
print(json.dumps(cov, default=str))
for d, r in res["directions"].items():
    print(d, {k: round(r[k], 2) for k in ("p50", "p90", "p99", "p999", "max", "min")}, r["max_at"])
    print("  counts", r["counts_above"]); print("  clusters", {k: (v["n_clusters"], v["multi_snapshot_clusters"]) for k, v in r["clusters"].items()})
