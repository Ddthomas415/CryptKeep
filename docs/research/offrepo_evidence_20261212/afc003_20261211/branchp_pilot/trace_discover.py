"""Branch P pilot step 3 (discovery): hop-by-hop allocation tracing inside a bounded early window.
Seeds = mint recipients in [deploy, deploy+W]. Each hop fetches Transfer logs FROM the current frontier (topic1 OR-list)
over the window; any recipient that received >= 1% of window-minted supply from the traced set joins the next frontier.
Every node gets eth_getCode (contract vs EOA at the window end) and its verified source name from Sourcify (keyless).
Classification is NOT done here; it is done by hand from documentation and recorded with sources.
Same rpc/get_logs/request counting/credit budget as pilot_logs_v2.py. Resumable via span cache.
Usage: python3 -I -B trace_discover.py SYM TOKEN DEPLOY WINDOW_BLOCKS OUT_DIR [MAX_HOPS]"""
import importlib.util, json, os, sys, signal, hashlib, urllib.request, datetime as dt
from collections import Counter, defaultdict
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("pl", os.path.join(here, "pilot_logs_v2.py")); pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)
sym, tok, dep, W, out = sys.argv[1], sys.argv[2].lower(), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
MAXH = int(sys.argv[6]) if len(sys.argv) > 6 else 4
a, b = dep, dep + W - 1
d = os.path.join(out, sym); os.makedirs(d, exist_ok=True); pl.CACHE = os.path.join(d, "span_cache"); os.makedirs(pl.CACHE, exist_ok=True)
def _term(s, f): raise pl.FetchAborted("terminated (time limit); resumable from cache")
signal.signal(signal.SIGTERM, _term)
def pad(x): return "0x" + "0" * 24 + x[2:]
def sourcify(addr):
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://sourcify.dev/server/v2/contract/1/{addr}?fields=compilation",
                      headers={"User-Agent": "research"}), timeout=10))
        return {"match": r.get("match"), "name": (r.get("compilation") or {}).get("fullyQualifiedName")}
    except Exception as e:
        return {"match": None, "error": type(e).__name__ + " " + str(getattr(e, "code", ""))}
started = dt.datetime.now(dt.timezone.utc).isoformat(); status = 0; result = {}
try:
    mints = pl.get_logs(tok, [pl.TR, pl.ZERO], a, b, "mints")
    minted = Counter()
    for l in mints: minted["0x" + l["topics"][2][-40:]] += int(l["data"], 16)
    supply = sum(minted.values()); thr = supply // 100
    nodes = {k: {"hop": 0, "received_from_traced": v, "via": "mint"} for k, v in minted.items() if v >= thr}
    frontier = sorted(nodes); edges = defaultdict(int); hop = 0
    while frontier and hop < MAXH:
        hop += 1
        tag = hashlib.sha256(",".join(frontier).encode()).hexdigest()[:10]
        logs = pl.get_logs(tok, [pl.TR, [pad(x) for x in frontier]], a, b, f"out_h{hop}_{tag}")
        recv = Counter()
        for l in logs:
            f, t, v = "0x" + l["topics"][1][-40:], "0x" + l["topics"][2][-40:], int(l["data"], 16)
            edges[(f, t)] += v; recv[t] += v
        new = sorted(t for t, v in recv.items() if v >= thr and t not in nodes and t != "0x" + "0" * 40)
        for t in new: nodes[t] = {"hop": hop, "received_from_traced": recv[t], "via": "transfer"}
        frontier = new
    ncp = os.path.join(d, "node_cache.json"); nc = json.load(open(ncp)) if os.path.exists(ncp) else {}
    for n in nodes:
        if n in nc and nc[n].get("ok"):
            nodes[n].update(nc[n]["info"]); continue
        c, kind, _ = pl.rpc("eth_getCode", [n, hex(b)])
        nodes[n]["is_contract_at_window_end"] = (c not in ("0x", "")) if kind == "ok" else None
        if kind != "ok": pl.FAILURES.append({"what": f"getCode {n}", "kind": kind})
        nodes[n]["sourcify"] = sourcify(n) if nodes[n]["is_contract_at_window_end"] else None
        bal = pl.call_uint(tok, "0x70a08231" + n[2:].rjust(64, "0"), b, f"balance {n}")
        nodes[n]["balance_at_window_end"] = bal
        info = {k: nodes[n][k] for k in ("is_contract_at_window_end", "sourcify", "balance_at_window_end")}
        nc[n] = {"ok": kind == "ok" and bal is not None, "info": info}
        json.dump(nc, open(ncp + ".tmp", "w"), default=str); os.replace(ncp + ".tmp", ncp)
    result = {"symbol": sym, "token": tok, "window": [a, b], "window_minted_supply": supply, "threshold_1pct": thr,
              "hops_run": hop, "frontier_left_untraced": frontier, "nodes": nodes,
              "edges_ge_threshold": [{"from": f, "to": t, "value": v} for (f, t), v in sorted(edges.items(), key=lambda x: -x[1]) if v >= thr]}
    json.dump(result, open(os.path.join(d, "discovery.json"), "w"), indent=1, default=str)
    if pl.FAILURES: status = 2
except pl.FetchAborted as e:
    status = 3; pl.FAILURES.append({"aborted": pl.redact(e)})
finally:
    S = pl.STATS; S.update(started_utc=started, finished_utc=dt.datetime.now(dt.timezone.utc).isoformat(), exit_status=status, failures=pl.FAILURES)
    json.dump({k: (dict(v) if isinstance(v, Counter) else v) for k, v in S.items()},
              open(os.path.join(d, f"requests_runT_{started.replace(':','')}.json"), "w"), indent=1, default=str)
print(json.dumps({"sym": sym, "exit": status, "attempts": pl.STATS["attempts_total"], "est_credits": pl.STATS["est_credits"],
                  "nodes": len(result.get("nodes", {})), "hops": result.get("hops_run"), "left": len(result.get("frontier_left_untraced", []))}))
sys.exit(status)
