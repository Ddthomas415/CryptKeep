"""Stage 1 reconciliation from the complete span cache, streamed (the cache is ~0.85 GB; nothing is refetched).
Checks: every aligned 10,000-block span for mints6 and burns6 is present exactly once (or fully covered by split halves);
every log lies inside its span and is not 'removed'; no (tx, logIndex) duplicates; then per token:
supply identity  totalSupply(end) - totalSupply(deploy-1) - (sum mints - sum burns to 0x0) == 0.
Transfers to 0x...dead are reported separately (they do not reduce totalSupply).
Usage: python3 -I -B reconcile_stage1.py TOKENS_JSON END_BLOCK OUT_DIR"""
import importlib.util, json, os, sys, datetime as dt
from collections import Counter, defaultdict
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("pl", os.path.join(here, "pilot_logs_v2.py")); pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)
toks = json.load(open(sys.argv[1])); end = int(sys.argv[2]); out = sys.argv[3]; cache = os.path.join(out, "span_cache")
sym_of = {v[0].lower(): k for k, v in toks.items()}; b0 = min(v[1] for v in toks.values())
ZA, DA = "0x" + "0" * 40, "0x000000000000000000000000000000000000dead"
started = dt.datetime.now(dt.timezone.utc).isoformat()
problems = []; files_used = Counter()
def covered(what, x, y):
    p = os.path.join(cache, f"{what}_{x}_{y}.json")
    if os.path.exists(p): return [(p, x, y)]
    if x >= y: problems.append(f"missing span {what} {x}-{y}"); return []
    m = (x + y) // 2
    return covered(what, x, m) + covered(what, m + 1, y)
agg = defaultdict(Counter); seen = {"mints6": set(), "burns6": set()}; first_last = defaultdict(lambda: [None, None])
for what in ("mints6", "burns6"):
    x = b0
    while x <= end:
        y = min(end, x + pl.MAXSPAN - 1)
        for p, a, b in covered(what, x, y):
            files_used[what] += 1
            for l in json.load(open(p)):
                blk = int(l["blockNumber"], 16); key = l["transactionHash"] + ":" + l["logIndex"]
                if not (a <= blk <= b): problems.append(f"log outside span {what} {a}-{b}: {blk}")
                if l.get("removed"): problems.append(f"removed log {key}")
                if key in seen[what]: problems.append(f"duplicate {what} {key}"); continue
                seen[what].add(key)
                s = sym_of.get(l["address"].lower())
                if s is None: problems.append(f"unexpected token {l['address']}"); continue
                if blk < toks[s][1]: problems.append(f"{s} log before deploy block {blk}")
                frm, to, v = "0x" + l["topics"][1][-40:], "0x" + l["topics"][2][-40:], int(l["data"], 16)
                if what == "mints6":
                    if frm != ZA: problems.append(f"mint filter returned from={frm}")
                    agg[s]["n_mints"] += 1; agg[s]["sum_mints"] += v
                else:
                    if to == ZA: agg[s]["n_burns_to_zero"] += 1; agg[s]["sum_burns_to_zero"] += v
                    elif to == DA: agg[s]["n_to_dead"] += 1; agg[s]["sum_to_dead"] += v
                    else: problems.append(f"burn filter returned to={to}")
                fl = first_last[(s, what)]; fl[0] = blk if fl[0] is None else min(fl[0], blk); fl[1] = blk if fl[1] is None else max(fl[1], blk)
        x = y + 1
status = 0; summary = {}
for s, (a, dep) in toks.items():
    a = a.lower()
    ts0 = pl.call_uint(a, "0x18160ddd", dep - 1, f"{s} totalSupply start"); ts1 = pl.call_uint(a, "0x18160ddd", end, f"{s} totalSupply end")
    g = agg[s]
    summary[s] = {"token": a, "blocks": [dep, end], "totalSupply_start": ts0, "totalSupply_end": ts1,
                  **{k: g[k] for k in ("n_mints", "sum_mints", "n_burns_to_zero", "sum_burns_to_zero", "n_to_dead", "sum_to_dead")},
                  "mint_block_range": first_last[(s, "mints6")], "burn_block_range": first_last[(s, "burns6")],
                  "supply_identity_gap": pl.gap(ts0, g["sum_mints"], -g["sum_burns_to_zero"], ts1)}
if pl.FAILURES: status = 2
if problems: status = max(status, 2)
res = {"generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "end_block": end, "span_files_used": dict(files_used),
       "integrity_problems": problems[:200], "n_integrity_problems": len(problems), "lookup_failures": pl.FAILURES, "tokens": summary}
json.dump(res, open(os.path.join(out, "stage1_reconcile.json"), "w"), indent=1, default=str)
S = pl.STATS; S.update(started_utc=started, finished_utc=dt.datetime.now(dt.timezone.utc).isoformat(), exit_status=status)
json.dump({k: (dict(v) if isinstance(v, Counter) else v) for k, v in S.items()}, open(os.path.join(out, f"requests_runR_{started.replace(':','')}.json"), "w"), indent=1, default=str)
for s, v in summary.items(): print(s, "gap", v["supply_identity_gap"], "mints", v["n_mints"], "burns0", v["n_burns_to_zero"], "dead", v["n_to_dead"])
print("files", dict(files_used), "problems", len(problems), "failures", len(pl.FAILURES), "exit", status)
sys.exit(status)
