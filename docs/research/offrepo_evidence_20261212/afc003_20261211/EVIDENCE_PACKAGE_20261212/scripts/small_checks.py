"""Small archive lookups for the pilot (read-only): bEIGEN deployment block (getCode bisection), the 1,017.75 frozen
LDO at the compromised address, and the TokenManager vesting entries created by the 2022 restoration and 2025 revesting.
Writes ldo_governance/small_checks.json and a requests file counted against the daily cap."""
import importlib.util, json, os, signal, datetime as dt
from collections import Counter
spec = importlib.util.spec_from_file_location("pl", "pilot_logs_v2.py"); pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)
END = 26531541; L = "0x5a98fcbea516cf06857215779fd812ca3bef1b32"; TM = "0xf73a1260d222f447210581ddf212d915c09a3249"
BE = "0x83e9115d334d248ce39a6f36144aeab5b3456e75"
def _term(s, f): raise pl.FetchAborted("terminated")
signal.signal(signal.SIGTERM, _term)
st = dt.datetime.now(dt.timezone.utc).isoformat(); out = {"generated_utc": st}
try:
    lo, hi = 17000000, 18366276                          # bEIGEN code exists at hi? bisection for first block with code
    if pl.code_exists(BE, hi):
        while hi - lo > 1:
            m = (lo + hi) // 2
            if pl.code_exists(BE, m): hi = m
            else: lo = m
        out["bEIGEN_deploy_block"] = hi
    else:
        out["bEIGEN_deploy_block"] = "not deployed by 18,366,276; search later range"
    out["ldo_balance_compromised_0x48acf41d_at_end"] = str(pl.call_uint(L, "0x70a08231" + "48acf41d10a063f9a6b718b9aad2e2ff5b319ca2".rjust(64, "0"), END, "ldo bal compromised"))
    for who in ("e15232f912d92077bf4fad50dd7bfb0347aef821", "a8107de483f9623390d543b77c8e4bbb6f7af752"):
        n = pl.call_uint(TM, "0x97f2562a" + who.rjust(64, "0"), END, f"vestingsLengths {who}")
        vs = []
        for i in range(n or 0):
            r, kind, _ = pl.rpc("eth_call", [{"to": TM, "data": "0x3e05a36d" + who.rjust(64, "0") + hex(i)[2:].rjust(64, "0")}, hex(END)])
            if kind == "ok" and len(r) >= 2 + 64 * 5:
                w = [int(r[2 + 64 * k: 2 + 64 * (k + 1)], 16) for k in range(5)]
                vs.append({"id": i, "amount": str(w[0]), "start": w[1], "cliff": w[2], "vesting_end": w[3], "revokable": w[4], "start_utc": dt.datetime.utcfromtimestamp(w[1]).isoformat(), "cliff_utc": dt.datetime.utcfromtimestamp(w[2]).isoformat(), "end_utc": dt.datetime.utcfromtimestamp(w[3]).isoformat()})
            else: vs.append({"id": i, "raw": r, "kind": kind})
        out[f"vestings_0x{who}"] = vs
except pl.FetchAborted as e:
    out["aborted"] = str(e)
finally:
    out["failures"] = pl.FAILURES
    json.dump(out, open("ldo_governance/small_checks.json", "w"), indent=1, default=str)
    pl.STATS.update(started_utc=st, finished_utc=dt.datetime.now(dt.timezone.utc).isoformat())
    json.dump({k: (dict(v) if isinstance(v, Counter) else v) for k, v in pl.STATS.items()}, open(f"ldo_governance/requests_small_{st.replace(':','')}.json", "w"), indent=1, default=str)
print(json.dumps(out, default=str)[:1500])
