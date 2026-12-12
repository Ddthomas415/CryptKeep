# RA-1 — protocol value accrual data-reliability investigation: partial report (2026-12-11)

**Status: PARTIAL; data acquisition blocked.** The owner authorized DefiLlama acquisition, archived-vintage comparison and on-chain reconciliation. My first network request for this data (a reachability probe of the DefiLlama, Internet Archive, Etherscan, Hyperliquid and public RPC endpoints, from both the cloud workspace and the linked Mac) was **denied by an automatic safety check** in this session, not by any site. I didn't retry by another route. A person must decide whether to re-request it. Everything below uses only existing local data (CMC weekly snapshots) and public pages read in place (desk research).

Sample (fixed in the proposal): HYPE, PUMP, UNI, AAVE, SKY, ETH, CRV, JTO. Quarters: 2025 Q1–Q4.

## 1. Archived-vintage comparison and DefiLlama acquisition: NOT PERFORMED
- **Status of all 32 token-quarters: MISSING EVIDENCE (not attempted: blocked).** This is not evidence of reliability or unreliability (owner correction 3).
- Restatement rates, ranking stability under revision (correction 5) and on-chain reconciliation for HYPE, UNI and ETH: **not established**.

## 2. CMC derived-supply proxy (existing data; SHOWN)
**Source and output:**
- Source: `cmc_weekly_and_trending.tar.xz`, 59 weekly snapshots, 2024-12-01 to 2026-01-11.
- Supply = market cap ÷ price (CMC has no supply field).
- Output: `cmc_derived_supply_2025.txt`.

| Token | 2025 quarter-end derived supply change (q/q) | Largest weekly jumps | Reading |
|---|---|---|---|
| ETH | +0.15%, +0.05%, −0.01%, −0.01% | **+2.50% (Oct 19–26), −2.44% (Oct 12–19)** | The quarterly path is plausible: issuance roughly offset by the base-fee burn. The ±2.5% weekly swing is an **artefact**; ETH supply cannot move 2.5% in a week. |
| UNI | +4.66%, +0.04%, +0.25%, **+15.87%** | **+15.87% (Dec 21–28) then −13.71% (Dec 28–Jan 4)** | Moves **the wrong way** in the week of the 100M UNI retroactive burn (passed 2025-12-25). This is an artefact or reclassification, not issuance. |
| AAVE | +0.41%, +0.52%, +0.47%, +0.42% | ≤0.18% | Smooth. The increase is consistent with ecosystem-reserve releases (UNVERIFIED). Buybacks held off-market don't appear. |
| CRV | +3.74%, +3.91%, +2.60%, +2.47% | ≤1.48% | Consistent with continuous emissions, which are new mints. |
| JTO | +12.41%, +10.40%, +11.69%, +9.13% | **+107.46% (Dec 15–22, 2024)** | Steady quarterly increases fit vesting **unlocks** (previously issued tokens; fixed supply UNVERIFIED). The Dec 2024 doubling is a cliff unlock or a reclassification: UNVERIFIED. |
| HYPE | 0.00%, 0.00%, +0.83%, +0.79% | +23.26% (Dec 22–29, 2024) | **Flat through H1 2025 despite continuous fee-funded buybacks.** The Assistance Fund's tokens weren't removed from circulating supply then (see §3). |
| PUMP | No data Q1–Q2 (token not yet launched); Q4 0.00% | +71.84% (first listed weeks, Jul 2025) | **Flat despite buybacks.** The repurchased tokens were held, not burned, until April 2026 (§3). |
| SKY | No data Q1 (first snapshot 2025-06-01); +9.98%, −2.08% | **+10.20% (Aug 24–31)** | The August jump coincides with the MKR-to-SKY migration period: migration or reclassification, not issuance (INFERRED). |

**Finding (SHOWN on existing data).** The CMC derived-supply series is **unreliable as a measure of retirement or dilution** for this sample:
- it moved the wrong way at UNI's burn;
- ETH shows a 2.5% weekly artefact;
- SKY's migration and JTO's or HYPE's 2024 jumps mix reclassification with real flows;
- buybacks held off-market don't appear at all (HYPE, PUMP and AAVE in 2025).

**Consequences:**
- XSECT-CHAR-1 H4, which uses exactly this proxy, inherits these problems.
- Branch P can't use CMC derived ΔN as its dilution measure. Its gross-issuance design needs on-chain mints and vesting releases.

## 3. Entitlement and program existence by quarter (desk research; public pages read in place; CLAIMED unless noted)

| Token | 2025 program status | Flow classification in 2025 (point in time) | Later retrospective change | Custodial holder entitled? |
|---|---|---|---|---|
| ETH | Base-fee burn in all quarters (since 2021-08-05) | R (permanent burn); I = new mint (validator issuance) | — | Yes to R |
| HYPE | Assistance Fund fee-funded buybacks in all quarters | **Held P**: tokens stayed in the fund and in circulating supply (CMC flat, §2) | **Dec 2025:** validators voted, and the Hyper Foundation confirmed the fund's tokens as permanently burned, removed from total and circulating supply (crypto.news, 2025-12-24) | R only from Dec 2025. Earlier quarters were not retirement **at the time**. |
| PUMP | Absent Q1–Q2 (no token). From about 2025-07-16 buybacks used platform fees (The Block). | **Held P**: repurchased tokens held, not burned | **Apr 2026:** all repurchased PUMP, about 36% of circulating supply, burned; then 50% of revenue to automatic buy-and-burn (CoinDesk, 2026-04-29) | R only from Apr 2026 |
| UNI | Absent Q1–Q3. Fee switch and ongoing burn passed 2025-12-25, plus a 100M UNI retroactive burn (The Block). | Q4: R for the last days of the quarter only | — | Yes to R from late Dec 2025 |
| AAVE | Weekly buybacks reported from 2025 (start date in the April 2025 program UNVERIFIED). A $50M a year program voted Oct–Nov 2025. | **Held P**: disposition "not specified" in the ARFC (governance forum) | — | Not established; held tokens are not retirement |
| SKY | Stage 2 ratified 2025-08-13. First burn 2025-09-13 (2.86M SKY). | Q3–Q4: R = 5% of monthly net surplus; 22.5% buys SKY **for staking rewards (D to stakers)**; 22.5% to USDS staking rewards (D) (crypto.news) | — | R yes; D only for stakers, not a custodial account |
| CRV | Fees to veCRV lockers in all quarters | D (lockers only); I = emissions (new mint) | — | No to D; dilution yes |
| JTO | Buybacks **proposed** 2025-03-06 (The Block); no executed 2025 program established. Burn proposals in 2026 (crypto.news). | Absent or unestablished; I = unlock releases (previously issued) | — | — |

**Newly minted versus unlocked supply (correction 1):**
- **New mints:** ETH, CRV.
- **Previously issued tokens entering circulation:** JTO and HYPE (fixed supply UNVERIFIED), and AAVE (ecosystem reserve).
- For UNI and PUMP in 2025, no new-mint issuance was established.

**Immutable transactions versus retrospective classification (correction 2).**
- The HYPE and PUMP cases are the decisive examples. The on-chain purchases are immutable. Their **economic classification changed after the fact**: held in 2025, declared retired in Dec 2025 (HYPE) and Apr 2026 (PUMP).
- **Consequence (INFERRED):** any dataset that recorded these 2025 purchases as "holders revenue" when they happened credits retirement that wasn't decided until later. That is look-ahead in a valuation test. DefiLlama's definitions put buy-and-burn into holders revenue (SHOWN, its definitions page); whether it recorded held buybacks that way in 2025 is **not established** (acquisition blocked).

## 4. Effect on the two economic branches
- **Branch V (valuation):** the 2025 history of the two largest programs (HYPE, PUMP) was **not retirement at the time**. A point-in-time valuation must treat 2025 HYPE and PUMP buybacks as held repurchases. Their value to a holder depended on an uncertain future burn decision.
  - **An economic question this raises (INFERRED, untested):** did the market price the held tokens as already retired? If so, the later burn declarations carried no information. If not, they were value-relevant events.
- **Branch P (dilution):** CMC derived supply is unusable (§2). Gross issuance must come from on-chain mints and vesting releases.
- **Neither branch is merged with H4.** H4's proxy is shown here to be contaminated.

## 5. Which route is supportable? (provisional)
- **Archived vintages:** UNDETERMINED. Not attempted.
- **On-chain reconstruction:** necessary for issuance and for burns in any case, because the CMC proxy fails. Labelling must be point-in-time: held versus retired as declared **at the time**.
- **Forward collection:** remains necessary for revenue at the time, unless archived vintages turn out to be dense and stable.

## 6. Remaining RA-1 work, and what it needs
- **Needed:** a person's decision on the blocked network access, by re-requesting it in a later message. Then:
  1. DefiLlama pulls for the 8 tokens;
  2. Internet Archive vintage lookups;
  3. explorer or RPC reconciliation for HYPE, UNI and ETH.
- **Effort:** about 1.5 sessions remain of the 2 authorized.
- **Independent verification:** of the CMC table (§2), and of the desk classifications once complete.

## Sources (read in place)
- The Block, UNIfication passes (2025-12-25): https://www.theblock.co/news/ecosystems/2025-12-25-uniswap-passes-unification-proposal-383742
- crypto.news, Hyper Foundation confirms HYPE burn (2025-12-24): https://crypto.news/hyper-foundation-confirms-hype-burn-as-validators-back-assistance-fund-vote/
- CoinDesk, Pump.fun burns 36% of PUMP supply (2026-04-29): https://www.coindesk.com/markets/2026/04/29/pump-fun-burns-36-of-pump-supply-in-usd370-million-wipe-locks-50-revenue-into-ongoing-buybacks
- The Block, Pump.fun begins buybacks (2025-07-16): https://www.theblock.co/news/ecosystems/2025-07-16-pump-fun-appears-to-initiate-pump-token-buybacks-using-platform-fees-onchain-analysts-362867
- Aave governance, ARFC buybacks update: https://governance.aave.com/t/arfc-aave-buybacks-program-an-update/23290
- crypto.news, Sky September revenue and first burn: https://crypto.news/sky-september-revenue-galaxy-susds-first-burn/
- The Block, Jito tokenomics proposal (2025-03-06): https://www.theblock.co/news/ecosystems/2025-03-06-jito-foundation-reinvest-jto-year-of-rapid-growth-potential-token-buyback-345053
- DefiLlama data definitions: https://defillama.com/data-definitions
