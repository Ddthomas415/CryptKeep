"""Branch P pilot v2: event-log acquisition and accounting reconciliation for one ERC-20.

Changes from v1 (be99a5a0):
- Failed lookups are never treated as zero. A zero is accepted only when eth_getCode proves no contract existed
  at that block; every other failure is recorded and makes the affected identity UNAVAILABLE.
- getLogs ranges are split only on provider range/result-size errors; transport or other errors abort the run
  (no silent partial data).
- Every HTTP attempt is counted: per method, successes, JSON-RPC errors, HTTP status errors, rate limits (429),
  transport failures and retries.
Credential: read from the file named by env INFURA_KEY_FILE; never printed or written. Without it, a keyless
endpoint with 100-block windows is used (test mode). The endpoint is written redacted.

Usage: python3 -I -B pilot_logs_v2.py TOKEN_ADDR DEPLOY_BLOCK END_BLOCK OUT_DIR [LABELS_JSON]
Credit budget: env CREDIT_BUDGET caps estimated credits per run (every attempt counted); reaching it aborts with exit 3.
Exit code: 0 complete; 2 lookup failures recorded (identities UNAVAILABLE); 3 acquisition aborted.
"""
import json, os, sys, time, urllib.request, urllib.error, datetime as dt
from collections import Counter

TR = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
ZERO = "0x" + "0" * 64
DEAD = "0x" + "0" * 24 + "000000000000000000000000000000000000dead"
PACE = float(os.environ.get("PACE", "0.3"))
CREDITS = {"eth_getLogs": 255}     # Infura published credit cost; every other method used here: 80 (CLAIMED, docs)
CREDIT_BUDGET = int(os.environ.get("CREDIT_BUDGET", "0"))   # remaining estimated credits allowed for this run; 0 = no cap
RANGE_HINTS = ("more than", "range", "too many", "limit exceeded", "10000 results", "response size", "query timeout")

key_file = os.environ.get("INFURA_KEY_FILE")
if key_file:
    with open(key_file) as f:
        _KEY = f.read().strip()
    URL, URL_SHOWN, MAXSPAN = f"https://mainnet.infura.io/v3/{_KEY}", "https://mainnet.infura.io/v3/[REDACTED]", int(os.environ.get("MAXSPAN", "10000"))   # Infura free tier: 10,000-block getLogs cap (observed)
else:
    _KEY = None
    URL, URL_SHOWN, MAXSPAN = "https://eth.drpc.org", "https://eth.drpc.org", 100

STATS = {"endpoint": URL_SHOWN, "attempts_total": 0, "attempts_by_method": Counter(), "success_by_method": Counter(),
         "rpc_error_by_method": Counter(), "http_status": Counter(), "rate_limited_429": 0, "transport_failures": 0,
         "retries": 0, "range_splits": 0, "logs_returned": 0, "cache_hits": 0,
         "est_credits": 0, "credit_budget": CREDIT_BUDGET}
CACHE = None
FAILURES = []           # every failed lookup or aborted fetch, with context (no URL)


def redact(s):
    s = str(s)
    return s.replace(_KEY, "[REDACTED]") if _KEY else s


def rpc(method, params, max_tries=6):
    """Returns (result, kind, detail). kind: ok | range | rpc_error | http_error | transport."""
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    last = None
    for t in range(max_tries):
        time.sleep(PACE)                               # fixed pacing to stay under the provider's rate limit
        if t > 0:
            STATS["retries"] += 1
        STATS["attempts_total"] += 1
        STATS["attempts_by_method"][method] += 1
        STATS["est_credits"] += CREDITS.get(method, 80)   # every attempt counted, including failed and rate-limited ones
        if CREDIT_BUDGET and STATS["est_credits"] > CREDIT_BUDGET:
            raise FetchAborted("estimated credit budget reached; completed spans are cached and the run can resume")
        try:
            req = urllib.request.Request(URL, data=body, headers={"content-type": "application/json", "User-Agent": "research"})
            r = json.load(urllib.request.urlopen(req, timeout=120))
        except FetchAborted:                           # time-limit or budget abort must never be swallowed as a transport error
            raise
        except urllib.error.HTTPError as e:
            STATS["http_status"][str(e.code)] += 1
            if e.code == 429:
                STATS["rate_limited_429"] += 1
                time.sleep(min(60, 5 * (t + 1))); last = ("http_error", 429); continue
            if e.code in (400, 413):
                return None, "range" if method == "eth_getLogs" else "http_error", e.code
            last = ("http_error", e.code); time.sleep(2 * (t + 1)); continue
        except Exception as e:
            STATS["transport_failures"] += 1
            last = ("transport", redact(type(e).__name__)); time.sleep(2 * (t + 1)); continue
        if "result" in r:
            STATS["success_by_method"][method] += 1
            return r["result"], "ok", None
        err = r.get("error") or {}
        STATS["rpc_error_by_method"][method] += 1
        msg = redact(err.get("message", "")).lower()
        if "too many requests" in msg or "rate limit" in msg:      # JSON-body rate limit (Infura -32005): back off, never split
            STATS["rate_limited_429"] += 1; STATS["rpc_rate_limited"] = STATS.get("rpc_rate_limited", 0) + 1
            time.sleep(min(60, 5 * (t + 1))); last = ("rpc_error", "rate limited"); continue
        STATS.setdefault("rpc_error_messages", Counter())[msg[:80]] += 1
        if method == "eth_getLogs" and (err.get("code") == -32005 or any(h in msg for h in RANGE_HINTS)):
            return None, "range", err.get("code")
        if err.get("code") in (-32603, -32000) and "revert" not in msg:
            last = ("rpc_error", err.get("code")); time.sleep(2 * (t + 1)); continue     # transient server error
        return None, "rpc_error", {"code": err.get("code"), "message": msg[:120]}
    return None, last[0] if last else "transport", last[1] if last else None


class FetchAborted(Exception):
    pass


def get_logs(addr, topics, a, b, what):
    out, stack = [], [(a, b)]
    while stack:
        x, y = stack.pop()
        if y - x + 1 > MAXSPAN:
            mid = x + MAXSPAN - 1
            stack.append((mid + 1, y)); stack.append((x, mid)); continue
        cpath = os.path.join(CACHE, f"{what}_{x}_{y}.json") if CACHE else None
        if cpath and os.path.exists(cpath):
            out.extend(json.load(open(cpath))); STATS["cache_hits"] += 1; continue
        if cpath and os.path.exists(cpath[:-5] + ".split") and x < y:   # known oversized span: split without re-asking
            STATS["split_marker_hits"] = STATS.get("split_marker_hits", 0) + 1
            mid = (x + y) // 2; stack.append((mid + 1, y)); stack.append((x, mid)); continue
        res, kind, detail = rpc("eth_getLogs", [{"address": addr, "fromBlock": hex(x), "toBlock": hex(y), "topics": topics}])
        if kind == "ok":
            if cpath:
                json.dump(res, open(cpath + ".tmp", "w")); os.replace(cpath + ".tmp", cpath)
            out.extend(res); continue
        if kind == "range" and x < y:
            STATS["range_splits"] += 1
            if cpath: open(cpath[:-5] + ".split", "w").write(str(detail))
            mid = (x + y) // 2
            stack.append((mid + 1, y)); stack.append((x, mid)); continue
        FAILURES.append({"what": f"getLogs {what}", "blocks": [x, y], "kind": kind, "detail": detail})
        raise FetchAborted(f"getLogs {what} failed at blocks {x}-{y}: {kind} {detail}")
    STATS["logs_returned"] += len(out)
    return out


def rows(logs):
    r = [{"block": int(l["blockNumber"], 16), "tx": l["transactionHash"], "logIndex": int(l["logIndex"], 16),
          "from": "0x" + l["topics"][1][-40:], "to": "0x" + l["topics"][2][-40:], "value": int(l["data"], 16)} for l in logs]
    r.sort(key=lambda z: (z["block"], z["logIndex"]))
    return r


def code_exists(addr, block):
    res, kind, detail = rpc("eth_getCode", [addr, hex(block)])
    if kind != "ok":
        FAILURES.append({"what": f"getCode {addr}@{block}", "kind": kind, "detail": detail})
        return None
    return res not in ("0x", "")


def call_uint(to, data, block, what):
    """uint256 eth_call. Returns int, 0 only if no contract existed at the block, or None (failure recorded)."""
    res, kind, detail = rpc("eth_call", [{"to": to, "data": data}, hex(block)])
    if kind == "ok" and res not in ("0x", "") and res is not None:
        return int(res, 16)
    if kind == "ok":                                  # empty return: zero only if the contract did not exist yet
        ex = code_exists(to, block)
        if ex is False:
            return 0
        FAILURES.append({"what": what, "block": block, "kind": "empty_return_with_code" if ex else "getCode_failed"})
        return None
    FAILURES.append({"what": what, "block": block, "kind": kind, "detail": detail})
    return None


def gap(*parts_and_end):
    *parts, end = parts_and_end
    if end is None or any(p is None for p in parts):
        return "UNAVAILABLE (lookup failed)"
    return sum(parts) - end


def main():
    token, b0, b1, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    labels = {k.lower(): v for k, v in (json.load(open(sys.argv[5])) if len(sys.argv) > 5 else {}).items()}
    os.makedirs(out, exist_ok=True)
    global CACHE
    CACHE = os.path.join(out, "span_cache"); os.makedirs(CACHE, exist_ok=True)
    import signal
    def _term(signum, frame):
        raise FetchAborted("terminated (time limit); completed spans are cached and the run can resume")
    signal.signal(signal.SIGTERM, _term)
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    status = 0
    try:
        mints = rows(get_logs(token, [TR, ZERO], b0, b1, "mints"))
        burns_all = rows(get_logs(token, [TR, None, [ZERO, DEAD]], b0, b1, "burns_zero_or_dead"))   # one topic-OR query
        burns0 = [r for r in burns_all if r["to"] == "0x" + "0" * 40]
        burnsD = [r for r in burns_all if r["to"] == "0x000000000000000000000000000000000000dead"]
        assert len(burns0) + len(burnsD) == len(burns_all), "burn split mismatch"
        lab = ["0x" + "0" * 24 + a[2:] for a in labels]
        lab_out = rows(get_logs(token, [TR, lab], b0, b1, "label_out")) if lab else []
        lab_in = rows(get_logs(token, [TR, None, lab], b0, b1, "label_in")) if lab else []
        for name, data in (("mints", mints), ("burns_to_zero", burns0), ("burns_to_dead", burnsD),
                           ("label_out", lab_out), ("label_in", lab_in)):
            with open(os.path.join(out, name + ".jsonl"), "w") as f:
                for r in data:
                    f.write(json.dumps(r) + "\n")
        ts_start = call_uint(token, "0x18160ddd", b0 - 1, "totalSupply start")
        ts_end = call_uint(token, "0x18160ddd", b1, "totalSupply end")
        sm, sb, sd = (sum(r["value"] for r in x) for x in (mints, burns0, burnsD))
        recon = {"token": token, "blocks": [b0, b1], "totalSupply_start": ts_start, "totalSupply_end": ts_end,
                 "sum_mints": sm, "sum_burns_to_zero": sb, "sum_to_dead": sd,
                 "supply_identity_gap": gap(ts_start, sm, -sb, ts_end)}
        lb = {}
        for a, lab_name in labels.items():
            bal0 = call_uint(token, "0x70a08231" + a[2:].rjust(64, "0"), b0 - 1, f"balance start {a}")
            bal1 = call_uint(token, "0x70a08231" + a[2:].rjust(64, "0"), b1, f"balance end {a}")
            fin = sum(r["value"] for r in lab_in if r["to"] == a)          # includes mints to a
            fout = sum(r["value"] for r in lab_out if r["from"] == a)
            lb[a] = {"label": lab_name, "bal_start": bal0, "bal_end": bal1, "inflows": fin, "outflows": fout,
                     "internal_outflows": sum(r["value"] for r in lab_out if r["from"] == a and r["to"] in labels),
                     "balance_identity_gap": gap(bal0, fin, -fout, bal1)}
        recon["labels"] = lb
        recon["gross_unlock_out_of_set"] = sum(r["value"] for r in lab_out if r["to"] not in labels)
        recon["internal_transfers_within_set"] = sum(r["value"] for r in lab_out if r["to"] in labels)
        recon["returns_into_set_from_outside"] = sum(r["value"] for r in lab_in
                                                     if r["from"] not in labels and r["from"] != "0x" + "0" * 40)
        recon["mints_into_set"] = sum(r["value"] for r in mints if r["to"] in labels)
        recon["mints_outside_set"] = sum(r["value"] for r in mints if r["to"] not in labels)
        if FAILURES:
            status = 2
        recon["lookup_failures"] = FAILURES
        json.dump(recon, open(os.path.join(out, "reconcile.json"), "w"), indent=1, default=str)
    except FetchAborted as e:
        status = 3
        json.dump({"aborted": redact(e), "failures": FAILURES}, open(os.path.join(out, "ABORTED.json"), "w"), indent=1)
    finally:
        STATS["started_utc"], STATS["finished_utc"] = started, dt.datetime.now(dt.timezone.utc).isoformat()
        STATS["exit_status"] = status
        n = len([f for f in os.listdir(out) if f.startswith("requests_run")]) + 1
        json.dump({k: (dict(v) if isinstance(v, Counter) else v) for k, v in STATS.items()},
                  open(os.path.join(out, f"requests_run{n}.json"), "w"), indent=1)
    print(json.dumps({"exit_status": status, "attempts_total": STATS["attempts_total"],
                      "attempts_by_method": dict(STATS["attempts_by_method"]), "failures": len(FAILURES)}))
    sys.exit(status)


if __name__ == "__main__":
    main()
