"""EIGEN / bEIGEN two-ledger reconciliation from beigen_v1 (bEIGEN logs) and the Stage 1 cache (EIGEN mint/burn logs).
Classifies every EIGEN Transfer-from-0x0 as WRAP (same tx has a bEIGEN transfer into the EIGEN contract of equal value)
or OTHER (allowance mint); every EIGEN burn as UNWRAP (same tx has bEIGEN out of EIGEN of equal value) or OTHER.
Identities checked at the end block:
 (1) bEIGEN totalSupply = sum bEIGEN mints - sum bEIGEN burns to 0x0
 (2) bEIGEN held by EIGEN = sum bEIGEN into EIGEN (incl. mints to EIGEN) - sum bEIGEN out of EIGEN
 (3) EIGEN outstanding (EIGEN mints - EIGEN burns) vs bEIGEN held by EIGEN.
Usage: python3 -I -B beigen_rec.py BEIGEN_DEPLOY END"""
import importlib.util, json, os, sys, glob, datetime as dt
from collections import Counter, defaultdict
spec = importlib.util.spec_from_file_location("pl", "pilot_logs_v2.py"); pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)
BE = "0x83e9115d334d248ce39a6f36144aeab5b3456e75"; E = "0xec53bf9167f50cdeb3ae105f56099aaab9061f83"
ZA, DA = "0x" + "0" * 40, "0x000000000000000000000000000000000000dead"; b0, end = int(sys.argv[1]), int(sys.argv[2])
probs = []
def cov(d, what, x, y):
    p = os.path.join(d, f"{what}_{x}_{y}.json")
    if os.path.exists(p): return [p]
    if x >= y: probs.append(f"missing {what} {x}-{y}"); return []
    m = (x + y) // 2; return cov(d, what, x, m) + cov(d, what, m + 1, y)
blogs = {}
for what in ("bA", "bB"):
    x = b0
    while x <= end:
        y = min(end, x + pl.MAXSPAN - 1)
        for p in cov("beigen_v1/span_cache", what, x, y):
            for l in json.load(open(p)): blogs[(l["transactionHash"], l["logIndex"])] = l
        x = y + 1
c = Counter(); into_by_tx = defaultdict(int); out_by_tx = defaultdict(int); bmint_rows = Counter(); q = defaultdict(Counter)
for l in blogs.values():
    f, t, v = "0x" + l["topics"][1][-40:], "0x" + l["topics"][2][-40:], int(l["data"], 16)
    ts = int(l.get("blockTimestamp", "0x0"), 16); qt = f"{dt.datetime.utcfromtimestamp(ts).year}Q{(dt.datetime.utcfromtimestamp(ts).month - 1)//3 + 1}"
    if f == ZA: c["b_mint"] += v; bmint_rows[t] += v; q["bEIGEN_mint"][qt] += v
    if t == ZA: c["b_burn0"] += v; q["bEIGEN_burn"][qt] += v
    if t == DA: c["b_dead"] += v
    if t == E: c["b_into_E"] += v; into_by_tx[l["transactionHash"]] += v
    if f == E: c["b_out_E"] += v; out_by_tx[l["transactionHash"]] += v
    if f == ZA and t == E: c["b_mint_to_E"] += v
# EIGEN logs from the Stage 1 cache
e_wrap = e_other = e_unwrap = e_oburn = 0; e_other_rows = []
for f in glob.glob("stage1_multi/span_cache/*.json"):
    kind = "m" if os.path.basename(f).startswith("mints6") else "b"
    for l in json.load(open(f)):
        if l["address"].lower() != E: continue
        to = "0x" + l["topics"][2][-40:]; v = int(l["data"], 16); h = l["transactionHash"]
        if kind == "m":
            if into_by_tx.get(h, 0) >= v: e_wrap += v
            else: e_other += v; e_other_rows.append((int(l["blockNumber"], 16), h, "0x" + l["topics"][2][-40:], str(v)))
        elif to == ZA:
            if out_by_tx.get(h, 0) >= v: e_unwrap += v
            else: e_oburn += v
bts = pl.call_uint(BE, "0x18160ddd", end, "bEIGEN ts"); held = pl.call_uint(BE, "0x70a08231" + E[2:].rjust(64, "0"), end, "bEIGEN held by EIGEN")
res = {"generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "bEIGEN_deploy": b0, "end": end, "n_bEIGEN_logs": len(blogs), "problems": probs[:50],
       "bEIGEN": {k: str(v) for k, v in c.items()}, "bEIGEN_totalSupply_end": str(bts), "bEIGEN_held_by_EIGEN_end": str(held),
       "identity1_supply_gap": pl.gap(c["b_mint"], -c["b_burn0"], bts),
       "identity2_backing_gap": pl.gap(c["b_into_E"], -c["b_out_E"], held),
       "EIGEN_split": {"wrap_mints": str(e_wrap), "other_mints": str(e_other), "unwrap_burns": str(e_unwrap), "other_burns": str(e_oburn)},
       "identity3_EIGEN_outstanding_minus_backing": pl.gap(e_wrap + e_other, -(e_unwrap + e_oburn), held),
       "bEIGEN_mint_recipients": {k: str(v) for k, v in bmint_rows.most_common(15)},
       "quarterly": {k: dict(sorted((a, str(b)) for a, b in v.items())) for k, v in q.items()},
       "EIGEN_other_mints_first20": e_other_rows[:20], "n_EIGEN_other_mints": len(e_other_rows), "failures": pl.FAILURES}
json.dump(res, open("beigen_v1/beigen_reconcile.json", "w"), indent=1, default=str)
print(json.dumps({k: res[k] for k in ("n_bEIGEN_logs", "identity1_supply_gap", "identity2_backing_gap", "identity3_EIGEN_outstanding_minus_backing", "EIGEN_split", "bEIGEN")}, default=str))
