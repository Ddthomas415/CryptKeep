# AFC-003 — final data feasibility follow-up (2026-12-11)

**Scope:**
- Prepared under the owner's follow-up instruction; uses part of the remaining RA-1 budget.
- No account, credential, collection job, experiment, spending or repository change.
- **Network use:** keyless public endpoints only: eth.drpc.org, the Hyperliquid info API (already used in RA-1), and public documentation pages.
- Completed RA-1 work is not repeated. `RA1_REPORT_20261211.md` and its verification are unchanged.

**Labels:** SHOWN (retrieved or computed now), CLAIMED (a source says so), INFERRED.

## 1. Retirement categories (replace the single "R" and "held P"; no double counting)

Each unit of value is assigned to exactly one category at the time it occurs. A later conversion is recorded as a dated transfer between categories, never back-dated.

| Code | Category | Test (point in time) | Custodial non-staker benefits? |
|---|---|---|---|
| R_irr | Irreversible retirement | Supply-reducing burn, or transfer to an address with no known key (0x…dEaD, 0x0, documented burn address) | Yes |
| R_gov | Governance-committed retirement | Keyless system address, retrievable only by protocol upgrade or hard fork, **plus** a dated binding commitment not to retrieve | Yes, conditionally (reversal risk = governance) |
| P_ctl | Protocol-controlled holding | Keyless or system address retrievable by protocol logic or upgrade, **no** commitment | Not yet (contingent) |
| P_held | Discretionary held repurchase | Treasury or multisig holdings bought with revenue | Not yet (contingent) |
| D | Distribution | Paid to stakers, lockers or ve-holders | Only if entitled (custodial: no) |
| I_mint | New issuance | totalSupply increase (or protocol emission) | Dilution |
| I_unl | Unlock of previously issued tokens | Transfer out of a labelled vesting, treasury or locked address into circulation | Dilution |
| K | Reclassification | Change in a vendor's "circulating" figure with no on-chain flow | Neither (accounting only) |

**How the branches use these:**
- **Branch V** reports R_irr, R_gov, P_ctl and P_held yields **separately**. Held repurchases (P_ctl, P_held) are preserved as their own economic channel:
  - they remove tradable float while held;
  - they carry a contingent claim, since they can later be converted to R (as PUMP did) or re-issued;
  - their conversion events are dated and testable.

  They are never summed with R without an explicit, pre-stated weight.
- **Branch P** uses I_mint + I_unl (gross dilution). R enters only Branch V. K is reported, never scored.

## 2. HYPE: non-circulating fund against irreversible retirement (resolved as far as evidence allows)

**Evidence:**
- **SHOWN** (Hyperliquid info API, 2026-12-11 13:22Z):
  - the Assistance Fund (AF) address `0xfefe…fe` holds **50,212,798 HYPE**;
  - it is listed under `nonCirculatingUserBalances`;
  - `totalSupply` 998,571,295 **includes** it: total = circulating 300,622,133 + non-circulating 288,743,711 + future emissions 409,205,451 (verifier-confirmed);
  - true burn addresses hold 1,673.8 HYPE (0x0) and 3.0 HYPE (0xdead).
- **CLAIMED** (The Block, 2025-12-17):
  - the AF is "a system address with no private key";
  - the tokens are "mathematically irretrievable without a hard fork";
  - a Yes vote is "binding social consensus to never authorize a protocol upgrade to access this address";
  - about 37M HYPE; vote closed 2025-12-21 04:00 UTC.
  - The article does **not** say whether later AF purchases are covered.
- **SHOWN against CLAIMED:** the AF now holds about 50.2M, so roughly 13M HYPE (INFERRED from the two figures) were added after the vote. The protocol's API classes the whole balance as non-circulating.

**Classification:**
- **Before 2025-12-21:** **P_ctl**. Keyless and protocol-controlled, but no commitment, so retrievable by upgrade.
- **The ~37M recognised by the vote:** **R_gov** from 2025-12-21. This is not R_irr: reversal needs a hard fork, which the commitment forbids but code doesn't prevent.
- **AF purchases after the vote:** **P_ctl unless and until** a dated record extends the commitment to them. That record has **not been found** (UNVERIFIED either way). The protocol's "non-circulating" label is K-type accounting, not a commitment.
- **Supply:** total supply, as protocol code reports it, is unchanged by the "burn". Vendors and press reporting a total-supply reduction are making an accounting choice.

**What would settle the post-vote purchases:** a Hyper Foundation or validator statement, or protocol documentation, dated, that covers ongoing AF purchases. Public desk research is enough to look for it; no authorization is needed.

## 3. UNI on-chain reconciliation (SHOWN, eth.drpc.org archive calls, 2026-12-11; `raw/uni_burn_addresses_drpc.txt`, `raw/onchain_recon_drpc.json`)

| Date (block) | totalSupply | Balance of 0x…dEaD |
|---|---|---|
| 2025-01-01 → 2025-12-24 (24,078,750) | 1,000,000,000 (unchanged all year) | 49,577 on 12-24 |
| 2026-01-01 (24,136,052) | 1,000,000,000 | **100,077,580** |
| 2026-01-08 | 1,000,000,000 | 100,173,580 |
| 2026-03-01 | 1,000,000,000 | 101,473,580 |
| 2026-06-01 | 1,000,000,000 | 104,873,580 |
| 2026-10-01 | 1,000,000,000 | 112,429,581 |
| 2026-12-10 | 1,000,000,000 | 115,519,581 |

**Findings:**
- **The 100M retroactive burn executed between 2025-12-24 and 2026-01-01, as a transfer to 0x…dEaD.** That is R_irr by convention, but totalSupply stays 1B. Any supply measure built on totalSupply shows **zero** retirement.
- **Ongoing burns from the fee switch** were about 15.4M UNI from 2026-01-01 to 2026-12-10 (115.52M − 100.08M).
- **The CMC derived-supply anomaly** (+15.87% in the week to 2025-12-28, then −13.71%) fits a **100M move from treasury (non-circulating) to the dead address being counted as circulating for one snapshot, then corrected**: 100M is about 15.9% of the roughly 630M circulating then. INFERRED: the magnitude matches; the vendor's internal steps aren't visible. That is a K event, not issuance.

## 4. ETH on-chain reconciliation (SHOWN; `raw/onchain_recon_drpc.json`)
**Method:** base-fee burn per block = baseFeePerGas × gasUsedRatio × gasLimit, from `eth_feeHistory` in 1,024-block chunks. gasLimit is sampled at each chunk's first block. Blob-fee burn is approximate: blobGasUsedRatio × fork-era maximum blob gas, with the Fusaka and BPO-era maximum approximated. Calls: 5,277. Block ranges run from the last block before each quarter start to the last block before the next.

| Quarter | Blocks | Base-fee burn (ETH) | Blob burn (ETH, approx.) | × average Coinbase ETH-USD close | DefiLlama ETH holders revenue | Ratio |
|---|---|---|---|---|---|---|
| 2025 Q1 | 644,444 | 47,178.4 | 1,475.1 | $129.98M (avg $2,672) | $150.81M | 0.862 |
| 2025 Q2 | 650,339 | 21,349.5 | 522.9 | $48.02M (avg $2,196) | $50.15M | 0.957 |
| 2025 Q3 | 658,570 | 14,896.8 | 0.02 | $58.64M (avg $3,936) | $56.18M | 1.044 |
| 2025 Q4 | 656,809 | 7,757.4 | 28.0 | $26.83M (avg $3,446) | $28.30M | 0.948 |

**Reading:**
- **On-chain burn and the vendor's figures agree within about 5% in Q2–Q4.**
- **Q1's −14% is consistent with the conversion method** (INFERRED). I converted using the quarter's simple average price, while DefiLlama converts each day. In Q1 2025, burns and prices were both higher early in the quarter (ETH fell from about $3,300 to about $1,800), so average-price conversion understates the dollar value.
- **A day-weighted conversion would settle this.** It needs a per-day aggregation pass (about 5,300 more keyless calls); not done.
- **ETH-denominated 2025 burn** is about 93,200 ETH including approximate blob fees. That figure is SHOWN, but the blob component and the gasLimit sampling are approximations.
- **Classification:** ETH burns are R_irr (fees destroyed), and ETH issuance to validators is I_mint. Issuance was **not** reconstructed here: it isn't available from fee history.

## 5. Can a free archive-node provider support a meaningful Branch P?

**Provider facts:**
- **SHOWN:** eth.drpc.org (keyless, no account) served archive `eth_call` at 2025 blocks, `eth_getLogs` over a 100-block range, and `eth_feeHistory` at historical blocks.
- **SHOWN:** publicnode refuses archive calls without a personal token; 1rpc.io was at its usage limit.
- **CLAIMED** (Chainstack comparison, 2026-12-02), for free tiers that need accounts or keys:

  | Provider | Archive | Log range | Quota |
  |---|---|---|---|
  | Alchemy | yes | 10 blocks | 30M CU a month |
  | Infura | yes | no block cap, 10k results | 3M credits a day |
  | Ankr | yes | 3,000 blocks | 200M credits a month |

  dRPC's free account plan: 50M CU per 30 days. Its keyless limits are undocumented, and it gives no service guarantee.
- **CLAIMED** (Etherscan docs): historical ERC-20 totalSupply and balance history are **PRO only**. Free plans have event logs and transfers (key required).
- **CLAIMED** (Helius plans): the Solana free plan gives 1M credits, needs an account, and it is not stated whether historical methods are included.

**What Branch P needs, and what free archive access can supply (INFERRED design):**

| Requirement | Free, keyless archive (EVM) | Gap |
|---|---|---|
| I_mint (new issuance) | **Yes, exactly:** `totalSupply` at each weekly decision block (1 call per token-week) | None for mintable ERC-20s |
| R_irr | **Yes:** balances of 0x0 and 0xdead plus documented burn addresses per token-week (2–3 calls) | Undocumented burn sinks |
| I_unl (unlocks) | **Yes, mechanically:** balances of labelled vesting, treasury and locked addresses per token-week | **The label list.** Addresses must be compiled per token from documentation, and labels found later are retrospective. Mitigation: freeze the label list with its sources before any test, and report label provenance dates. |
| Non-EVM tokens (Solana SPL, HyperCore, native L1 issuance such as SOL, ADA, DOT) | **No** | Needs an indexer or key (Helius, account), protocol-specific APIs, or paid data |

**Scale (INFERRED):** 50 ERC-20 tokens × (1 totalSupply + about 5 address balances) × 156 weeks ≈ 47,000 calls. On a keyless endpoint at a conservative 5–10 requests a second, that's about 1.5–3 hours. It is feasible but not guaranteed, since keyless limits are undocumented.

**Verdict:**
- **For EVM ERC-20 tokens, free keyless archive access can supply exact, immutable point-in-time I_mint and R_irr.** Branch P does **not** need an account for those parts.
- **The binding constraint for unlocks is labelling, not data access.**
- **Non-EVM tokens are out of reach without accounts or paid data.**
- **Coverage of the Coinbase universe:** how many Coinbase-tradable tokens are Ethereum ERC-20s is **not measured here**. The identity map has contract checks for 165 mapped products but doesn't record chains in a form that was checked. Counting that is a cheap desk step.

**What a meaningful Branch P needs:** at least about 30 eligible tokens per week for a cross-sectional test (the NEAR-1 convention). INFERRED: likely achievable from Ethereum ERC-20s since about 2022, if they make up a majority of Coinbase altcoins; unverified.

## 6. Minimal forward collection specification (for authorization; not deployed)

**Purpose:** a revision-free, point-in-time record for Branch V (entitlement-based holder yield, with held repurchases separate) and Branch P (gross dilution).

**Daily job, 00:30 UTC, read-only public endpoints:**
1. **DefiLlama overview snapshots** (all protocols in each response): `api.llama.fi/overview/fees?excludeTotalDataChart=true&excludeTotalDataChartBreakdown=true&dataType={dailyFees, dailyRevenue, dailyHoldersRevenue}`. Three calls a day.
   - Store the raw response plus retrieval time and SHA-256.
   - Fields used: per-protocol id, name, parent, chains, total24h/7d/30d/allTime, and a methodology hash (detects definition changes).
   - Endpoint shape is INFERRED from the per-protocol API already used; checking it is the first deployment test.
2. **On-chain state** (current state only, so no archive needed): for the frozen EVM token list, `totalSupply` plus balances of the frozen label list (burn sinks, treasury, vesting, AF-type addresses). About 6 calls per token a day.
3. **HYPE:** Hyperliquid `tokenDetails` (circulating, total, non-circulating balances), plus `spotClearinghouseState` for the AF. Two calls.
4. **Solana tokens** (PUMP, JTO and others, if included): `getTokenSupply` from a keyless public Solana RPC. Burn and treasury balances need token-account labels.
5. **Program registry** (append-only): per token, the dated program terms and category (R_irr / R_gov / P_ctl / P_held / D), with the source URL and the **first-seen timestamp**. Reviewed weekly. A change creates a new row, never an edit.

**Universe:**
- **Start:** the 8 RA-1 tokens.
- **Extension:** every Coinbase-tradable token whose DefiLlama protocol has non-zero holders revenue or a known buyback or burn program on the first collection day. The list is fixed on that day; later additions are dated.

**Storage:** daily raw files plus a manifest and SHA-256 sums. Estimated **50–150 MB a year compressed** (INFERRED; the overview responses dominate). Kept outside the repository, with the same archive convention as `cryptkeep_data_archive`.

**Operation:**
- **Where it runs (owner decision):**
  - the server, which is currently blocked by the Tailscale sign-in check;
  - the Mac, which sleeps, so days would be missed;
  - a cloud scheduled task, which would need somewhere persistent to write.
- **Monitoring:** a daily integrity check (file present, hash and parse) and a weekly gap report. Missing days are recorded as missing and never backfilled from later vintages, which would be revised data.
- Last November's collector failure went unnoticed because nothing monitored it; this design avoids that.

**Expected research value (INFERRED):**
- **After about 12 months:** about 52 weekly point-in-time cross-sections. With N likely 20–40, power for small yield premia stays low (AFC-003 §8). The main value is:
  - **(a)** the first revision-free measurement of entitlement-based holder yield;
  - **(b)** dated P→R conversion events (HYPE-type and PUMP-type), testable as events sooner;
  - **(c)** a validated dilution series for Branch P that replaces CMC's derived supply.
- **Cost:** no spend; minutes of compute a day.
- **Risk:** keyless endpoints can change or rate-limit.

## 7. Authorization requirements (specific)
1. **Forward collection job (§6):** approve the job and choose where it runs. Server access needs the Tailscale sign-in check completed.
2. **Historical EVM Branch P reconstruction (§5):**
   - **Data:** about 47,000 keyless archive calls, saved outside the repository.
   - **Desk work:** a frozen, sourced label list per token, compiled before any test.
   - **Effort:** about 1–2 sessions.
3. **Optional free-tier account** (Infura or Alchemy), only if keyless limits fail. This needs explicit approval for account creation and credential handling. It's not needed now.
4. **Non-EVM coverage** (Solana via Helius; HyperCore history via Hyperliquid's requester-pays archive): needs an account or **expenditure**. Not recommended until the EVM results justify it.
5. **Desk research** (no authorization needed): whether the HYPE AF commitment covers purchases after 2025-12-21, and the share of Coinbase tokens that are Ethereum ERC-20s.

## Sources
- The Block, Hyper Foundation proposal (2025-12-17): https://www.theblock.co/news/defi/2025-12-17-hyper-foundation-proposes-removing-1-billion-hype-tokens-from-circulating-supply-by-zeroing-out-hyperliquids-assistance-fund-383091
- Chainstack, "Free Ethereum RPC in 2026" (2026-12-02): https://chainstack.com/learn/compare/free-ethereum-rpc/
- Etherscan PRO endpoints: https://docs.etherscan.io/resources/pro-endpoints.md
- Helius plans: https://www.helius.dev/docs/billing/plans.md
