"""AFC-005 data qualification: compare the original 24-month FINU-beta construction under two published vintages.
Data: producer release 2022-12 (zip timestamp 2023-02-21; ALFRED vintage 2023-02-23) and 2026-06 (zip 2026-08-05 =
ALFRED vintage 2026-08-05); Coinbase USD daily candles (existing archive). No portfolio returns are computed.
Construction (Colak et al. as described): for each coin and formation month m, regress monthly returns r_t,
t = m-24..m-1, on lagged one-month-ahead financial uncertainty FINU_{t-1} (h=1); require >= 12 consecutive monthly
returns ending at m-1. Terciles by count on beta. Risk-free not subtracted (identical for both vintages; noted).
Usage: python3 -I -B finu_vintage_compare.py CANDLE_DIR FIN_OLD.xlsx FIN_NEW.xlsx OUT_JSON"""
import json, os, sys, datetime as dt
import numpy as np, pandas as pd
from scipy.stats import spearmanr

cdir, f_old, f_new, out = sys.argv[1:5]
STABLE = {"USDC","USDT","DAI","PYUSD","EURC","GUSD","PAX","USDS","WBTC","CBETH","UST","TUSD","BUSD","USDP","FDUSD","EURT","GYEN","USD1"}

def finu(f):
    d = pd.read_excel(f, sheet_name="Financial Uncertainty")
    s = pd.Series(d["h=1"].values, index=pd.PeriodIndex(pd.to_datetime(d["Date"]), freq="M"))
    return s
A, B = finu(f_old), finu(f_new)
ov = A.index.intersection(B.index)
rev = {}
for lo in ("1960-07", "2014-01", "2017-01"):
    idx = ov[ov >= pd.Period(lo, "M")]
    a, b = A[idx], B[idx]
    rev[f"from_{lo}"] = {"n_months": int(len(idx)), "corr_levels": float(np.corrcoef(a, b)[0, 1]),
                         "corr_changes": float(np.corrcoef(a.diff().dropna(), b.diff().dropna())[0, 1]),
                         "mean_abs_diff": float((a - b).abs().mean()), "max_abs_diff": float((a - b).abs().max()),
                         "mean_level_old": float(a.mean()), "sd_old": float(a.std()), "sd_new": float(b.std()),
                         "max_abs_diff_month": str((a - b).abs().idxmax())}

# monthly returns from daily closes (last close within the final 3 days of each month)
rets, dvol = {}, {}
for fn in sorted(os.listdir(cdir)):
    if not fn.endswith(".json") or fn.startswith("_"): continue
    pid = fn[:-5]; base = pid.split("-")[0]
    if base in STABLE or "USD" in base: continue
    rows = json.load(open(os.path.join(cdir, fn)))
    if len(rows) < 60: continue
    df = pd.DataFrame(rows, columns=["t", "lo", "hi", "op", "cl", "vol"])
    df = df[(df.cl > 0)]
    df["d"] = pd.to_datetime(df.t, unit="s").dt.tz_localize(None)
    df = df.sort_values("d").set_index("d")
    me = df.groupby(df.index.to_period("M")).apply(lambda g: g.cl.iloc[-1] if g.index[-1].day >= g.index[-1].days_in_month - 2 else np.nan)
    r = me / me.shift(1) - 1
    r[~(me.shift(1).notna() & me.notna())] = np.nan
    rets[pid] = r
    dvol[pid] = (df.cl * df.vol).rolling(30, min_periods=20).median().groupby(df.index.to_period("M")).last()
R = pd.DataFrame(rets).sort_index(); DV = pd.DataFrame(dvol).sort_index()

def betas(F, m):
    ts = pd.period_range(m - 24, m - 1, freq="M"); out = {}
    x_all = F.reindex(ts - 1)
    for pid in R.columns:
        y = R[pid].reindex(ts)
        ok = y.notna().values & x_all.notna().values
        # >= 12 consecutive returns ending at m-1
        k = 0
        for v in ok[::-1]:
            if v: k += 1
            else: break
        if k < 12: continue
        yy, xx = y.values[ok], x_all.values[ok]
        if np.std(xx) == 0: continue
        out[pid] = float(np.polyfit(xx, yy, 1)[0])
    return pd.Series(out)

def terc(s):
    q = s.rank(method="first") / len(s)
    return pd.Series(np.where(q <= 1/3, "L", np.where(q <= 2/3, "M", "H")), index=s.index)

months = pd.period_range("2018-01", "2023-02", freq="M")   # last month where both vintages supply FINU_{t-1} through m-1
rows, prevL = [], {"old": None, "new": None}
for m in months:
    bo, bn = betas(A, m), betas(B, m)
    common = bo.index.intersection(bn.index)
    if len(common) < 15:
        continue
    bo, bn = bo[common], bn[common]
    to, tn = terc(bo), terc(bn)
    Lo, Ln = set(to[to == "L"].index), set(tn[tn == "L"].index)
    dv = DV.reindex([m - 1]).iloc[0].reindex(common).dropna().sort_values(ascending=False)
    top = list(dv.index[:50])
    rec = {"month": str(m), "n_coins": int(len(common)), "spearman": float(spearmanr(bo, bn).correlation),
           "low_tercile_overlap": len(Lo & Ln) / len(Lo), "tercile_agreement": float((to == tn).mean())}
    if len(top) >= 15:
        bt_o, bt_n = bo[top], bn[top]; t2o, t2n = terc(bt_o), terc(bt_n)
        L2o, L2n = set(t2o[t2o == "L"].index), set(t2n[t2n == "L"].index)
        rec.update({"top50_n": len(top), "top50_spearman": float(spearmanr(bt_o, bt_n).correlation),
                    "top50_low_overlap": len(L2o & L2n) / len(L2o), "top50_tercile_agreement": float((t2o == t2n).mean())})
    for k, L in (("old", Lo), ("new", Ln)):
        if prevL[k] is not None: rec[f"low_turnover_{k}"] = 1 - len(L & prevL[k]) / len(L)
        prevL[k] = L
    rows.append(rec)
df = pd.DataFrame(rows)
summ = {c: {"mean": float(df[c].mean()), "median": float(df[c].median()), "min": float(df[c].min()), "max": float(df[c].max())}
        for c in df.columns if c != "month" and df[c].notna().any()}
res = {"generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "revision_stats_h1": rev, "n_formation_months": len(df),
       "first_month": df.month.iloc[0], "last_month": df.month.iloc[-1], "summary": summ, "by_month": rows,
       "n_products_with_returns": int(R.shape[1]), "notes": ["risk-free not subtracted (same for both vintages)",
       "top-50 by trailing 30-day median dollar volume is a liquidity proxy for Colak's largest-50 by market cap",
       "coverage = coins with >= 12 consecutive monthly returns in both constructions (identical by construction)"]}
json.dump(res, open(out, "w"), indent=1, default=str)
print(json.dumps({k: res[k] for k in ("n_formation_months", "first_month", "last_month", "n_products_with_returns")}))
print(json.dumps(rev, indent=1)); print(json.dumps(summ, indent=1))
