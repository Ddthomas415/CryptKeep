"""Parallel prefetch for stage1_multi: fetches the same span-aligned getLogs (mints6, burns6) for one contiguous slice
of spans into the shared span cache, so stage1_multi.py later reconciles from cache. Same rpc/get_logs/counting/budget.
Usage: python3 -I -B prefetch6.py TOKENS_JSON END_BLOCK OUT_DIR WORKER_INDEX N_WORKERS"""
import importlib.util, json, os, sys, signal, datetime as dt
from collections import Counter
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("pl", os.path.join(here, "pilot_logs_v2.py")); pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)
toks = json.load(open(sys.argv[1])); end = int(sys.argv[2]); out = sys.argv[3]; w, n = int(sys.argv[4]), int(sys.argv[5])
addrs = sorted(v[0].lower() for v in toks.values()); b0 = min(v[1] for v in toks.values())
pl.CACHE = os.path.join(out, "span_cache"); os.makedirs(pl.CACHE, exist_ok=True)
nspans = (end - b0) // pl.MAXSPAN + 1; per = -(-nspans // n)
a = b0 + w * per * pl.MAXSPAN; b = min(end, b0 + (w + 1) * per * pl.MAXSPAN - 1)
def _term(s, f): raise pl.FetchAborted("terminated (time limit)")
signal.signal(signal.SIGTERM, _term)
started = dt.datetime.now(dt.timezone.utc).isoformat(); status = 0
try:
    if a <= b:
        # skip spans already cached without loading them (loading ~1,000 cached files per chunk was the bottleneck)
        for what, topics in (("mints6", [pl.TR, pl.ZERO]), ("burns6", [pl.TR, None, [pl.ZERO, pl.DEAD]])):
            x = a
            while x <= b:
                y = min(b, x + pl.MAXSPAN - 1)
                if os.path.exists(os.path.join(pl.CACHE, f"{what}_{x}_{y}.json")): pl.STATS["cache_hits"] += 1
                else: pl.get_logs(addrs, topics, x, y, what)
                x = y + 1
except pl.FetchAborted as e:
    status = 3; pl.FAILURES.append({"aborted": pl.redact(e)})
finally:
    S = pl.STATS; S.update(started_utc=started, finished_utc=dt.datetime.now(dt.timezone.utc).isoformat(), exit_status=status, slice=[a, b], failures=pl.FAILURES)
    json.dump({k: (dict(v) if isinstance(v, Counter) else v) for k, v in S.items()},
              open(os.path.join(out, f"requests_runP{w}_{started.replace(':','')}.json"), "w"), indent=1, default=str)
print(json.dumps({"w": w, "slice": [a, b], "exit": status, "attempts": pl.STATS["attempts_total"], "est_credits": pl.STATS["est_credits"],
                  "cache_hits": pl.STATS["cache_hits"], "429": pl.STATS["rate_limited_429"], "failures": len(pl.FAILURES)}))
sys.exit(status)
