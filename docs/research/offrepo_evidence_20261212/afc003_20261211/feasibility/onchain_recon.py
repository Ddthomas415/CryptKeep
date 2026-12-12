"""RA-1 on-chain reconciliation via a keyless public endpoint (eth.drpc.org). Read-only JSON-RPC.
(1) UNI totalSupply at dated blocks; (2) ETH base-fee and blob-fee burn per 2025 quarter from eth_feeHistory.
Usage: python3 -I -B onchain_recon.py OUT_JSON"""
import json, sys, time, urllib.request, datetime as dt

RPC = "https://eth.drpc.org"
UNI = "0x1f9840a85d5aF5bf1D1762F925BDADdC4201F984"
calls = 0


def rpc(method, params, tries=6):
    global calls
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    for t in range(tries):
        try:
            req = urllib.request.Request(RPC, data=body, headers={"content-type": "application/json", "User-Agent": "research"})
            r = json.load(urllib.request.urlopen(req, timeout=60))
            calls += 1
            if "result" in r:
                return r["result"]
            err = r.get("error")
        except Exception as e:
            err = str(e)
        time.sleep(1.5 * (t + 1))
    raise RuntimeError(f"{method} failed: {err}")


def block_ts(n):
    return int(rpc("eth_getBlockByNumber", [hex(n), False])["timestamp"], 16)


def block_at(ts):
    """Last block with timestamp < ts."""
    lo, hi = 21_000_000, int(rpc("eth_blockNumber", []), 16)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if block_ts(mid) < ts:
            lo = mid
        else:
            hi = mid
    return lo


def utc(s):
    return int(dt.datetime.fromisoformat(s).replace(tzinfo=dt.timezone.utc).timestamp())


out = {"rpc": RPC, "retrieved_utc": dt.datetime.now(dt.timezone.utc).isoformat()}
dates = ["2025-01-01", "2025-04-01", "2025-07-01", "2025-10-01", "2025-12-24", "2026-01-01", "2026-01-08"]
blocks = {d: block_at(utc(d)) for d in dates}
out["boundary_blocks_last_before_date"] = blocks
# (1) UNI totalSupply
out["uni_total_supply"] = {d: int(rpc("eth_call", [{"to": UNI, "data": "0x18160ddd"}, hex(b)]), 16) / 1e18 for d, b in blocks.items()}
print("UNI", out["uni_total_supply"], flush=True)
# (2) ETH burn per quarter
q = [("2025Q1", "2025-01-01", "2025-04-01"), ("2025Q2", "2025-04-01", "2025-07-01"),
     ("2025Q3", "2025-07-01", "2025-10-01"), ("2025Q4", "2025-10-01", "2026-01-01")]


def max_blob_gas(blk):
    # approximate max blob gas per block by fork (documented constants; INFERRED mapping by block)
    if blk < 22_431_084:      # before Pectra (2025-05-07): 6 blobs
        return 6 * 131072
    if blk < 23_935_694:      # Pectra to Fusaka (2025-12-03): 9 blobs
        return 9 * 131072
    return 15 * 131072        # BPO1 era approximation (from 2025-12-09); labelled approximate


res = {}
for name, a, b in q:
    start, end = blocks[a] + 1, blocks[b]        # blocks with ts in [a, b)
    base_wei, blob_wei, nblocks = 0, 0, 0
    n = start
    while n <= end:
        cnt = min(1024, end - n + 1)
        newest = n + cnt - 1
        fh = rpc("eth_feeHistory", [hex(cnt), hex(newest), []])
        gl = int(rpc("eth_getBlockByNumber", [hex(n), False])["gasLimit"], 16)
        bf = [int(x, 16) for x in fh["baseFeePerGas"][:cnt]]
        ratio = fh["gasUsedRatio"][:cnt]
        bbf = [int(x, 16) for x in fh.get("baseFeePerBlobGas", ["0x0"] * (cnt + 1))[:cnt]]
        bratio = fh.get("blobGasUsedRatio", [0] * cnt)[:cnt]
        for j in range(cnt):
            base_wei += bf[j] * ratio[j] * gl
            blob_wei += bbf[j] * bratio[j] * max_blob_gas(n + j)
        nblocks += cnt
        n += cnt
    res[name] = {"blocks": nblocks, "first": start, "last": end, "base_fee_burn_eth": base_wei / 1e18,
                 "blob_fee_burn_eth_approx": blob_wei / 1e18}
    print(name, res[name], "calls", calls, flush=True)
out["eth_burn"] = res
out["calls"] = calls
json.dump(out, open(sys.argv[1], "w"), indent=1)
