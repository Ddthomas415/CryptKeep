"""Branch P pilot, stage 1 (no labels): gross mint and burn logs for the six pilot tokens in ONE address-list
getLogs per 10,000-block span (Infura accepts an address array), then a per-token supply identity.
Reuses rpc/get_logs/call_uint/gap from pilot_logs_v2.py unchanged (failed-lookup handling, request counting,
credit budget, SIGTERM resume). Usage: python3 -I -B stage1_multi.py TOKENS_JSON END_BLOCK OUT_DIR
TOKENS_JSON: {"SYM": ["0xaddr", deploy_block], ...}. Exit codes as pilot_logs_v2.py."""
import importlib.util, json, os, sys, signal, datetime as dt
from collections import Counter
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("pl", os.path.join(here, "pilot_logs_v2.py")); pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)

def rows(logs):
    r = [{"token": l["address"].lower(), "block": int(l["blockNumber"], 16), "tx": l["transactionHash"], "logIndex": int(l["logIndex"], 16),
          "from": "0x" + l["topics"][1][-40:], "to": "0x" + l["topics"][2][-40:], "value": int(l["data"], 16)} for l in logs]
    r.sort(key=lambda z: (z["block"], z["logIndex"])); return r

def main():
    toks = json.load(open(sys.argv[1])); end = int(sys.argv[2]); out = sys.argv[3]
    addrs = sorted(v[0].lower() for v in toks.values()); b0 = min(v[1] for v in toks.values())
    os.makedirs(out, exist_ok=True); pl.CACHE = os.path.join(out, "span_cache"); os.makedirs(pl.CACHE, exist_ok=True)
    def _term(s, f): raise pl.FetchAborted("terminated (time limit); completed spans are cached and the run can resume")
    signal.signal(signal.SIGTERM, _term)
    started = dt.datetime.now(dt.timezone.utc).isoformat(); status = 0
    try:
        mints = rows(pl.get_logs(addrs, [pl.TR, pl.ZERO], b0, end, "mints6"))
        burns = rows(pl.get_logs(addrs, [pl.TR, None, [pl.ZERO, pl.DEAD]], b0, end, "burns6"))
        summary = {}
        for sym, (a, dep) in toks.items():
            a = a.lower(); d = os.path.join(out, sym); os.makedirs(d, exist_ok=True)
            m = [r for r in mints if r["token"] == a]; bz = [r for r in burns if r["token"] == a and r["to"] == "0x" + "0" * 40]
            bd = [r for r in burns if r["token"] == a and r["to"] == "0x000000000000000000000000000000000000dead"]
            early = [r for r in m + bz + bd if r["block"] < dep]
            for n, data in (("mints", m), ("burns_to_zero", bz), ("burns_to_dead", bd)):
                with open(os.path.join(d, n + ".jsonl"), "w") as f:
                    for r in data: f.write(json.dumps(r) + "\n")
            ts0 = pl.call_uint(a, "0x18160ddd", dep - 1, f"{sym} totalSupply start"); ts1 = pl.call_uint(a, "0x18160ddd", end, f"{sym} totalSupply end")
            sm, sb, sd = sum(r["value"] for r in m), sum(r["value"] for r in bz), sum(r["value"] for r in bd)
            rec = {"token": a, "symbol": sym, "blocks": [dep, end], "totalSupply_start": ts0, "totalSupply_end": ts1, "n_mints": len(m),
                   "n_burns_to_zero": len(bz), "n_to_dead": len(bd), "sum_mints": sm, "sum_burns_to_zero": sb, "sum_to_dead": sd,
                   "logs_before_deploy_block": len(early), "supply_identity_gap": pl.gap(ts0, sm, -sb, ts1)}
            json.dump(rec, open(os.path.join(d, "reconcile.json"), "w"), indent=1, default=str); summary[sym] = rec
        if pl.FAILURES: status = 2
        json.dump({"tokens": summary, "lookup_failures": pl.FAILURES}, open(os.path.join(out, "stage1_summary.json"), "w"), indent=1, default=str)
    except pl.FetchAborted as e:
        status = 3; json.dump({"aborted": pl.redact(e), "failures": pl.FAILURES}, open(os.path.join(out, "ABORTED.json"), "w"), indent=1)
    finally:
        S = pl.STATS; S["started_utc"], S["finished_utc"], S["exit_status"] = started, dt.datetime.now(dt.timezone.utc).isoformat(), status
        n = len([f for f in os.listdir(out) if f.startswith("requests_run")]) + 1
        json.dump({k: (dict(v) if isinstance(v, Counter) else v) for k, v in S.items()}, open(os.path.join(out, f"requests_run{n:03d}.json"), "w"), indent=1)
    print(json.dumps({"exit_status": status, "attempts": pl.STATS["attempts_total"], "est_credits": pl.STATS["est_credits"],
                      "cache_hits": pl.STATS["cache_hits"], "429": pl.STATS["rate_limited_429"], "failures": len(pl.FAILURES)}))
    sys.exit(status)

if __name__ == "__main__":
    main()
