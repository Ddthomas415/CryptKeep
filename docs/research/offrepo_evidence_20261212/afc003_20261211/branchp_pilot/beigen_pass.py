"""EIGEN two-ledger reconciliation, acquisition step: bEIGEN Transfer logs that change bEIGEN supply or move bEIGEN into
or out of the EIGEN wrapper. Set A: topic1 in {0x0, EIGEN} (mints; unwrap payouts). Set B: topic2 in {0x0, dead, EIGEN}
(burns; wraps and backing deposits). One query per aligned 10,000-block span from the bEIGEN deployment block.
Same rpc/get_logs/counting/credit budget as pilot_logs_v2.py; resumable.
Usage: python3 -I -B beigen_pass.py DEPLOY_BLOCK END_BLOCK OUT_DIR"""
import importlib.util, json, os, sys, signal, datetime as dt
from collections import Counter
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("pl", os.path.join(here, "pilot_logs_v2.py")); pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)
BE = "0x83e9115d334d248ce39a6f36144aeab5b3456e75"; E = "0xec53bf9167f50cdeb3ae105f56099aaab9061f83"
b0, end, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; EP = "0x" + "0" * 24 + E[2:]
pl.CACHE = os.path.join(out, "span_cache"); os.makedirs(pl.CACHE, exist_ok=True)
def _term(s, f): raise pl.FetchAborted("terminated (time limit)")
signal.signal(signal.SIGTERM, _term)
started = dt.datetime.now(dt.timezone.utc).isoformat(); status = 0
try:
    for what, topics in (("bA", [pl.TR, [pl.ZERO, EP]]), ("bB", [pl.TR, None, [pl.ZERO, pl.DEAD, EP]])):
        x = b0
        while x <= end:
            y = min(end, x + pl.MAXSPAN - 1)
            if os.path.exists(os.path.join(pl.CACHE, f"{what}_{x}_{y}.json")): pl.STATS["cache_hits"] += 1
            else: pl.get_logs(BE, topics, x, y, what)
            x = y + 1
except pl.FetchAborted as e:
    status = 3; pl.FAILURES.append({"aborted": pl.redact(e)})
finally:
    S = pl.STATS; S.update(started_utc=started, finished_utc=dt.datetime.now(dt.timezone.utc).isoformat(), exit_status=status, failures=pl.FAILURES)
    json.dump({k: (dict(v) if isinstance(v, Counter) else v) for k, v in S.items()}, open(os.path.join(out, f"requests_runB_{started.replace(':','')}.json"), "w"), indent=1, default=str)
print(json.dumps({"exit": status, "attempts": pl.STATS["attempts_total"], "est_credits": pl.STATS["est_credits"], "spans": len(os.listdir(pl.CACHE))}))
sys.exit(status)
