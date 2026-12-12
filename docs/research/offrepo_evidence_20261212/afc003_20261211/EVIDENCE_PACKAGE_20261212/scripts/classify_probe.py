"""Pilot step 3 evidence: contract-code probes for every node in the discovery graphs, at the stage-1 end block.
Read-only eth_call / eth_getStorageAt; Sourcify names for proxy implementations. A probe that reverts or returns
empty is recorded as such (it is evidence that the function does not exist), never as zero.
Usage: python3 -I -B classify_probe.py OUT_JSON"""
import importlib.util, json, os, sys, glob, urllib.request, datetime as dt
from collections import Counter
spec = importlib.util.spec_from_file_location("pl", "pilot_logs_v2.py"); pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)
END = 26531541; TM = "0xf73a1260d222f447210581ddf212d915c09a3249"
S = {'getOwners()':'0xa0e67e2b','getThreshold()':'0xe75235b8','vestingAmount()':'0x00728f76','vestingEnd()':'0x84a1931f',
     'recipient()':'0x66d003ac','merkleRoot()':'0x2eb4a7ab','initial_locked_supply()':'0x21dc49b4','end_time()':'0x16243356',
     'appId()':'0x80afdea8','owner()':'0x8da5cb5b','beneficiary()':'0x38af3eed','duration()':'0x0fb5a6b4','rewardsToken()':'0xd1af0c7d'}
IMPL = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
def call(to, data):
    res, kind, det = pl.rpc("eth_call", [{"to": to, "data": data}, hex(END)])
    if kind == "ok": return res if res not in ("0x", "") else "EMPTY"
    return f"ERR:{kind}:{str(det)[:60]}"
def sourcify(a):
    try:
        r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://sourcify.dev/server/v2/contract/1/{a}?fields=compilation", headers={"User-Agent": "research"}), timeout=10))
        return (r.get("compilation") or {}).get("fullyQualifiedName")
    except Exception as e: return f"none ({type(e).__name__})"
import signal
def _term(sg, fr): raise pl.FetchAborted("terminated (time limit); per-node results are saved and the run resumes")
signal.signal(signal.SIGTERM, _term)
outp = sys.argv[1]; res = json.load(open(outp)) if os.path.exists(outp) else {}
st = dt.datetime.now(dt.timezone.utc).isoformat(); status = 0
try:
  for f in sorted(glob.glob("trace/*/discovery.json")) + ["trace_ext/ZRO/discovery.json"]:
      d = json.load(open(f)); sym = d["symbol"]
      if sym == "ZRO" and f.startswith("trace/"): continue
      for n, v in d["nodes"].items():
          key = f"{sym}:{n}"
          if key in res: continue
          r = {"symbol": sym, "address": n, "hop": v["hop"], "received": str(v["received_from_traced"]), "is_contract": v["is_contract_at_window_end"],
               "sourcify": (v.get("sourcify") or {}).get("name")}
          code, kind, _ = pl.rpc("eth_getCode", [n, hex(END)]); r["has_code_at_end"] = (code not in ("0x", "")) if kind == "ok" else None
          if r["has_code_at_end"]:
              r["probes"] = {s: call(n, sel) for s, sel in S.items()}
              slot, k2, _ = pl.rpc("eth_getStorageAt", [n, IMPL, hex(END)])
              impl = "0x" + slot[-40:] if k2 == "ok" and int(slot, 16) else None
              r["eip1967_impl"] = impl; r["impl_sourcify"] = sourcify(impl) if impl else None
          if sym == "LDO":
              vl = call(TM, "0x97f2562a" + n[2:].rjust(64, "0")); r["ldo_vestingsLengths"] = vl
              if vl.startswith("0x") and int(vl, 16):
                  r["ldo_vestings"] = [call(TM, "0x3e05a36d" + n[2:].rjust(64, "0") + hex(i)[2:].rjust(64, "0")) for i in range(min(int(vl, 16), 5))]
          res[key] = r
          json.dump(res, open(outp + ".tmp", "w"), indent=1); os.replace(outp + ".tmp", outp)
except pl.FetchAborted as e:
    status = 3; pl.FAILURES.append({"aborted": str(e)})
finally:
    os.makedirs("trace/_probes", exist_ok=True)
    pl.STATS.update(started_utc=st, finished_utc=dt.datetime.now(dt.timezone.utc).isoformat(), exit_status=status, failures=pl.FAILURES)
    json.dump({k: (dict(v) if isinstance(v, Counter) else v) for k, v in pl.STATS.items()}, open(f"trace/_probes/requests_runT_{st.replace(':','')}.json", "w"), indent=1, default=str)
print("nodes", len(res), "attempts", pl.STATS["attempts_total"], "est_credits", pl.STATS["est_credits"], "status", status)
