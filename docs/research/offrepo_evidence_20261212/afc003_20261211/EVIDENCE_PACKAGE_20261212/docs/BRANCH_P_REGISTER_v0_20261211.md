# Branch P register v0: canonical ledger and locked addresses, representative sample (2026-12-11)

**Status:**
- **Desk work only:** keyless on-chain checks (eth.drpc.org) and public documentation, read in place.
- **No account or key.** The historical acquisition hasn't started; it needs an owner-approved free-tier account.
- **Register is append-only:** each row carries its source and the retrieval time; later corrections become new rows.

**Labels:** SHOWN (on-chain call, retrieval time in the evidence files), CLAIMED (documentation), UNVERIFIED.

**Sample:** chosen for mechanism diversity before expanding.

| Token | Mechanism |
|---|---|
| UNI | Fixed supply, governance-mintable, burns to a dead address |
| CRV | Continuous emission mint |
| LDO | Fixed supply, genesis allocation |
| ENA | Fixed supply, vesting ongoing |
| ZRO | Multichain (OFT) |
| EIGEN | Inflation mint plus unlocks |

## Ledger and issuance facts

| Token | Ethereum contract (Coinbase, 2026-10-19) | On-chain facts (SHOWN, 2026-12-11) | Documented issuance (CLAIMED) | Canonical-ledger class |
|---|---|---|---|---|
| UNI | 0x1f98…F984 | totalSupply 1,000,000,000; `minter()` = 0x1a9c…35bc (governance timelock; holds 262,247,996 UNI); burns sit at 0x…dEaD (115.5M on 2026-12-10) | Genesis 1B. Governance may mint (rate-limited); none minted to date, since totalSupply is unchanged. | Canonical Ethereum ERC-20 |
| CRV | 0xD533…cd52 | totalSupply 2,441,485,009; `minter()` = 0xd061…fce0 | Initial 1,303,030,303. Yearly emission epochs, reduced 2^(1/4) per year; only the Minter can mint (docs) | Canonical; emissions = gross mint (Transfer from 0x0 via Minter) |
| LDO | 0x5a98…1b32 | totalSupply 1,000,000,000. Deployed block 11,473,216 (2020-12-17). Genesis mint of **236,402,500 LDO** to 0xf73a…3249 (a contract), then distributed in the same block to 20+ recipients (2M–25M each) | Lido DAO treasury (Aragon Agent) and vesting escrows (TRP factory 0xDA1D…ADD0, CLAIMED) | Canonical. Allocation chain must be labelled hop by hop. |
| ENA | 0x57e1…6061 | totalSupply 15,000,000,000. Deployed block 19,371,662 (2024-03-05). Genesis mints: **3.75B → 0x688a…a67f** and **11.25B → 0xd4b3…9bc1**; both are contracts and both now hold **0**, so the tokens were moved on (later hops UNLABELLED) | Core contributors and investors: 1-year 25% cliff, then 3-year monthly vesting from TGE 2024-03-05 (docs). The 2026 tokenomics change ended investor monthly unlocks (CLAIMED, press) | Canonical. Allocation chain unlabelled beyond the first hop. |
| ZRO | 0x6985…71cd | totalSupply on Ethereum **725,034,281**, against a documented 1,000,000,000 total. `token()` returns itself and `oftVersion()` responds, so this is an **OFT** | 1B total; 514M unlocked as of 2026-06 (LayerZero blog, 2026-06-03) | **Burn-and-mint multichain.** The Ethereum ledger holds only about 72.5% of supply, so Ethereum totalSupply is **not** global supply. Other chains' ledgers are needed. |
| EIGEN | 0xec53…1F83 | totalSupply **1,872,775,525**, against an initial 1,673,646,668 (+11.9%) | 4% a year of initial supply, minted at claim periods via bEIGEN rights since 2024-09-28; 1-year lock, then 4% at the anniversary and 4% monthly for early contributors and investors (Eigen Foundation docs) | Canonical, with a wrapper (EIGEN/bEIGEN). Mint path via bEIGEN to be confirmed in logs. |

## Accounting rules (to prevent double counting)

**Gross mint (I_mint):** `Transfer` from 0x0 (and the bEIGEN path for EIGEN), dated by block.
- Tokens minted **into** a labelled locked address are **not dilution yet**. They count once as I_mint into the locked set, then as I_unl only when they leave that set.
- Dilution = I_mint to non-locked addresses + I_unl. Never I_mint + I_unl on the same tokens.

**Gross unlock (I_unl):** `Transfer` from the locked set to a non-locked address.
- Transfers **within** the locked set (allocation contract → vesting contract → multisig) are internal and are recorded separately.
- Returns to the set are recorded as negative flows, not netted silently.

**Burns:** recorded as R_irr. Includes:
- transfers to 0x0 or a dead address;
- custom burn events, where the token defines them.

**Bridge activity:**
- **OFT (ZRO):** sends burn on the source chain and mint on the destination chain. They are classified as bridge flows, not issuance or retirement. Global supply = Σ chain ledgers. Ethereum-only history is **incomplete** for ZRO.
- **Lock-and-mint bridges:** the escrow address is labelled non-circulating.

## Coverage implications so far
- **Labelling depth is the binding constraint.** The ENA and LDO genesis recipients pass tokens onward, so locked-set labels need hop-by-hop tracing through Transfer logs. That requires full-history log access, which needs a key.
- **Multichain tokens** (OFT-type) need non-Ethereum ledgers. Treat them as out of scope, or as partial coverage, until other chains' history is available.
- **Not yet established:**
  - **Actual usable historical coverage.** The weekly count of eligible Ethereum ERC-20s (30 or more from 2022) is an upper bound until each token's ledger class and labels are assigned.
  - **Representative-sample reconciliation.** It needs the key.

## Evidence (outside the repository)
- `register/onchain_pointer_checks.txt`: totalSupply, minter, owner and OFT calls, 2026-12-11 14:41Z.
- `register/genesis_distribution_probe.txt`: LDO and ENA deployment blocks and genesis Transfer logs, keyless, 100-block windows.
- `register/recipient_code_check.txt`: code presence and current balances of the key addresses.
- Documentation sources:
  - Ethena tokenomics: https://docs.ethena.fi/ena/tokenomics
  - Eigen Foundation key info: https://docs.eigenfoundation.org/eigen-token/key-info
  - LayerZero, "The ZRO token" (2026-06-03): https://layerzero.network/blog/the-zro-token
  - Curve CRV token docs: https://docs.curve.finance/curve_dao/crv-token
  - Lido TRP vesting escrow docs: https://docs.lido.fi/contracts/trp-vesting-escrow
