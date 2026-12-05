"""v3.3 Q1 false-pass context, owner-authorized 2026-12-03 ("do it", Step 2). Written BEFORE running. Exploratory,
offline, reused history (Research Brief rule 8). Changes nothing in v3.3 or the repo.

Question: on history, how often does "rule return >= 25/25/50 mix return over 26 weeks" (v3.3 Q1's form) hold, and how
much does that depend on BTC falling over the window?

Method (fixed before running):
- Frozen harness, unchanged: scripts/research/rerun_frozen_stress.py run() (decide Sunday close, trade next open, mark at
  closes), frozen target from stress_btc_eth.py. Costs = v3.3 primary: 0.50% fee + 0.05% slippage per side.
- One continuous curve per account over the registered FULL period (2016-08-01..2026-10-08): rule, and fixed_mix at
  constant 50% exposure (= 25% BTC / 25% ETH / 50% cash, rebalanced weekly on Sundays). Continuous curves mimic v3.3's
  continuation accounts (positions carried into each window).
- Reproduction gate: FULL rule and fixed_mix_50 end values must equal comparison_result.json at fee 0.005 exactly,
  else INVALID and nothing is reported.
- Windows: every Sunday close d with d+182 days inside FULL. R = curve[d+182]/curve[d] - 1. PASS = R_rule >= R_mix.
  BTC window return from closes P_BTC[d+182]/P_BTC[d] - 1; also mean of BTC and ETH window returns.
- Report: PASS rate overall; conditional on BTC window return < 0 and >= 0; conditional on BTC+ETH mean < 0 and >= 0;
  the same for non-overlapping windows (every 26th Sunday from the first); counts per registered period A/B/C by window
  start. Overlapping windows are heavily dependent: they are descriptive, not independent trials.
No parameter, cost or comparator variation is run.
"""
import hashlib, json, sys, datetime as dt
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE / "repo"
sys.path.insert(0, str(REPO))
EXPECT = {"scripts/research/rerun_frozen_stress.py": "1f98513ae63c4f84819327746872a9dd0a73b3bc35e5e67364c57458ca395907",
          "scripts/research/corrected_research_math.py": "d07ae7171e2293cbe60d15ae9bc0973d3ef8bd31b9c7b99105f928c029e29047",
          "docs/research/btc_eth_stress_test_20261009/stress_btc_eth.py": "dacafe828b80c76c8c675cca6c3728bd4a090c5873a49cdbe13173c86edc7e37",
          "data/maj/BTC-USD_d1.json": "64cab2cf912244babb251485a9949a266be30fb80840e95b80d4478a9cde07c0",
          "data/maj/ETH-USD_d1.json": "9fa81ca8395321dddc5453a2144b5081ada012e74ed3132c9c2c039e5e6206b8"}
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
got = {k: sha(REPO / k) for k in EXPECT}
if got != EXPECT:
    print("INVALID: hash mismatch", got); sys.exit(2)

from scripts.research.rerun_frozen_stress import load_frozen, run  # noqa: E402

ns = load_frozen(str(REPO / "data"))
days, P, WD, st = ns["days"], ns["P"], ns["WD"], ns["stats"]
lo, hi = ns["PER"]["FULL"]
FEE = 0.005
rule, _ = run(ns, "rule", lo, hi, fee=FEE)
mix, _ = run(ns, "fixed_mix", lo, hi, fee=FEE, expo=0.5)

stored = json.load(open(HERE / "comparison_result.json"))["results"]["0.005"]["FULL"]
sr = st(rule)
repro = all(stored["rule"].get(k) == v for k, v in sr.items()) and st(mix) == stored["fixed_mix_50"]
print("reproduction gate:", repro, st(rule)["end_usd"], stored["rule"]["end_usd"], st(mix)["end_usd"], stored["fixed_mix_50"]["end_usd"])
if not repro:
    print("INVALID: harness did not reproduce stored FULL results"); sys.exit(3)

def day(i): return str(dt.datetime.fromtimestamp(days[i], dt.timezone.utc).date())
PER = {k: ns["PER"][k] for k in ("A", "B", "C")}
W = 182
wins = []
for d in range(lo, hi - W + 1):
    if WD[d] != 6:
        continue
    j = d - lo
    rr = rule[j + W] / rule[j] - 1
    rm = mix[j + W] / mix[j] - 1
    rb = P["BTC"][d + W] / P["BTC"][d] - 1
    re_ = P["ETH"][d + W] / P["ETH"][d] - 1
    per = next((k for k, (a, b) in PER.items() if a <= d <= b), "-")
    wins.append({"start": day(d), "rule": rr, "mix": rm, "btc": rb, "avg": (rb + re_) / 2, "pass": rr >= rm, "per": per})

def summ(ws, label):
    n = len(ws); p = sum(w["pass"] for w in ws)
    return {"label": label, "n": n, "pass": p, "pass_rate": round(p / n, 3) if n else None}

def block(ws, tag):
    out = [summ(ws, f"{tag}: all")]
    out.append(summ([w for w in ws if w["btc"] < 0], f"{tag}: BTC fell"))
    out.append(summ([w for w in ws if w["btc"] >= 0], f"{tag}: BTC rose"))
    out.append(summ([w for w in ws if w["avg"] < 0], f"{tag}: BTC+ETH mean fell"))
    out.append(summ([w for w in ws if w["avg"] >= 0], f"{tag}: BTC+ETH mean rose"))
    for k in ("A", "B", "C"):
        out.append(summ([w for w in ws if w["per"] == k], f"{tag}: start in period {k}"))
    return out

non = wins[::26]
res = {"artifact": "v33_false_pass_context_exploratory", "fee": FEE, "slip": 0.0005, "window_days": W,
       "first_window": wins[0]["start"], "last_window": wins[-1]["start"],
       "overlapping": block(wins, "overlapping"), "non_overlapping": block(non, "non-overlapping"),
       "non_overlapping_windows": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in w.items()} for w in non]}
json.dump(res, open(HERE / "out" / "v33_false_pass_result.json", "x"), indent=1)
for r in res["overlapping"] + res["non_overlapping"]:
    print(r)
