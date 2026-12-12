# Branch P pilot plan (fixed before any keyed acquisition) — 2026-12-11

**Script:** `pilot_logs.py`, sha256 be99a5a0… (Mac: `cryptkeep_data_archive/afc003_20261211/branchp_pilot/`).

**Credential handling:**
- The script reads the key file only from the path in `INFURA_KEY_FILE`.
- It never prints the key or writes it anywhere.
- The endpoint is recorded as `https://mainnet.infura.io/v3/[REDACTED]`.

## Keyless validation run: LDO genesis window, blocks 11,473,216–11,473,515
**Results:**
- **Supply identity:** totalSupply(end) = Σ mints − Σ burns to 0x0. Gap **0**; mints total 1,000,000,000 LDO.
- **Balance identity** for the labelled genesis contract (start + inflows − outflows = end): gap **0**, after fixing a double-count defect (below).
- **Requests:** 19 calls, 15 of them `getLogs`.

**Defect found and fixed:** in run 1, inflows to labelled addresses counted mints twice (once as label inflows, once as mints). Run 1 output is kept as `test_keyless_ldo_run1_bug/`; run 2 is correct.

**What the test shows (label depth):** with only the first hop labelled, all 1B LDO appears as a "gross unlock" in the genesis block, because the downstream vesting contracts aren't labelled yet. Unlock figures are meaningless until each allocation chain is traced to its end points.

## Pilot (the six tokens: UNI, CRV, LDO, ENA, ZRO, EIGEN)
**Steps:**
1. Find each token's deployment block (archive `eth_getCode` bisection).
2. Mint and burn logs from deployment to a fixed end block (last block of 2026-11-30).
3. **Hop-by-hop label tracing.** Starting from each genesis or allocation recipient:
   - classify every recipient receiving at least 1% of initial supply within the allocation chain as one of:
     - vesting or locked contract;
     - treasury or multisig;
     - distributor (airdrop or merkle);
     - exchange or market maker;
     - end holder;
   - source each label from protocol documentation, contract code (verified source name) or a dated public label;
   - mark unresolved recipients **UNRESOLVED**, never assumed.
4. Run `pilot_logs.py` with the frozen label set and reconcile.
5. For **ZRO** (OFT), record Ethereum-ledger flows and identify bridge mint/burn events separately. Global supply is out of scope (other chains' ledgers aren't covered), and ZRO is reported as **partial coverage**.

**Gate before any expansion.** All three must hold:

| Gate | Condition |
|---|---|
| **Accounting accuracy** | Supply identity gap = 0 for every token. Balance identity gap = 0 for every labelled address. Internal transfers within the labelled set are kept separate from unlocks, and returns are recorded separately. |
| **Coverage** | At least 95% of each token's allocation supply resolves to an end classification (≤ 5% UNRESOLVED), for at least 5 of the 6 tokens (ZRO counted as partial). |
| **Request consumption** | Total Infura usage for the pilot stays within one day's free quota. It is measured, not assumed: calls and log counts come from `requests.json`, checked against Infura's dashboard figure, which you supply. |

If the pilot fails a gate, I report it and don't expand. If it passes, expansion covers eligible ERC-20s in batches, with the same checks applied to each batch.

## Status
- **Blocked:** the key file isn't present at the proposed path (checked 2026-12-11 ~15:15Z by file name only).
- **Blocked:** the server is still unreachable. The pinned SSH method produced no response within 40 s, consistent with the pending Tailscale check.
