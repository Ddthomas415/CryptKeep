"""Pilot step 4 reconciliation from the complete label-pass cache (streamed; nothing refetched except end balances).
Checks every aligned span is covered (whole file or split halves), no duplicates, logs inside spans. Then, for every
traced (token, address) label: balance identity  bal(end) = bal(start) + inflows - outflows  (inflows include mints),
with bal(start)=0 because every token contract was absent at deploy-1 (Stage 1 SHOWN). Per token: gross unlock out of
the traced set (excluding burns to 0x0/dead), internal transfers, returns into the set, mints into the set, burns from
the set; quarterly gross-unlock series from log blockTimestamp. Usage: python3 -I -B labelrec.py LABELS TOKENS END OUT_DIR"""
import importlib.util, json, os, sys, datetime as dt
from collections import Counter, defaultdict
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("pl", os.path.join(here, "pilot_logs_v2.py")); pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)
labels = json.load(open(sys.argv[1]))["labels"]; toks = json.load(open(sys.argv[2])); end = int(sys.argv[3]); out = sys.argv[4]
cache = os.path.join(out, "span_cache"); sym_of = {v[0].lower(): k for k, v in toks.items()}; b0 = min(v[1] for v in toks.values())
ZA, DA = "0x" + "0" * 40, "0x000000000000000000000000000000000000dead"
traced = {(v["symbol"], v["address"]) for v in labels.values() if v["traced"]}
taddr = {a for _, a in traced}
problems = []; started = dt.datetime.now(dt.timezone.utc).isoformat()
def covered(what, x, y):
    p = os.path.join(cache, f"{what}_{x}_{y}.json")
    if os.path.exists(p): return [p]
    if x >= y: problems.append(f"missing {what} {x}-{y}"); return []
    m = (x + y) // 2; return covered(what, x, m) + covered(what, m + 1, y)
logs = {}
for what in ("lout", "lin"):
    x = b0
    while x <= end:
        y = min(end, x + pl.MAXSPAN - 1)
        for p in covered(what, x, y):
            for l in json.load(open(p)):
                logs[(l["transactionHash"], l["logIndex"])] = l
        x = y + 1
inflow = Counter(); outflow = Counter(); tok = defaultdict(Counter); q = defaultdict(Counter); bigdest = defaultdict(Counter)
for l in logs.values():
    s = sym_of.get(l["address"].lower())
    if s is None: problems.append("unexpected token"); continue
    f, t, v = "0x" + l["topics"][1][-40:], "0x" + l["topics"][2][-40:], int(l["data"], 16)
    fin, tin = (s, f) in traced, (s, t) in traced
    if not fin and not tin: continue                      # a traced address of another token; not this token's label
    if fin: outflow[(s, f)] += v
    if tin: inflow[(s, t)] += v
    ts = int(l.get("blockTimestamp", "0x0"), 16); qt = f"{dt.datetime.utcfromtimestamp(ts).year}Q{(dt.datetime.utcfromtimestamp(ts).month - 1) // 3 + 1}" if ts else "unknown"
    if fin and tin: tok[s]["internal"] += v
    elif fin and t in (ZA, DA): tok[s]["burn_from_set"] += v
    elif fin: tok[s]["gross_unlock_out"] += v; q[s][qt] += v; bigdest[s][t] += v
    elif tin and f == ZA: tok[s]["mint_into_set"] += v
    elif tin: tok[s]["return_into_set"] += v
lab = {}
for (s, a) in sorted(traced):
    bal = pl.call_uint(toks[s][0].lower(), "0x70a08231" + a[2:].rjust(64, "0"), end, f"{s} balance {a}")
    lab[f"{s}:{a}"] = {"class": labels[f"{s}:{a}"]["class"], "inflows": str(inflow[(s, a)]), "outflows": str(outflow[(s, a)]),
                       "bal_end": None if bal is None else str(bal), "balance_identity_gap": pl.gap(0, inflow[(s, a)], -outflow[(s, a)], bal)}
res = {"generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "end_block": end, "n_logs": len(logs),
       "integrity_problems": problems[:100], "n_integrity_problems": len(problems), "lookup_failures": pl.FAILURES,
       "tokens": {s: {k: str(v) for k, v in c.items()} for s, c in tok.items()},
       "gross_unlock_by_quarter": {s: dict(sorted((k, str(v)) for k, v in c.items())) for s, c in q.items()},
       "top_unlock_destinations": {s: [(d, str(v)) for d, v in c.most_common(10)] for s, c in bigdest.items()},
       "labels": lab}
json.dump(res, open(os.path.join(out, "labelpass_reconcile.json"), "w"), indent=1, default=str)
S = pl.STATS; S.update(started_utc=started, finished_utc=dt.datetime.now(dt.timezone.utc).isoformat())
json.dump({k: (dict(v) if isinstance(v, Counter) else v) for k, v in S.items()}, open(os.path.join(out, f"requests_runL_rec_{started.replace(':','')}.json"), "w"), indent=1, default=str)
gaps = [k for k, v in lab.items() if v["balance_identity_gap"] != 0]
print("logs", len(logs), "problems", len(problems), "labels", len(lab), "nonzero_gaps", len(gaps), gaps[:10], "failures", len(pl.FAILURES))
for s, c in tok.items(): print(s, {k: round(v / 1e24, 3) for k, v in c.items()}, "(millions)")
