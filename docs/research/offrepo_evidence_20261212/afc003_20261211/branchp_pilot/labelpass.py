"""Pilot step 4: full-history Transfer logs FROM and TO the frozen traced label set (labels_v1.json, traced=True),
one address-list x topic-OR-list query per aligned 10,000-block span. Same rpc/get_logs/counting/credit budget as
pilot_logs_v2.py; resumable (existing spans are skipped without loading). Usage:
python3 -I -B labelpass.py LABELS_JSON TOKENS_JSON END_BLOCK OUT_DIR"""
import importlib.util, json, os, sys, signal, datetime as dt
from collections import Counter
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("pl", os.path.join(here, "pilot_logs_v2.py")); pl = importlib.util.module_from_spec(spec); spec.loader.exec_module(pl)
labels = json.load(open(sys.argv[1]))["labels"]; toks = json.load(open(sys.argv[2])); end = int(sys.argv[3]); out = sys.argv[4]
addrs = sorted(v[0].lower() for v in toks.values()); b0 = min(v[1] for v in toks.values())
traced = sorted({v["address"] for v in labels.values() if v["traced"]}); pad = ["0x" + "0" * 24 + a[2:] for a in traced]
pl.CACHE = os.path.join(out, "span_cache"); os.makedirs(pl.CACHE, exist_ok=True)
def _term(s, f): raise pl.FetchAborted("terminated (time limit)")
signal.signal(signal.SIGTERM, _term)
started = dt.datetime.now(dt.timezone.utc).isoformat(); status = 0
try:
    for what, topics in (("lout", [pl.TR, pad]), ("lin", [pl.TR, None, pad])):
        x = b0
        while x <= end:
            y = min(end, x + pl.MAXSPAN - 1)
            if os.path.exists(os.path.join(pl.CACHE, f"{what}_{x}_{y}.json")): pl.STATS["cache_hits"] += 1
            else: pl.get_logs(addrs, topics, x, y, what)
            x = y + 1
except pl.FetchAborted as e:
    status = 3; pl.FAILURES.append({"aborted": pl.redact(e)})
finally:
    S = pl.STATS; S.update(started_utc=started, finished_utc=dt.datetime.now(dt.timezone.utc).isoformat(), exit_status=status,
                           failures=pl.FAILURES, n_traced=len(traced))
    json.dump({k: (dict(v) if isinstance(v, Counter) else v) for k, v in S.items()},
              open(os.path.join(out, f"requests_runL_{started.replace(':','')}.json"), "w"), indent=1, default=str)
print(json.dumps({"exit": status, "attempts": pl.STATS["attempts_total"], "est_credits": pl.STATS["est_credits"],
                  "cache_hits": pl.STATS["cache_hits"], "429": pl.STATS["rate_limited_429"], "spans": len(os.listdir(pl.CACHE))}))
sys.exit(status)
