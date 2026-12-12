# AFC-003 — corrected holder-value methodology and data-reliability proposal (2026-12-11)

Supersedes the proposal sections (§5 metric, §10) of `AFC003_VALUE_ACCRUAL_20261211.md`. That file stays unchanged as the earlier record. Read-only. Nothing is fetched, run or written to the repository. Labels: SHOWN, CLAIMED, INFERRED, UNVERIFIED.

## 1. Correction: the earlier metric double-counted

My earlier "net holder yield" was holders revenue ÷ market cap **minus realised supply growth**.

- DefiLlama's holders revenue includes buyback-and-burn and fee burns (SHOWN, its definitions).
- A burn also lowers circulating supply, so it reduces measured supply growth.
- **Result:** every burned token was credited twice: once as revenue, and again as less dilution. Repurchases held off-market were treated inconsistently.

**The metric is withdrawn.**

## 2. Components, kept separate

| Component | Definition | Who is entitled | Point-in-time source |
|---|---|---|---|
| **D: actual distributions** | Assets paid out to holders: stablecoins, ETH or native tokens | Only entitled holders (stakers, lockers, ve-holders). **A custodial Coinbase account is not entitled** unless the exchange stakes and passes it on. | Protocol records; DefiLlama "holders revenue" mixes this with burns |
| **P: revenue-funded repurchases** | Market purchases paid from protocol revenue | Depends on what happens to the tokens next: burned → R; held in a treasury or fund → not retired; redistributed → D | On-chain transfers (immutable); announcements |
| **R: permanent retirements** | Burns, including fee burns (ETH base fee, BNB) and the burned part of P | Every holder pro rata, custodial included | On-chain burn events (immutable) |
| **I: gross issuance** | New tokens entering circulation: emissions, incentives, vesting unlocks, staking rewards | Recipients; dilutes everyone else | On-chain mints and transfers out of vesting contracts; published schedules (vintages uncertain) |
| **ΔN: circulating-supply change** | ΔN = I − R ± K, where K is reclassification (tokens moved into or out of "circulating" without minting or burning) | — | CMC snapshots: **derived only** (see §4) |
| **E: holder entitlement** | Which of D, R or I's offsets the holder type receives | Custodial, non-staking: R only; on-chain staker: R + D | Program terms (dated governance records) |

**Repurchased tokens that are held, not burned,** count as retired only where a burn or an irrevocable lock is documented. Example: whether the HYPE Assistance Fund's holdings are burned or merely held is UNVERIFIED. They are classified "held, not retired" unless documented.

## 3. One consistent metric per branch, with no double count

Both branches are preserved and kept parallel. Neither is subordinate to XSECT-CHAR-1 H4.

**Branch V (valuation, positive return generation):** is entitled holder value under-priced?
- **Attributable holder yield (AHY)** = (annualised revenue committed to retirement R under the program terms in force at decision date d, + D only if the account is entitled) ÷ market cap at d.
- **Revenue input:** trailing 90-day realised revenue, as known at d with a publication lag (§5).
- **Program terms:** the governance record dated before d.

**Branch P (dilution, capital protection):** is the holder being diluted faster than value is retired?
- **Gross issuance rate (GIR)** = I over the trailing 90 days ÷ N, annualised. **This uses gross issuance, not ΔN.**

**Combined entitlement rate** = AHY − GIR. Retirements enter once (in AHY); issuance enters once (in GIR).

**Cross-check, not a third term:**
- Realised ΔN/N should approximately equal GIR − (realised R ÷ N), with any gap attributed to K.
- Large gaps flag reclassification or data error. Nothing is added to the score.

**Consequence for H4 (INFERRED).** XSECT-CHAR-1 H4 uses CMC-derived net supply change, so it mixes retirements, issuance and reclassification. As a dilution measure it can rank a heavy issuer that also burns as low-dilution. Branch P's gross issuance is a different, cleaner variable. The two should not be merged without stating that.

## 4. Information at decision versus retrospective attribution

| Item | Known at decision d? | Rule |
|---|---|---|
| Program terms (fee switch, buyback share, burn or hold) | Yes, from dated governance or official posts | Use only terms published before d |
| Realised revenue and fees | Only as reported at the time; DefiLlama history is restated (SHOWN in its docs: backfill, methodology propagation, no as-of record) | Use only vintaged values, or apply a lag *and* a measured revision bound (§5) |
| On-chain R, P, I events | Yes, at block time, immutably. The **labelling** of a transfer as a buyback or unlock is retrospective. | Use events with block time ≤ d; record labelling rules in advance |
| Unlock schedules | Published schedules exist, but vintages are uncertain (Tokenomist has no revision history; DefiLlama emissions is Pro, with one lastModified date per protocol; rev129:200) | Use only on-chain realised I for history |
| Market cap and price | Yes: CMC weekly snapshots | As of snapshot date ≤ d |
| "Net accruer or net diluter" classification | **No**, if judged on outcomes during the holding window | Classify only from trailing data at d. Outcome-based grouping is descriptive and labelled retrospective. |

## 5. Can existing resources support a point-in-time evaluation? (checked read-only)

- **CMC weekly snapshots,** 2018-11-04 to 2026-10-04, 414 files (`docs/research/raw_archives_20261009/cmc_weekly_and_trending.tar.xz`; field list SHOWN in `xsect_char_1_20261205/PREREGISTRATION_DRAFT.md:20–22`):
  - **Fields:** id, symbol, slug, rank, price, 24h volume, market cap, change, date added, tags.
  - **No supply field.** Supply is only derivable as market cap ÷ price.
  - **Real vintages for:** market cap (the denominator of AHY) and a derived net ΔN.
  - **Cannot separate:** R, I and K, and doesn't support GIR.
- **DefiLlama fees, revenue and holders revenue:** none in the repository or the archive. I searched for `holdersRevenue`, `dailyFees` and `api.llama.fi/summary|overview` across .json, .csv, .jsonl and .md files under the repo, with no data files found. "Not found" is limited to that scope.
- **Dated records with figures:** the 34 dated scout reports quote some figures with dates. Examples:
  - CF Benchmarks fee ranks (2026-10-29 T04 #10);
  - MarketVector's fee-weighted index (2026-10-22 T04 #4).

  They are reproducible and dated, but far too sparse to be a dataset.
- **Git history:** no fee or issuance data.
- **Conclusion:** existing resources support **point-in-time valuation denominators (market cap) and derived net supply only**. They support **neither the numerator of Branch V (revenue committed to retirement) nor gross issuance for Branch P.** A point-in-time evaluation therefore needs external sources. Their reliability is the open question, and it is cheap to test.

**Candidate point-in-time sources** (external; checking them is dataset acquisition, so it needs authorization):
- **On-chain events** (burns, repurchase transfers, mints and vesting releases), via a public explorer or RPC. These are immutable by construction. Only the labelling of transfers is a judgement.
- **Archived vintages of DefiLlama API responses or pages** (Internet Archive). Capture density is unknown: my availability query was refused by this session's fetch allowlist, so it is UNTESTED.
- **Dated governance or treasury posts** stating program terms and realised amounts.

## 6. Smallest economically justified reliability investigation (RA-1), for authorization

**Decision it resolves.** Which of three paths is valid for any historical test:
1. lagged DefiLlama series, if restatements are small;
2. on-chain reconstruction of R and I, if DefiLlama is unreliable but on-chain sources reconcile;
3. forward point-in-time log only.

Building a valuation backtest on restated data would bake in look-ahead. That is the failure RA-1 prevents.

**Sample:** 8 tokens with burn-type or repurchase programs and Coinbase price history:
- HYPE, PUMP, UNI (from 2025-12-25), AAVE, SKY, ETH (fee burn), CRV and JTO.

The list is fixed now, not chosen after seeing data. It covers 4 quarter-ends, 2025-Q1 to 2025-Q4, where each token's program existed.

**Checks:**
1. **Revision rate:** current DefiLlama quarterly holders revenue and revenue, against every archived vintage of the same figure found at an earlier date. Report the share restated by more than 10%, and the median absolute restatement.
2. **On-chain reconciliation:** for 3 tokens (HYPE, UNI, ETH), quarterly R and P totals from explorer data against the DefiLlama figures. Report agreement within 10%, and record the labelling rules used.
3. **Entitlement audit:** for all 8, from dated program documents, classify each flow as D, R, held-P or I-offset, and note which reach a custodial holder.
4. **CMC cross-check (existing data):** derived ΔN against on-chain R and I for the 3 reconciled tokens. This shows how much K distorts the derived supply that H4 relies on.

**Resources:**
- about 2 working sessions;
- free public sources;
- no build beyond small read scripts;
- one independent check of the reconciliation.

**Authorization needed:** dataset acquisition (DefiLlama API, archived pages and explorer queries), saved outside the repository.

**Expected decision value (INFERRED):**
- If path 1 is valid, Branch V can be tested historically on 2024–2026, subject to the power limits in the earlier assessment §8.
- If path 2, the build is larger (on-chain ingestion), but the history is reliable by construction, and RA-1 sizes that build before committing.
- If path 3, money and time aren't spent on an invalid backtest, and a forward log (Stage C) becomes the only route.

In every case it corrects the H4 supply proxy question. The cost is about 2 sessions; the risk avoided is a look-ahead-biased verdict on a mechanism the owner has prioritised.

## 7. Revised evaluation path (each stage separately authorized)
- **RA-1** (above).
- **Event study B′:** dated program starts, changes and switch-offs (point-in-time by governance date). Groups are formed **only from terms and trailing data at the announcement**. The realised split into net accruer and net diluter is reported separately and labelled retrospective. Descriptive only.
- **Branch V test** (if RA-1 permits): monthly AHY ranking, top tercile long-only, continuous account, trading only the differences, costs as in NEAR-1 §5.
  - **Benchmarks:** the equal-weight fee-token universe, BTC and cash.
  - **Verdicts:** INCONCLUSIVE where power is insufficient.
- **Branch P test** (if RA-1 permits): the universe excluding the top GIR tercile, against the universe (avoidance). Reported separately from Branch V; neither is folded into the other or into H4.
- **Forward point-in-time log:** recommended regardless of RA-1's outcome. It needs collection authorization.

## 8. Decisions requested
1. Authorize RA-1 (dataset acquisition, outside the repository, about 2 sessions, no spend).
2. Confirm that Branches V and P are evaluated in parallel and separately from XSECT-CHAR-1 H4, as recommended.
3. Forward log: authorize now, or decide after RA-1.
