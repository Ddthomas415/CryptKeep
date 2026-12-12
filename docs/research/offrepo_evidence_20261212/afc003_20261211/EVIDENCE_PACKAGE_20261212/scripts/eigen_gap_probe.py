"""Locate where EIGEN totalSupply diverges from cumulative (mints - burns to 0x0) built from the stage-1 cache.
Bisection on block height using archive eth_call totalSupply. Read-only. Writes eigen_gap_probe.json."""
import importlib.util, json, os, glob, bisect, datetime as dt
from collections import Counter
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("pl", os.path.join(here, "pilot_logs_v2.py")); pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)
E = "0xec53bf9167f50cdeb3ae105f56099aaab9061f83"; ZA = "0x" + "0" * 40
ev = []
for f in glob.glob("stage1_multi/span_cache/*.json"):
    kind = 1 if os.path.basename(f).startswith("mints6") else -1
    for l in json.load(open(f)):
        if l["address"].lower() != E: continue
        to = "0x" + l["topics"][2][-40:]
        if kind == -1 and to != ZA: continue
        ev.append((int(l["blockNumber"], 16), kind * int(l["data"], 16)))
ev.sort(); blocks = [b for b, _ in ev]; cum = []; c = 0
for _, v in ev: c += v; cum.append(c)
def net_at(b): i = bisect.bisect_right(blocks, b); return cum[i - 1] if i else 0
def diff(b):
    ts = pl.call_uint(E, "0x18160ddd", b, f"EIGEN totalSupply {b}")
    return None if ts is None else ts - net_at(b), ts
lo, hi = 18366276, 26531541; probes = {}
dl, _ = diff(lo); dh, _ = diff(hi); probes[lo] = dl; probes[hi] = dh
while hi - lo > 1 and dl is not None and dh is not None and dl != dh:
    m = (lo + hi) // 2; dm, _ = diff(m); probes[m] = dm
    if dm is None: break
    if dm == dl: lo, dl = m, dm
    else: hi, dh = m, dm
impl = pl.rpc("eth_getStorageAt", [E, "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc", hex(hi)])[0]
impl_prev = pl.rpc("eth_getStorageAt", [E, "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc", hex(lo)])[0]
res = {"generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "n_events": len(ev), "first_divergence_block": hi,
       "last_matching_block": lo, "diff_before": dl, "diff_after": dh, "probes": probes,
       "eip1967_impl_at_last_matching": impl_prev, "eip1967_impl_at_divergence": impl, "failures": pl.FAILURES,
       "requests": {k: (dict(v) if isinstance(v, Counter) else v) for k, v in pl.STATS.items()}}
json.dump(res, open("stage1_multi/eigen_gap_probe.json", "w"), indent=1, default=str)
print(json.dumps({k: res[k] for k in ("n_events", "last_matching_block", "first_divergence_block", "diff_before", "diff_after", "eip1967_impl_at_last_matching", "eip1967_impl_at_divergence")}, default=str))
