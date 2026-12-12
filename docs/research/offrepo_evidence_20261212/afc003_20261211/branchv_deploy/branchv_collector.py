"""AFC-003 Branch V forward evidence collector (point-in-time, revision-free). Read-only public endpoints, no credentials.

Spec: AFC003_FEASIBILITY_20261211.md §6 as amended by AFC003_FOLLOWUP_20261211.md §4. Universe: the 8 RA-1 tokens.
Each run writes raw/<UTC date>/run_<HHMMSS>Z/: every raw response gzipped, plus manifest.json with retrieval UTC, URL or
method, HTTP status, raw SHA-256 and stored-file SHA-256. Failures are recorded, never filled from later data.
Gross on-chain flows are immutable history, fetched from the last completed block forward (state/flow_cursor.json).
Usage: python3 -I -B branchv_collector.py --root /var/lib/cryptkeep-branchv
Exit: 0 all fetches ok; 1 at least one fetch failed (recorded); 2 run could not start."""
import gzip, hashlib, json, os, sys, time, urllib.request, urllib.error, datetime as dt

VERSION = "branchv-collector 1.3 (2026-12-11)"
UA = {"User-Agent": "cryptkeep-research-branchv", "content-type": "application/json"}
UNIVERSE = ["UNI", "AAVE", "CRV", "SKY", "ETH", "JTO", "PUMP", "HYPE"]
ERC20 = {"UNI": "0x1f9840a85d5af5bf1d1762f925bdaddc4201f984", "AAVE": "0x7fc66500c84a76ad7e9c93437bfc5ac33e2ddae9",
         "CRV": "0xd533a949740bb3306d119cc777fa900ba034cd52", "SKY": "0x56072c95faa701256059aa122697b133aded9279"}
SOLANA = {"JTO": "jtojtomepa8beP8AuQc6eXt5FriJwfFMwQx2v2f9mCL", "PUMP": "pumpCmXqMfrsAkQ5r49WcJnRayYRqmXz6ae8H7H9Dfn"}
COINGECKO_IDS = "uniswap,aave,curve-dao-token,sky,ethereum,jito-governance-token,pump-fun,hyperliquid"
HYPE_TOKEN_ID = "0x0d01dc56dcaaca66ad901c959b4011ec"
HL_AF = "0xfefefefefefefefefefefefefefefefefefefefe"
EVM_RPCS = ["https://ethereum-rpc.publicnode.com", "https://eth.drpc.org"]   # publicnode: getLogs <=5,000 blocks, recent state only; drpc: 100 blocks
RPC_WINDOW = {"https://ethereum-rpc.publicnode.com": 2000, "https://eth.drpc.org": 100}   # tested from the server 2026-12-11
BAD = set()   # endpoints that rate-limited this run are skipped for the rest of the run
SOL_RPC = "https://api.mainnet-beta.solana.com"
TR = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
ZERO = "0x" + "0" * 64
DEAD = "0x" + "0" * 24 + "000000000000000000000000000000000000dead"
WINDOW = 2000           # flow window; a window an endpoint rejects is re-fetched in that endpoint's own window size
CONFIRMATIONS = 64
MAX_FLOW_WINDOWS = 400  # per run (~40,000 blocks); a backlog is cleared over later runs


def now():
    return dt.datetime.now(dt.timezone.utc)


class Run:
    def __init__(self, root):
        self.root = root
        t = now(); self.started = t
        self.dir = os.path.join(root, "raw", t.strftime("%Y-%m-%d"), "run_" + t.strftime("%H%M%S") + "Z")
        os.makedirs(self.dir, exist_ok=False)
        self.entries = []; self.failures = 0

    def save(self, name, source, status, body, error=None, extra=None):
        e = {"name": name, "source": source, "retrieved_utc": now().isoformat(), "status": status,
             "raw_bytes": len(body) if body else 0, "raw_sha256": hashlib.sha256(body).hexdigest() if body else None,
             "file": None, "file_sha256": None, "error": error}
        if extra: e.update(extra)
        if body:
            fn = name + ".json.gz"; data = gzip.compress(body, mtime=0)
            with open(os.path.join(self.dir, fn), "wb") as f:
                f.write(data)
            e["file"], e["file_sha256"] = fn, hashlib.sha256(data).hexdigest()
        ok = error is None and status == 200 and bool(body)
        if not ok: self.failures += 1
        e["ok"] = ok
        self.entries.append(e)
        return ok


def http(url, payload=None, tries=4, timeout=60, fail_fast_429=False):
    """Returns (status, body_bytes, error). Retries transport errors, 429 and 5xx with backoff."""
    data = json.dumps(payload).encode() if payload is not None else None
    last = None
    for t in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, r.read(), None
        except urllib.error.HTTPError as e:
            last = (e.code, None, f"HTTP {e.code}")
            if e.code not in (429, 500, 502, 503, 504) or (e.code == 429 and fail_fast_429): return last
        except Exception as e:
            last = (None, None, f"{type(e).__name__}: {str(e)[:120]}")
        if t < tries - 1: time.sleep((10 if last and last[0] == 429 else 3) * (t + 1))   # 429: 10+20+30+40 s
    return last


def fetch(run, name, url, payload=None, extra=None):
    st, body, err = http(url, payload)
    if err is None and payload is not None:          # JSON-RPC: an error object is a failure, not data
        try:
            j = json.loads(body)
            if isinstance(j, dict) and j.get("error"): err = "rpc error: " + json.dumps(j["error"])[:200]
        except Exception as e:
            err = f"unparseable: {type(e).__name__}"
    run.save(name, url if payload is None else {"url": url, "body": payload}, st, body, err, extra)
    return json.loads(body) if (err is None and body) else None


def rpc(method, params, endpoints=None):
    """EVM JSON-RPC over the keyless endpoints in order; returns (result, endpoint, error). An endpoint answering 429
    (HTTP or JSON) is skipped for the rest of the run."""
    err = "no endpoint available"
    for u in (endpoints or EVM_RPCS):
        if u in BAD: continue
        st, body, err = http(u, {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}, tries=5)   # 429: backoff 3+6+9+12 s first
        if st == 429: BAD.add(u); continue
        if err is None:
            j = json.loads(body)
            if "result" in j: return j["result"], u, None
            err = "rpc error: " + json.dumps(j.get("error"))[:200]
            if "rate limit" in err.lower(): BAD.add(u)
    return None, None, err


def get_logs_window(a, b, topics):
    """One flow window; on rejection, each endpoint is tried in its own window size. Returns (logs, error)."""
    err = None
    for u in EVM_RPCS:
        if u in BAD: continue
        w = RPC_WINDOW[u]; out = []; x = a; ok = True
        while x <= b:
            y = min(b, x + w - 1)
            time.sleep(2)                                   # pacing: the keyless endpoints rate-limit bursts of getLogs
            res, _, err = rpc("eth_getLogs", [{"address": list(ERC20.values()), "fromBlock": hex(x), "toBlock": hex(y), "topics": topics}], [u])
            if err: ok = False; break
            out.extend(res); x = y + 1
        if ok: return out, None
    return None, err


def evm_state(run):
    head, ep, err = rpc("eth_blockNumber", [])
    if head is None:
        run.save("evm_state", "eth_blockNumber", None, None, err); return None
    blk = int(head, 16) - CONFIRMATIONS
    blkobj, _, err2 = rpc("eth_getBlockByNumber", [hex(blk), False])
    out = {"block": blk, "block_hash": (blkobj or {}).get("hash"), "block_timestamp": int((blkobj or {}).get("timestamp", "0x0"), 16),
           "endpoint": ep, "tokens": {}, "errors": []}
    if err2: out["errors"].append(err2)
    for sym, a in ERC20.items():
        r = {}
        for label, data in (("totalSupply", "0x18160ddd"), ("balance_0x0", "0x70a08231" + "0" * 64),
                            ("balance_dead", "0x70a08231" + DEAD[2:])):
            res, _, e = rpc("eth_call", [{"to": a, "data": data}, hex(blk)])
            if e or res in (None, "0x"): out["errors"].append(f"{sym} {label}: {e or 'empty'}"); r[label] = None
            else: r[label] = str(int(res, 16))
        out["tokens"][sym] = r
    body = json.dumps(out).encode()
    run.save("evm_state", {"methods": ["eth_blockNumber", "eth_getBlockByNumber", "eth_call"], "endpoints": EVM_RPCS}, 200, body,
             None if not out["errors"] else "; ".join(out["errors"])[:300])
    return blk


def evm_flows(run, safe_head):
    """Mint and burn Transfer logs for the ERC-20 universe, cursor-based, 100-block windows. ETH base fee via eth_feeHistory."""
    cpath = os.path.join(run.root, "state", "flow_cursor.json")
    cur = json.load(open(cpath)) if os.path.exists(cpath) else {"next_block": safe_head - 7199, "started_note": "first run: last ~7,200 blocks"}
    a = cur["next_block"]; logs = []; fee = []; errors = []; done_to = a - 1; windows = 0
    while a <= safe_head and windows < MAX_FLOW_WINDOWS:
        b = min(safe_head, a + WINDOW - 1); ok = True
        for topics in ([TR, ZERO], [TR, None, [ZERO, DEAD]]):
            res, e = get_logs_window(a, b, topics)
            if e: errors.append(f"getLogs {a}-{b}: {e}"); ok = False; break
            logs.extend(res)
        if not ok: break
        done_to = b; a = b + 1; windows += 1
    fa = cur["next_block"]
    while fa <= done_to:                                   # base fee and gas-used ratio per block (ETH burn = base fee x gas used)
        n = min(1024, done_to - fa + 1)
        res, _, e = rpc("eth_feeHistory", [hex(n), hex(fa + n - 1), []])
        if e: errors.append(f"feeHistory {fa}: {e}"); break
        gl, _, _ = rpc("eth_getBlockByNumber", [hex(fa + n - 1), False])
        fee.append({"from": fa, "count": n, "feeHistory": res, "gasLimit_at_last_block": (gl or {}).get("gasLimit")})
        fa += n
    out = {"from_block": cur["next_block"], "to_block": done_to, "safe_head": safe_head, "windows": windows,
           "backlog_blocks": safe_head - done_to, "logs": logs, "eth_fee_history": fee, "errors": errors}
    run.save("evm_flows", {"methods": ["eth_getLogs", "eth_feeHistory"], "endpoints": EVM_RPCS, "window": WINDOW, "endpoint_windows": RPC_WINDOW,
                           "skipped_rate_limited": sorted(BAD)}, 200,
             json.dumps(out).encode(), "; ".join(errors)[:300] if errors else None,
             {"from_block": out["from_block"], "to_block": done_to, "n_logs": len(logs), "backlog_blocks": out["backlog_blocks"]})
    if done_to >= cur["next_block"]:
        os.makedirs(os.path.dirname(cpath), exist_ok=True)
        json.dump({"next_block": done_to + 1, "updated_utc": now().isoformat()}, open(cpath + ".tmp", "w")); os.replace(cpath + ".tmp", cpath)


def identity_register(run, currencies):
    """Append-only register of identity fields for the universe; a row is added only when a field changes."""
    path = os.path.join(run.root, "registers", "identity_register.jsonl"); os.makedirs(os.path.dirname(path), exist_ok=True)
    last = {}
    if os.path.exists(path):
        for line in open(path):
            r = json.loads(line); last[r["currency"]] = r["fields"]
    added = 0
    with open(path, "a") as f:
        for c in currencies or []:
            if c.get("id") not in UNIVERSE: continue
            fields = {"status": c.get("status"), "default_network": c.get("default_network"),
                      "networks": sorted([n.get("id"), n.get("contract_address"), n.get("status")] for n in c.get("supported_networks", []))}
            if last.get(c["id"]) != fields:
                f.write(json.dumps({"currency": c["id"], "first_seen_utc": run.started.isoformat(), "source": "coinbase /currencies",
                                    "run": os.path.relpath(run.dir, run.root), "fields": fields}) + "\n"); added += 1
    return added


def main():
    root = sys.argv[sys.argv.index("--root") + 1] if "--root" in sys.argv else "/var/lib/cryptkeep-branchv"
    try:
        run = Run(root)
    except Exception as e:
        print("cannot start run:", e); sys.exit(2)
    t0 = run.started
    for dtp in ("dailyFees", "dailyRevenue", "dailyHoldersRevenue"):
        fetch(run, f"defillama_overview_{dtp}", "https://api.llama.fi/overview/fees?excludeTotalDataChart=true"
              f"&excludeTotalDataChartBreakdown=true&dataType={dtp}")
    products = fetch(run, "coinbase_products", "https://api.exchange.coinbase.com/products")
    currencies = fetch(run, "coinbase_currencies", "https://api.exchange.coinbase.com/currencies")
    day = (t0 - dt.timedelta(days=1)).strftime("%Y-%m-%d")
    for p in sorted((p["id"] for p in products or [] if p.get("base_currency") in UNIVERSE and p.get("quote_currency") in ("USD", "EUR"))):
        fetch(run, f"coinbase_candle_{p}", f"https://api.exchange.coinbase.com/products/{p}/candles?granularity=86400"
              f"&start={day}T00:00:00Z&end={day}T23:59:59Z", extra={"candle_day_utc": day}); time.sleep(0.3)
    fetch(run, "coingecko_markets", f"https://api.coingecko.com/api/v3/coins/markets?vs_currency=usd&ids={COINGECKO_IDS}")
    fetch(run, "hyperliquid_hype_tokenDetails", "https://api.hyperliquid.xyz/info", {"type": "tokenDetails", "tokenId": HYPE_TOKEN_ID})
    fetch(run, "hyperliquid_af_spotClearinghouseState", "https://api.hyperliquid.xyz/info", {"type": "spotClearinghouseState", "user": HL_AF})
    for sym, mint in SOLANA.items():
        fetch(run, f"solana_getTokenSupply_{sym}", SOL_RPC, {"jsonrpc": "2.0", "id": 1, "method": "getTokenSupply", "params": [mint]})
    blk = evm_state(run)
    if blk is not None: evm_flows(run, blk)
    added = identity_register(run, currencies)
    man = {"version": VERSION, "started_utc": t0.isoformat(), "finished_utc": now().isoformat(), "entries": run.entries,
           "n_entries": len(run.entries), "n_failed": run.failures, "identity_rows_added": added}
    json.dump(man, open(os.path.join(run.dir, "manifest.json"), "w"), indent=1)
    json.dump({"last_run_dir": os.path.relpath(run.dir, root), "finished_utc": man["finished_utc"], "n_entries": len(run.entries),
               "n_failed": run.failures, "failed": [e["name"] for e in run.entries if not e["ok"]]},
              open(os.path.join(root, "last_run.json"), "w"), indent=1)
    print(json.dumps({"run": os.path.relpath(run.dir, root), "entries": len(run.entries), "failed": run.failures}))
    sys.exit(1 if run.failures else 0)


if __name__ == "__main__":
    main()
