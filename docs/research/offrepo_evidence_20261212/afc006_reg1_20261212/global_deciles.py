"""Counts only: how Coinbase-eligible mapped coins would fall into CMC top-1000 global rank deciles (prior-week snapshot)."""
import sys, json, datetime as dt, numpy as np
sys.path.insert(0, "/home/claude/near1/code")
import near1 as N, os
P = N.Panel("/home/claude/near1/data/candles/candles")
prod2ids, _ = N.cmc_mcap_lookup("/home/claude/near1/data/cmc", "/home/claude/near1/data/cmc/identity_map.json")
wdir = "/home/claude/near1/data/cmc/cmc/weekly"; snaps = []
for fn in sorted(os.listdir(wdir)):
    rows = json.load(open(os.path.join(wdir, fn)))
    snaps.append((dt.date.fromisoformat(fn[:10]), {int(r[0]): (int(r[3]), float(r[6] or 0)) for r in rows}))
sd = np.array([s[0] for s in snaps]); q = json.load(open("qualification.json"))
empty, mins = [], []
for x in q["rows"]:
    d = dt.date.fromisoformat(x["sunday"]); k = N.dnum(d) - P.D0
    feats, _, _ = N.features(P, k)
    j = int(np.searchsorted(sd, d, side="left")) - 1; snap = snaps[j][1]
    dec = [0]*10
    for p in feats:
        rk = [snap[c][0] for c in prod2ids.get(p, ()) if c in snap and snap[c][1] > 0]
        if rk: dec[min(9, (min(rk)-1)//100)] += 1
    empty.append(sum(v == 0 for v in dec)); mins.append(dec)
print("weeks", len(empty), "median empty global deciles", float(np.median(empty)), "max", max(empty))
print("median count per global decile", [float(np.median([m[i] for m in mins])) for i in range(10)])
json.dump({"empty_global_deciles_per_week": empty, "counts": mins}, open("global_deciles.json","w"))
