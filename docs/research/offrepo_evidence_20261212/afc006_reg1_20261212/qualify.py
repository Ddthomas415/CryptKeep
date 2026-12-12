"""REG-1 data qualification: counts and coverage only. Computes no returns after the signal day,
no portfolio and no performance. Reuses NEAR-1 Panel/features (eligibility uses days <= signal Sunday)."""
import sys, json, math, datetime as dt, numpy as np
sys.path.insert(0, "/home/claude/near1/code")
import near1 as N
P = N.Panel("/home/claude/near1/data/candles/candles")
prod2ids, snaps = N.cmc_mcap_lookup("/home/claude/near1/data/cmc", "/home/claude/near1/data/cmc/identity_map.json")
sd = np.array([s[0] for s in snaps])
weeks = N.build_weeks(P)
a0, a1 = N.dnum(dt.date(2021,12,13)) - P.D0, N.dnum(N.STAGE_A_END) - P.D0
b0, b1 = N.dnum(N.STAGE_B_START) - P.D0, N.dnum(N.STAGE_B_END) - P.D0
CONT = [("RNDR-USD","RENDER-USD"),("MATIC-USD","POL-USD")]
rows = []
for k, m in weeks:
    if not (a0 <= m <= a1 or b0 <= m <= b1): continue
    feats, _, _ = N.features(P, k)
    d = N.ddate(P.D0 + k)
    out = {"sunday": str(d), "stage": "A" if m <= a1 else "B", "eligible": len(feats)}
    for lagname, side, off in (("same_sunday", "right", 0), ("prior_week", "left", 0)):
        j = int(np.searchsorted(sd, d, side=side)) - 1
        snap = snaps[j][1] if j >= 0 else {}
        mc = {p: N.mcap_for(prod2ids, snap, p) for p in feats}
        has = [p for p in feats if mc[p] and feats[p].get("rev7") is not None]
        n = len(has)
        out[lagname] = {"snap": str(sd[j]) if j >= 0 else None, "lag_days": (d - sd[j]).days if j >= 0 else None,
                        "n_mcap_rev7": n, "min_decile": n // 10, "unmapped_or_nomcap": len(feats) - sum(1 for p in feats if mc[p])}
    out["rev7_missing"] = sum(1 for f in feats.values() if f.get("rev7") is None)
    out["continuation_both"] = [a for a, b in CONT if a in feats and b in feats]
    rows.append(out)
def summ(stage, lag):
    r = [x for x in rows if x["stage"] == stage]
    n = [x[lag]["n_mcap_rev7"] for x in r]
    return {"weeks": len(r), "n_min": min(n), "n_median": float(np.median(n)), "n_max": max(n),
            "weeks_n_ge_30": sum(v >= 30 for v in n), "weeks_n_ge_20": sum(v >= 20 for v in n),
            "weeks_min_decile_ge_3": sum(v // 10 >= 3 for v in n), "weeks_min_decile_ge_2": sum(v // 10 >= 2 for v in n),
            "first_week_n_ge_30": next((x["sunday"] for x in r if x[lag]["n_mcap_rev7"] >= 30), None),
            "elig_median": float(np.median([x["eligible"] for x in r])),
            "nomcap_share_median": float(np.median([x[lag]["unmapped_or_nomcap"] / x["eligible"] for x in r])),
            "lag_days_set": sorted(set(x[lag]["lag_days"] for x in r))}
res = {"rows": rows, "summary": {f"{s}_{l}": summ(s, l) for s in "AB" for l in ("same_sunday", "prior_week")},
       "total_weeks": len(rows), "weeks_with_continuation_double": sum(1 for x in rows if x["continuation_both"])}
json.dump(res, open("/home/claude/reg1q/qualification.json", "w"), indent=1)
print(json.dumps(res["summary"], indent=1)); print("total", res["total_weeks"], "cont", res["weeks_with_continuation_double"])
