"""Basket-level regime trial on BTC+ETH, implementing PREREGISTRATION.md in this folder. Research only.
Usage: python3 -B basket_regime.py DIR_WITH_maj   (DIR/maj/BTC-USD_d1.json, DIR/maj/ETH-USD_d1.json)
Simulator, periods, incumbent, benchmarks and pass checks follow E8 (docs/research/composite_v1_20261013/composite.py)."""
import hashlib, json, math, random, statistics, sys, datetime as dt
from pathlib import Path
from statistics import NormalDist
ROOT = Path(__file__).resolve().parents[3]; sys.path.insert(0, str(ROOT)); HERE = Path(__file__).resolve().parent
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def abort(msg): print("ABORTED, nothing reported:", msg); sys.exit(3)

# Gate 1: the pre-registration was saved first and names this script's SHA-256
SELF = sha(__file__)
if SELF not in (HERE / "PREREGISTRATION.md").read_text(): abort("gate 1: script hash not in PREREGISTRATION.md")
# Gate 2: every input matches its recorded hash, including the files actually loaded
EXPECT = {"scripts/research/rerun_frozen_stress.py": "1f98513ae63c4f84819327746872a9dd0a73b3bc35e5e67364c57458ca395907",
          "scripts/research/corrected_research_math.py": "d07ae7171e2293cbe60d15ae9bc0973d3ef8bd31b9c7b99105f928c029e29047",
          "docs/research/majors_trend_20261009/BTC-USD_d1.json": "64cab2cf912244babb251485a9949a266be30fb80840e95b80d4478a9cde07c0",
          "docs/research/majors_trend_20261009/ETH-USD_d1.json": "9fa81ca8395321dddc5453a2144b5081ada012e74ed3132c9c2c039e5e6206b8",
          "docs/research/composite_v1_20261013/composite_result.json": "ba49b592039daec74dcdd06aa979600711a3349f77148e0bc9a2d12f1d8c3190"}
got = {k: sha(ROOT / k) for k in EXPECT}
if got != EXPECT: abort(f"gate 2: input hash mismatch {got}")
DATA = Path(sys.argv[1])
for a in ("BTC", "ETH"):
    if sha(DATA / "maj" / f"{a}-USD_d1.json") != EXPECT[f"docs/research/majors_trend_20261009/{a}-USD_d1.json"]:
        abort(f"gate 2: loaded {a} file differs from the recorded data")

from scripts.research.rerun_frozen_stress import load_frozen, run as harness_run
from scripts.research.corrected_research_math import rebalance
ns = load_frozen(str(DATA)); days, P, O, WD, VOL, st = ns["days"], ns["P"], ns["OPEN"], ns["WD"], ns["VOL"], ns["stats"]
A = ("BTC", "ETH"); SLIP = 0.0005; n = len(days)

def vol_series(Px):
    """Same formula as stress_btc_eth.py line 36: pstdev of the last 30 daily returns up to and including day i."""
    DR = {a: [0.0] + [Px[a][i] / Px[a][i - 1] - 1 for i in range(1, n)] for a in A}
    return {a: [None] * 31 + [statistics.pstdev(DR[a][i - 29:i + 1]) * math.sqrt(365) for i in range(31, n)] for a in A}
if vol_series(P) != {a: VOL[a] for a in A}: abort("volatility formula does not reproduce the harness series")


def basket_index(Px):
    """Equal-weight BTC+ETH index rebalanced daily: B[0] = 1, B[i] = B[i-1] * (1 + mean daily return of BTC and ETH)."""
    B = [1.0]
    for i in range(1, n): B.append(B[-1] * (1 + sum(Px[a][i] / Px[a][i - 1] - 1 for a in A) / len(A)))
    return B

def ladder(B, i, gate=True):
    """Mean of the signs of the index's 28- and 60-day returns (0, 0.5 or 1); 0 when B[i] <= its 200-day average."""
    lv = ((B[i] / B[i - 28] - 1 > 0) + (B[i] / B[i - 60] - 1 > 0)) / 2
    if gate and B[i] <= sum(B[i - 199:i + 1]) / 200: lv = 0.0
    return lv

def regime_targets(Px, Vx, daily=False, volscale=False, gate=True):
    """One forward pass from day 200. At decision i (Sundays, or every day if daily) it reads only Px[.][<=i] and Vx[.][i].
    Trades when the ladder level changes or on the month's first decision day (Sunday with day-of-month <= 7, or day 1
    if daily); otherwise returns None (no trade). Weights: ladder/2 per asset, or 0.5 * ladder * min(1, 0.50/vol30)."""
    B = basket_index(Px); T = {}; prev = None
    for i in range(200, n):
        if not daily and WD[i] != 6: continue
        lv = ladder(B, i, gate)
        d = dt.datetime.fromtimestamp(days[i], dt.timezone.utc).day
        month_start = (d == 1) if daily else (d <= 7)
        w = {a: (0.5 * lv * min(1.0, 0.5 / Vx[a][i]) if volscale else lv / 2) for a in A if lv > 0}
        T[i] = (w, lv != prev or month_start); prev = lv
    return T

def t_candidate(i): return ns["target"]("rule", i, 28, 0.5, A, None)
def t_hold(i): return {"BTC": 1.0}
def t_mix(i): return {"BTC": 0.25, "ETH": 0.25}

def sim(tfun, lo, hi, fee, hold_once=False, daily=False):
    """E8's simulator with band 0 (identical to the reviewed harness): decide at close i, execute at open i+1 with
    the shared rebalance() helper, mark at closes. Adds daily decisions (sensitivity) and average exposure."""
    cash, units = 1000.0, {}; curve = [1000.0]; traded = 0.0; trades = 0; ex = []
    pending = tfun(lo)
    for k in range(lo + 1, hi + 1):
        if pending is not None:
            prices = {a: O[a][k] for a in A}
            nav = cash + sum(q * prices[a] for a, q in units.items())
            sub_units = {a: units.get(a, 0) for a in A}
            want = {a: pending.get(a, 0) * nav for a in A}; s = sum(want.values())
            scale = min(1.0, nav / s) if s > 0 else 1.0
            wts = {a: (want[a] * scale) / nav for a in A if want[a] > 0} if nav > 0 else {}
            before = {a: sub_units[a] * prices[a] for a in A}
            c2, u2 = rebalance(cash, sub_units, prices, wts, fee, SLIP)
            after = {a: u2.get(a, 0) * prices[a] for a in A}
            tv = sum(abs(after[a] - before[a]) for a in A)
            if tv > 1e-9: trades += 1; traded += tv / nav
            cash = c2; units = {a: q for a, q in u2.items() if q > 0}
            pending = None
        nav = cash + sum(q * P[a][k] for a, q in units.items())
        curve.append(nav); ex.append(sum(q * P[a][k] for a, q in units.items()) / nav if nav > 0 else 0.0)
        if k < hi and not hold_once and (daily or WD[k] == 6): pending = tfun(k)
    out = st(curve); yrs = (hi - lo) / 365
    out["turnover_per_year_x"] = round(traded / yrs, 2); out["rebalances_per_year"] = round(trades / yrs, 1)
    out["avg_exposure_pct"] = round(statistics.mean(ex) * 100, 1)
    return out, curve, statistics.mean(ex)

def ixs(lo, hi):
    ts = lambda s: int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp())
    a = next(i for i, d in enumerate(days) if d >= ts(lo) and WD[i] == 6); b = max(i for i, d in enumerate(days) if d <= ts(hi))
    return a, b
PER = {"D": ixs("2017-01-01", "2023-12-31"), "H": ixs("2024-01-01", "2026-10-08")}

# Gate 3: the simulator reproduces the reviewed harness and E8's stored incumbent rows exactly
E8 = json.load(open(ROOT / "docs/research/composite_v1_20261013/composite_result.json"))
for p, (lo, hi) in PER.items():
    _, mine, _ = sim(t_candidate, lo, hi, 0.005)
    ref, _ = harness_run(ns, "rule", lo, hi, fee=0.005)
    if len(mine) != len(ref) or max(abs(x - y) for x, y in zip(mine, ref)) > 1e-6: abort(f"gate 3: harness not reproduced in {p}")
    for fee in ("0.005", "0.009"):
        row, _, _ = sim(t_candidate, lo, hi, float(fee)); stored = E8["results"][fee][p]["candidate"]
        if any(row.get(k) != v for k, v in stored.items()): abort(f"gate 3: E8 incumbent row not reproduced {p} {fee}: {row} vs {stored}")

# Gate 4: look-ahead test. Changing every price after a decision close must leave that decision, and all earlier ones,
# unchanged. Run for the primary rule and each sensitivity, at 40 decision points in D and H.
CONFIGS = {"primary_28_60_gate": dict(), "sens_volsized": dict(volscale=True), "sens_daily": dict(daily=True),
           "sens_no_gate": dict(gate=False)}
rng = random.Random(7); checked = 0
for name, cfg in CONFIGS.items():
    base = regime_targets(P, VOL, **cfg); keys = sorted(k for k in base if PER["D"][0] <= k <= PER["H"][1])
    for i in [keys[0], keys[-1]] + rng.sample(keys, 38):
        P2 = {a: P[a][:i + 1] + [x * rng.uniform(0.5, 1.5) for x in P[a][i + 1:]] for a in A}
        alt = regime_targets(P2, vol_series(P2), **cfg)
        if any(alt[k] != base[k] for k in base if k <= i): abort(f"gate 4: look-ahead in {name} at index {i}")
        checked += 1
gate4 = f"look-ahead test passed at {checked} decision points (4 configurations)"

TG = {name: regime_targets(P, VOL, **cfg) for name, cfg in CONFIGS.items()}
def tf(name, lo):
    """First decision of a period always sets the position; later decisions trade only when the rule says so."""
    return lambda i: TG[name][i][0] if (i == lo or TG[name][i][1]) else None

out = {"artifact_type": "research_only_preregistered_test", "bot_relation": "STANDALONE",
       "prereg_sha256": sha(HERE / "PREREGISTRATION.md"), "script_sha256": SELF, "inputs_sha256": got,
       "gates": ["1 pre-registration names script hash", "2 input and loaded-data hashes match",
                 "3 harness and E8 incumbent rows reproduced exactly (D, H; 0.50%, 0.90%)", "4 " + gate4],
       "periods": {k: [str(dt.datetime.fromtimestamp(days[a], dt.timezone.utc).date()),
                       str(dt.datetime.fromtimestamp(days[b], dt.timezone.utc).date())] for k, (a, b) in PER.items()},
       "results": {}}
curves = {}
for fee in (0.0, 0.0025, 0.005, 0.009):
    R = out["results"][str(fee)] = {}
    for p, (lo, hi) in PER.items():
        dres, dcurve, dex = sim(tf("primary_28_60_gate", lo), lo, hi, fee)
        R[p] = {"basket_regime": dres, "incumbent": sim(t_candidate, lo, hi, fee)[0],
                "hold_btc": sim(t_hold, lo, hi, fee, hold_once=True)[0], "mix_25_25_50": sim(t_mix, lo, hi, fee)[0],
                "exposure_matched_basket": sim(lambda i, e=dex: {"BTC": e / 2, "ETH": e / 2}, lo, hi, fee)[0],
                "cash": {"end_usd": 1000.0, "sharpe": 0.0, "max_drawdown_pct": 0.0}}
        if fee == 0.005: curves[p] = dcurve
for p in PER:
    for k in ("basket_regime", "incumbent"):
        out["results"]["0.005"][p][k]["cost_drag_usd"] = round(out["results"]["0.0"][p][k]["end_usd"] - out["results"]["0.005"][p][k]["end_usd"], 2)

def checks(R):
    D, H = R["D"], R["H"]; c, i = "basket_regime", "incumbent"
    return {"D_sharpe_ge_incumbent": D[c]["sharpe"] >= D[i]["sharpe"],
            "D_turnover_le_0.75x": D[c]["turnover_per_year_x"] <= 0.75 * D[i]["turnover_per_year_x"],
            "H_sharpe_ge_incumbent_minus_0.05": H[c]["sharpe"] >= H[i]["sharpe"] - 0.05,
            "H_maxdd_le_incumbent_plus_2pp": H[c]["max_drawdown_pct"] <= H[i]["max_drawdown_pct"] + 2}
out["pass_checks"] = {f: checks(out["results"][f]) for f in ("0.005", "0.009")}
out["verdict"] = "PASS" if all(all(v.values()) for v in out["pass_checks"].values()) else "FAIL"

Z = NormalDist(); G = 0.5772156649
def dsr(r, N, V=0.0004636024000905694):  # E8's function and variance, unchanged
    T = len(r); m = statistics.mean(r); s = statistics.pstdev(r); sr = m / s
    sk = sum(((x - m) / s) ** 3 for x in r) / T; ku = sum(((x - m) / s) ** 4 for x in r) / T
    s0 = 0 if N <= 1 else math.sqrt(V) * ((1 - G) * Z.inv_cdf(1 - 1 / N) + G * Z.inv_cdf(1 - 1 / (N * math.e)))
    return round(Z.cdf((sr - s0) * math.sqrt(T - 1) / math.sqrt(1 - sk * sr + (ku - 1) / 4 * sr ** 2)), 4)
rr = [c[k] / c[k - 1] - 1 for c in (curves["D"], curves["H"]) for k in range(1, len(c))]
out["dsr_primary_DH_fee0.50_selection_diagnostic_only"] = {f"N={N}": dsr(rr, N) for N in (15, 120)}

sens = []
for name in ("sens_volsized", "sens_daily", "sens_no_gate"):
    row = {"variant": name}
    for p, (lo, hi) in PER.items():
        for fee in (0.005, 0.009): row[f"{p}_{fee}"] = sim(tf(name, lo), lo, hi, fee, daily=CONFIGS[name].get("daily", False))[0]
    sens.append(row)
out["sensitivity_reported_only"] = sens

diag = {}
for p, (lo, hi) in PER.items():
    lv = [ladder(basket_index(P), i) for i in range(lo, hi + 1)]
    diag[p] = {f"share_of_days_at_{x}": round(sum(v == x for v in lv) / len(lv), 3) for x in (0.0, 0.5, 1.0)}
out["diagnostic_ladder_levels"] = diag

json.dump(out, open(HERE / "basket_regime_result.json", "x"), indent=1)
print("\n".join(out["gates"])); print("verdict", out["verdict"]); print(json.dumps(out["pass_checks"]))
print("DSR", out["dsr_primary_DH_fee0.50_selection_diagnostic_only"])
for fee in ("0.0025", "0.005", "0.009"):
    for p in ("D", "H"):
        R = out["results"][fee][p]
        print(fee, p, " | ".join(f"{k}: ${v['end_usd']:,.0f} SR {v['sharpe']} DD {v['max_drawdown_pct']}% TO {v.get('turnover_per_year_x','-')} EX {v.get('avg_exposure_pct','-')}" for k, v in R.items() if k != "cash"))
for s in sens: print(s["variant"], {k: (v["end_usd"], v["sharpe"], v["max_drawdown_pct"], v["turnover_per_year_x"]) for k, v in s.items() if k != "variant"})
print(diag)
