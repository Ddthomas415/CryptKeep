"""Follow-up archive lookups (read-only): bEIGEN deployment block (bisection 18.36M-26.53M); the 2025 revesting entry for
0xa8107de4 just after creation and its RevokeVesting events since; holder balance at the end block."""
import importlib.util, json, os, signal, datetime as dt
from collections import Counter
spec = importlib.util.spec_from_file_location("pl", "pilot_logs_v2.py"); pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)
END = 26531541; L = "0x5a98fcbea516cf06857215779fd812ca3bef1b32"; TM = "0xf73a1260d222f447210581ddf212d915c09a3249"
BE = "0x83e9115d334d248ce39a6f36144aeab5b3456e75"; H = "a8107de483f9623390d543b77c8e4bbb6f7af752"
REV = "0xafc516b1509f836efdc27d64d966d14f82ef53f456f0de74c12ac8a651a084cc"
def _term(s, f): raise pl.FetchAborted("terminated")
signal.signal(signal.SIGTERM, _term)
pl.CACHE = "ldo_governance/span_cache"; os.makedirs(pl.CACHE, exist_ok=True)
st = dt.datetime.now(dt.timezone.utc).isoformat(); out = json.load(open("ldo_governance/small_checks2.json")) if os.path.exists("ldo_governance/small_checks2.json") else {}
try:
    if "bEIGEN_deploy_block" not in out:
        lo, hi = 18366276, END
        while hi - lo > 1:
            m = (lo + hi) // 2
            if pl.code_exists(BE, m): hi = m
            else: lo = m
        out["bEIGEN_deploy_block"] = hi
    if "revesting_entry_at_creation" not in out:
        r, k, _ = pl.rpc("eth_call", [{"to": TM, "data": "0x3e05a36d" + H.rjust(64, "0") + "0" * 64}, hex(24089875)])
        w = [int(r[2 + 64 * i: 2 + 64 * (i + 1)], 16) for i in range(5)]
        out["revesting_entry_at_creation"] = {"amount": str(w[0]), "start_utc": dt.datetime.utcfromtimestamp(w[1]).isoformat(), "cliff_utc": dt.datetime.utcfromtimestamp(w[2]).isoformat(), "end_utc": dt.datetime.utcfromtimestamp(w[3]).isoformat(), "revokable": w[4]}
        out["holder_balance_at_end"] = str(pl.call_uint(L, "0x70a08231" + H.rjust(64, "0"), END, "holder bal end"))
    logs = pl.get_logs(TM, [REV, "0x" + "0" * 24 + H], 24089875, END, "revoke")
    out["revoke_events"] = [{"block": int(l["blockNumber"], 16), "tx": l["transactionHash"], "data": l["data"]} for l in logs]
except pl.FetchAborted as e:
    out["aborted"] = str(e)
finally:
    json.dump(out, open("ldo_governance/small_checks2.json", "w"), indent=1, default=str)
    pl.STATS.update(started_utc=st, finished_utc=dt.datetime.now(dt.timezone.utc).isoformat(), failures=pl.FAILURES)
    json.dump({k: (dict(v) if isinstance(v, Counter) else v) for k, v in pl.STATS.items()}, open(f"ldo_governance/requests_small2_{st.replace(':','')}.json", "w"), indent=1, default=str)
print(json.dumps(out, default=str)[:1500])
