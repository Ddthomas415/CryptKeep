# LDO mint/burn events reconciled against the governance records (2026-12-11)

Scope: the five LDO mint and burn logs found in Stage 1 that are not the genesis mints, against the two Lido research-forum records the owner supplied. Transaction evidence: `ldo_governance/ldo_mint_burn_receipts.json` (full transactions and receipts, 720 estimated credits). Labels: SHOWN / CLAIMED (forum text) / INFERRED / UNVERIFIED.

## 1. Emergency restoration after a compromised wallet (2022) — not issuance

| Step | Governance record (CLAIMED, forum thread 1909, posted 2022-03-29) | On-chain (SHOWN) |
|---|---|---|
| Burn | A vote executed 2022-03-23 froze and burned the tokens in the compromised address 0x48acf41d…; 3,691,500 LDO burned, 1,017.75 LDO frozen | Block 14,442,231, **2022-03-23 11:20 UTC**: Transfer 0x48acf41d… → 0x0, **3,691,500 LDO**; tx sent to the Aragon Voting contract 0x2e59a20f… with `executeVote` |
| Re-mint | Proposal: mint to the MPC-custody address 0xe15232f9… "with the same vesting parameters"; forum disagreement over also minting the 1,017.75 frozen LDO; skozin argued supply should stay at 10^9 | Block 14,724,071, **2022-05-06 14:33 UTC**, again `executeVote` on 0x2e59a20f…: mint **3,691,500 LDO** to the TokenManager, then TokenManager → **0xe15232f9…** 3,691,500 LDO, with a TokenManager vesting event in the same transaction |

- **Reconciles exactly:** the burned amount was re-minted to the address named in the proposal, under a vesting entry. The 1,017.75 frozen LDO was **not** minted (mint = burn to the wei), so total supply went back to exactly 1,000,000,000 (Stage 1 supply identity gap 0).
- **Vote outcome:** the forum page doesn't record the Snapshot result; the on-chain `executeVote` is the evidence that a vote executed. The vote number is in the transaction input, not decoded here.
- **Branch P classification:** a replacement of tokens destroyed by a governance action 44 days earlier. **Net issuance 0; not dilutive.** Supply was 996,308,500 between 2022-03-23 and 2022-05-06. The replaced tokens kept a vesting schedule, so they re-enter the locked set, not circulation.
- **UNVERIFIED:** what happened to the 1,017.75 frozen LDO afterwards (a `balanceOf` of 0x48acf41d… at the end block would settle it; one call, deferred to the next credit day).

## 2. Contributor revesting (2025) — re-lock of existing tokens, not issuance

| Item | Governance record (CLAIMED, forum thread 11017, posted 2025-12-20) | On-chain (SHOWN) |
|---|---|---|
| Mechanism | An LDORevesting contract 0xc2f50d32… "assigns vesting to the LDO tokens held on an address"; balances and voting power stay put; total supply unaffected | One transaction, block 24,089,875, **2025-12-25 13:15:59 UTC**: Transfer 0xa8107de4… → 0x0 **48,934,690.0011 LDO**, mint 0x0 → TokenManager 48,934,690.0011, TokenManager → **0xa8107de4…** 48,934,690.0011, plus a TokenManager vesting event and an event from 0xc2f50d32… |
| Executor | TRP Committee Safe 0x834560f5… is the sole executor | Transaction sent to **0x834560f5…** (Safe `execTransaction`) |
| Limits | at most 50,000,000 LDO; 2-year vesting, 1-year cliff; contract expires 3 months after deployment | 48.93M ≤ 50M |

- **Reconciles:** the forum's "balances stay where they are" is implemented as an atomic burn → mint to the TokenManager → vested re-assignment to the same address. Net balance change 0, net supply change 0.
- **Branch P classification:** **re-lock (negative unlock) of 48.93M already-circulating LDO**, not issuance. It lowers freely transferable supply from 2025-12-25 and creates a **future** unlock schedule (2 years, 1-year cliff — CLAIMED; the exact start and cliff from `TokenManager.getVesting` are one call, deferred to the next credit day). A naive mint-minus-burn reader sees +48.93M issuance and −48.93M burn in the same block; a naive "mints = dilution" reader would book 48.93M of false dilution.
- **UNVERIFIED:** the on-chain vote granting the revesting contract its TokenManager roles (the forum said a vote "will be initiated"); which contributors sit behind 0xa8107de4….

## 3. Effect on the Branch P LDO record
| Event | Gross mint | Gross burn | Economic issuance | Locked-set effect |
|---|---|---|---|---|
| Genesis 2020-12 | 1,000,000,000 | 0 | 1,000,000,000 (initial allocation) | 636.8M to TokenManager-vested holders, 363.2M to the DAO Agent |
| 2022 restoration | 3,691,500 | 3,691,500 | **0** | re-vested to 0xe15232f9… |
| 2025 revesting | 48,934,690.0011 | 48,934,690.0011 | **0** | +48.93M re-locked (future unlock) |
| Small transfers to 0x…dead (3 logs, ≈5.3 LDO) | — | — | voluntary retirement, negligible | — |

Rule adopted for the pilot and any expansion: a mint and a burn of equal amount in one governance-executed transaction (or a governance-documented burn later replaced to the wei) is classified from its governance record as **restoration** or **re-lock**, never as issuance. This corrects the Stage 1 report's "LDO: cause not yet identified".
