"""Find deployment block of each token (archive eth_getCode bisection) and the last block before a UTC date.
Uses pilot_logs_v2.rpc (same credential handling and request counting). Writes blocks.json and requests_find_blocks.json."""
import json, os, sys, importlib.util, datetime as dt

here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("p", os.path.join(here, "pilot_logs_v2.py"))
p = importlib.util.module_from_spec(spec); spec.loader.exec_module(p)
TOKENS = {"UNI": "0x1f9840a85d5af5bf1d1762f925bdaddc4201f984", "CRV": "0xD533a949740bb3306d119CC777fa900bA034cd52",
          "LDO": "0x5a98fcbea516cf06857215779fd812ca3bef1b32", "ENA": "0x57e114B691Db790C35207b2e685D4A43181e6061",
          "ZRO": "0x6985884C4392D348587B19cb9eAAf157F13271cd", "EIGEN": "0xec53bF9167f50cDEB3Ae105f56099aaaB9061F83"}


def ok(method, params):
    res, kind, detail = p.rpc(method, params)
    if kind != "ok":
        raise SystemExit(f"{method} failed: {kind} {detail}")
    return res


head = int(ok("eth_blockNumber", []), 16)
out = {"endpoint": p.URL_SHOWN, "head": head, "tokens": {}}
for name, a in TOKENS.items():
    lo, hi = 0, head
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if ok("eth_getCode", [a, hex(mid)]) not in ("0x", ""):
            hi = mid
        else:
            lo = mid
    out["tokens"][name] = {"address": a, "deploy_block": hi}
    print(name, hi, flush=True)
end_ts = int(dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc).timestamp())
lo, hi = 20_000_000, head
while hi - lo > 1:
    mid = (lo + hi) // 2
    if int(ok("eth_getBlockByNumber", [hex(mid), False])["timestamp"], 16) < end_ts:
        lo = mid
    else:
        hi = mid
out["end_block_last_before_2026-12-01"] = lo
out["requests"] = {k: (dict(v) if hasattr(v, "items") else v) for k, v in p.STATS.items()}
json.dump(out, open(sys.argv[1], "w"), indent=1)
print("end block", lo, "attempts", p.STATS["attempts_total"])
