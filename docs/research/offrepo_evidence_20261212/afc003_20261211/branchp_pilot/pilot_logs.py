"""Branch P pilot: event-log acquisition and accounting reconciliation for one ERC-20.
Credential: read from the file named by env INFURA_KEY_FILE (never printed, never written). Without it, uses a keyless
endpoint with 100-block windows (test mode). Every request is counted; URLs are written redacted.

Usage: python3 -I -B pilot_logs.py TOKEN_ADDR DEPLOY_BLOCK END_BLOCK OUT_DIR [LABELS_JSON]
Outputs: mints.jsonl, burns.jsonl (to 0x0 and 0x..dEaD), label_out.jsonl, label_in.jsonl, reconcile.json, requests.json
"""
import json, os, sys, time, urllib.request, urllib.error, hashlib, datetime as dt

TR = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
ZERO = "0x" + "0" * 64
DEAD = "0x" + "0" * 24 + "000000000000000000000000000000000000dead"
key_file = os.environ.get("INFURA_KEY_FILE")
if key_file:
    with open(key_file) as f:
        _KEY = f.read().strip()
    URL, URL_SHOWN, MAXSPAN = f"https://mainnet.infura.io/v3/{_KEY}", "https://mainnet.infura.io/v3/[REDACTED]", 50_000
else:
    _KEY = None
    URL, URL_SHOWN, MAXSPAN = "https://eth.drpc.org", "https://eth.drpc.org", 100
STATS = {"endpoint": URL_SHOWN, "calls": 0, "getLogs_calls": 0, "split_retries": 0, "errors": 0, "logs_returned": 0}


def rpc(method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for t in range(6):
        try:
            req = urllib.request.Request(URL, data=body, headers={"content-type": "application/json", "User-Agent": "research"})
            r = json.load(urllib.request.urlopen(req, timeout=120))
            STATS["calls"] += 1
            if "result" in r:
                return r["result"], None
            return None, r.get("error")
        except urllib.error.HTTPError as e:
            STATS["errors"] += 1
            if e.code in (400, 413):
                return None, {"http": e.code}
        except Exception:
            STATS["errors"] += 1
        time.sleep(1.5 * (t + 1))
    return None, {"error": "retries exhausted"}


def get_logs(addr, topics, a, b):
    """Fetch logs in [a,b], splitting ranges on 'too many results' or range errors."""
    out, stack = [], [(a, b)]
    while stack:
        x, y = stack.pop()
        if y - x + 1 > MAXSPAN:
            mid = x + MAXSPAN - 1
            stack.append((mid + 1, y)); stack.append((x, mid)); continue
        res, err = rpc("eth_getLogs", [{"address": addr, "fromBlock": hex(x), "toBlock": hex(y), "topics": topics}])
        STATS["getLogs_calls"] += 1
        if err is not None:
            if x == y:
                raise RuntimeError(f"cannot fetch block {x}: {err}")
            STATS["split_retries"] += 1
            mid = (x + y) // 2
            stack.append((mid + 1, y)); stack.append((x, mid)); continue
        out.extend(res)
    STATS["logs_returned"] += len(out)
    return out


def rows(logs):
    r = []
    for l in logs:
        r.append({"block": int(l["blockNumber"], 16), "tx": l["transactionHash"], "logIndex": int(l["logIndex"], 16),
                  "from": "0x" + l["topics"][1][-40:], "to": "0x" + l["topics"][2][-40:], "value": int(l["data"], 16)})
    r.sort(key=lambda z: (z["block"], z["logIndex"]))
    return r


def call_uint(to, data, block):
    res, err = rpc("eth_call", [{"to": to, "data": data}, hex(block)])
    if res is None:
        return None
    return int(res, 16) if res not in ("0x", "") else 0   # "0x": no contract code at that block


def main():
    token, b0, b1, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    labels = json.load(open(sys.argv[5])) if len(sys.argv) > 5 else {}
    os.makedirs(out, exist_ok=True)
    started = dt.datetime.now(dt.timezone.utc).isoformat()
    mints = rows(get_logs(token, [TR, ZERO], b0, b1))
    burns0 = rows(get_logs(token, [TR, None, ZERO], b0, b1))
    burnsD = rows(get_logs(token, [TR, None, DEAD], b0, b1))
    lab = [ "0x" + "0" * 24 + a.lower()[2:] for a in labels]
    lab_out = rows(get_logs(token, [TR, lab], b0, b1)) if lab else []
    lab_in = rows(get_logs(token, [TR, None, lab], b0, b1)) if lab else []
    for name, data in (("mints", mints), ("burns_to_zero", burns0), ("burns_to_dead", burnsD), ("label_out", lab_out), ("label_in", lab_in)):
        with open(os.path.join(out, name + ".jsonl"), "w") as f:
            for r in data:
                f.write(json.dumps(r) + "\n")
    # reconciliation
    ts_end = call_uint(token, "0x18160ddd", b1)
    ts_start = call_uint(token, "0x18160ddd", b0 - 1) or 0
    recon = {"token": token, "blocks": [b0, b1], "totalSupply_start": ts_start, "totalSupply_end": ts_end,
             "sum_mints": sum(r["value"] for r in mints), "sum_burns_to_zero": sum(r["value"] for r in burns0),
             "sum_to_dead": sum(r["value"] for r in burnsD)}
    recon["supply_identity_gap"] = (ts_start + recon["sum_mints"] - recon["sum_burns_to_zero"] - ts_end) if ts_end is not None else None
    lb = {}
    set_lab = {a.lower() for a in labels}
    for a in set_lab:
        bal0 = call_uint(token, "0x70a08231" + a[2:].rjust(64, "0"), b0 - 1) or 0
        bal1 = call_uint(token, "0x70a08231" + a[2:].rjust(64, "0"), b1)
        fin = sum(r["value"] for r in lab_in if r["to"] == a)   # lab_in already contains mints to labelled addresses
        fout = sum(r["value"] for r in lab_out if r["from"] == a)
        internal_out = sum(r["value"] for r in lab_out if r["from"] == a and r["to"] in set_lab)
        lb[a] = {"label": labels.get(a) or labels.get(a.lower()), "bal_start": bal0, "bal_end": bal1, "inflows": fin,
                 "outflows": fout, "internal_outflows": internal_out,
                 "balance_identity_gap": (bal0 + fin - fout - bal1) if bal1 is not None else None}
    recon["labels"] = lb
    # gross unlock to non-locked addresses (outflows from set to outside set), excluding internal moves
    recon["gross_unlock_out_of_set"] = sum(r["value"] for r in lab_out if r["to"] not in set_lab)
    recon["returns_into_set_from_outside"] = sum(r["value"] for r in lab_in if r["from"] not in set_lab and r["from"] != "0x" + "0" * 40)
    json.dump(recon, open(os.path.join(out, "reconcile.json"), "w"), indent=1, default=str)
    STATS["started_utc"], STATS["finished_utc"] = started, dt.datetime.now(dt.timezone.utc).isoformat()
    json.dump(STATS, open(os.path.join(out, "requests.json"), "w"), indent=1)
    print(json.dumps({"supply_identity_gap": recon["supply_identity_gap"], "mints": len(mints), "burns0": len(burns0),
                      "dead": len(burnsD), "lab_out": len(lab_out), "lab_in": len(lab_in), **STATS}))


if __name__ == "__main__":
    main()
