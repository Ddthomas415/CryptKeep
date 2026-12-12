# AFC-003 — Protocol value accrual: economic assessment and evaluation proposal (2026-12-11)

Prepared by the Lead AI (research) for the owner's independent economic assessment. Read-only: no experiment, return computation, download, spend or repository change. Labels: SHOWN (checked now against a source or file), CLAIMED (a source says so), INFERRED (my reasoning), UNVERIFIED.

## 1. Bottom line

- **Mechanism: real.** Protocols such as Hyperliquid, Pump.fun, Uniswap since Dec 2025, and Aave do pass customer-paid fees to tokenholders, through buy-and-burn or distributions.
- **Tokenholder profitability: not established.** The evidence that holding such tokens produces sustainable positive net returns is weak and mixed:
  - most buyback programs did not produce lasting outperformance;
  - net value to holders is often cancelled by issuance;
  - returns are dominated by market beta.
- **Historical testing has two hard limits:**
  - **(a) The fee history isn't point-in-time.** DefiLlama recomputes history from adapters and backfills it, with no as-of record.
  - **(b) Statistical power is too low.** Only about 20 protocols pass material value to holders, and most programs began in 2024–2025.

  A historical long-only test on existing resources could detect only very large effects. A null result there would mean insufficient evidence, not failure.
- **Recommendation:**
  - **Don't** build a historical yield backtest as the decision basis.
  - **Do,** subject to authorization, a three-step programme: a data-reliability audit, a dated-event study of fee-switch and buyback starts, and a forward point-in-time log.
  - **Fold net-of-issuance holder yield into the existing supply-dilution hypothesis** (XSECT-CHAR-1 H4) as a loss-avoidance screen. That is where the mechanism most plausibly helps a long-only account.

## 2. Who creates the value and who receives it

**The waterfall**, using DefiLlama definitions SHOWN on its data-definitions page and its adapter documentation:

1. **Fees.** "Total fees paid by users when using the protocol." Customers fund this: traders, borrowers, stakers, launchers.
2. **Supply-side revenue.** The part paid to liquidity providers, lenders, validators and stakers. For DEXs and lending protocols this is usually most of the fees (INFERRED from the structure; it varies by protocol).
3. **Revenue** = fees − supply-side revenue. This is what the protocol keeps for its treasury, team or holders.
4. **Holders revenue.** The part of revenue passed to tokenholders "through buyback and burn, fee burning, or direct distribution to stakers". It is optional in adapters, so it is missing for many protocols.
5. **What actually reaches a holder** = holders revenue − dilution (emissions, unlocks, incentives) − value lost to buying back above intrinsic value. Operating costs come out before step 4; DefiLlama "Expenses" come from annual reports and "may be outdated" (SHOWN).

**Competing claims on the value:**
- **Supply-side providers:** they must be paid or liquidity leaves.
- **Teams and foundations:** operating budgets. Uniswap's UNIfication added an annual UNI-funded growth budget (CLAIMED, The Block, 2025-12-25).
- **Insiders:** vesting unlocks.
- **Users:** paid in tokens through incentives, which can make "fees" partly self-funded. Greenfield's report also warns that fees, users and transactions can be faked or wash-traded.
- **Regulators:** a CryptoDaily article reports an SEC comment letter saying issuer-controlled revenue shares or buybacks can be indicia of a security (CLAIMED, non-binding).

**What a Coinbase spot account actually receives (INFERRED, decision-relevant):**
- **Reach it:** buy-and-burn and fee-burn mechanisms raise every holder's share, including custodial holders. Examples: HYPE's Assistance Fund, PUMP, UNI after UNIfication, ETH's base-fee burn, BNB's burns.
- **Don't reach it:** distributions to stakers or lockers (veCRV, staked tokens) go only to on-chain stakers. Tokens held on an exchange don't receive them unless the exchange stakes and passes the yield on.
- **So:** for this account, "holders revenue" must be split into **burn-type** (received) and **staker-type** (not received) components.

## 3. Gross fees versus distributable revenue, and the scale

**Industry scale (CLAIMED):**
- About $20B a year of on-chain fees, run-rate 2025, across 1,244 protocols. Only about 20 protocols passed more than $10M to holders (1kx figures via CryptoDaily, 2026-08-10).
- Buybacks of about $1.4B in 2025 across 28 projects, 46% of it Hyperliquid. About $638M in 2026 through August, with Hyperliquid and Pump.fun about 90% of it (Allium via CoinMarketCap Academy, 2026-09-10).

**Program terms (CLAIMED, same sources):**

| Token | Program |
|---|---|
| HYPE | About 97% of trading fees go to buybacks. Quarterly buybacks fell from about $290M to about $149M by Q2 2026, tracking fee income. |
| PUMP | Half of net revenue goes to buy-and-burn. |
| JUP | Half of protocol fees, from Jan 2025. |
| dYdX | A quarter of net fees, from Mar 2025. |
| UNI | Fee switch and ongoing burn passed 2025-12-25, plus a 100M UNI retroactive burn. |

**Implication (INFERRED).** Holder value is concentrated in very few names and is cyclical with trading activity. HYPE's buybacks halved within a year as fees fell.

## 4. Dilution and issuance

**Evidence already on record**, from my Dec 10 assessment, citing Four Pillars (CLAIMED):
- In 2025, tokens whose buybacks were smaller than their issuance fell 76–89%.
- HYPE, buying back about 1.6 times its issuance, was roughly flat.
- Net buybacks still weren't sufficient protection: RAY had no unlocks and fell about 75%; SKY bought back about 4 times its issuance and fell 65%.
- BIS WP 1201: a buyback pledge's cost exceeds the funding it raises.

**Data CryptKeep holds:** CMC weekly snapshots, 2018-11 to 2026-10 (414 files; `docs/research/raw_archives_20261009/cmc_weekly_and_trending.tar.xz`, per the XSECT-CHAR-1 draft §2), include circulating supply and market cap.
- **The one point-in-time measure available:** realised net supply change, which nets issuance, unlocks and burns as recorded at the time.
- **Caveat:** reclassification of "circulating" supply is a known distortion (my Dec 10 note).

## 5. Valuation against attributable benefit

**Net holder yield**, the metric INFERRED as the right one for this account:
- holder revenue received by custodial holders over the last 90 days, annualised, ÷ market cap;
- **minus** realised supply growth over the same 90 days, annualised.

**Why the yield alone can't carry returns (INFERRED arithmetic):**
- The direct cash-flow component is small next to price risk. A 5% annual net yield on a token with 70–100% annual volatility is a minor share of total return.
- So the economic question is whether the market **under-prices** net yield, so that high-yield tokens earn an excess return. It isn't the yield itself.

**Evidence on that pricing question:**

| Direction | Evidence | Status |
|---|---|---|
| For | MarketVector fees-weighted 10-name index: +203% vs equal-weight top-100 −89%, 2020-12-31 to 2026-08-09 (scout 2026-10-22 T04 #4) | CLAIMED, vendor; it's a fees-*level* weighting, so a size/quality and survivorship proxy, not valuation |
| For | CF Benchmarks: top-10 fee tokens +79.3% vs bottom-10 +18.1%, Jul–Sep 2026 (+54.2% vs +14.1% with fees known by Aug 3) (scout 2026-10-29 T04 #10) | CLAIMED, one 11-week window, 10 names per leg |
| For | Top revenue quintile ~+8% vs bottom ~−81% among 50 protocols (CoinMarketCap, citing Novora/Hsu) | CLAIMED; revenue level, period and survivorship unknown |
| For (weak) | Greenfield: fundamentals add explanatory power for market-cap *changes* at 3–6 months, after 2024 (+8.7 to +12.1 pp R² at 6M) | CLAIMED; contemporaneous fit, not prediction; no portfolio returns |
| Against | Of the 10 largest 2025 buyback tokens, only AAVE, HYPE and SKY beat BTC during their buyback windows (Hsu) | CLAIMED |
| Against | 7 of 9 buyback programs had no lasting price effect (CryptoRank, 2025-10-24) | CLAIMED, no benchmark |
| Against | Novora: buyback-and-burn tokens averaged −35% over the year, −56% excluding HYPE | CLAIMED |
| Against | Market beta dominates DeFi token returns: UNI's beta share about 92% (bull) and 86% (bear); fees carry little weight for lending tokens (Ledger N3XT student study, 8 tokens, Dec 2024 to 2026) | CLAIMED, small sample |
| Against | CF Value factor −0.10% YTD; Artemis fees-based value +5.72% YTD to May 2026 (scout 2026-10-29 T04 #10) | CLAIMED |
| Unknown | Ghasemlu (SSRN 6901559) on revenue multiples and token returns; Harre, Merkley, Miller & Williams (SSRN 7566845) on DeFi fundamentals | Not read: SSRN blocked automated access. Would be the most direct academic evidence. |

**Reading (INFERRED):**
- The positive evidence is about **fee or revenue size**, which proxies quality, survival and size, in short or vendor windows.
- The negative evidence is about **buyback programmes**.
- Nothing I could read tests **valuation** (market cap ÷ holder revenue, net of dilution) out of sample, after costs, for a long-only account.

## 6. Persistence

**Arguments for persistence (INFERRED):**
- Most crypto investors don't price cash flows, so mispricing can last.
- Few tokens have audited cash-flow data.
- Regulatory uncertainty about revenue-sharing deters institutional arbitrage.

**Arguments against:**
- Value accrual became a dominant narrative in 2025–26 ("revenue meta", UNIfication), so any premium may already be priced.
- Fee income is cyclical (HYPE's buybacks halved).
- Programs can be switched off by governance or regulation.
- Reflexivity: buybacks raise prices, which lowers the yield.

## 7. Data: availability, point-in-time reliability, execution

**Fees, revenue and holders revenue (DefiLlama free API), SHOWN from its documentation:**
- **Coverage:** daily series per protocol: `dailyFees`, `dailyRevenue`, `dailySupplySideRevenue`, `dailyHoldersRevenue` (optional) and `dailyProtocolRevenue`.
- **How history is made:** adapters compute values from on-chain queries over requested time ranges. The documentation states "we backfill historical data" when components are added, and propagates methodology changes to all adapters.
- **No as-of record exists.** **Today's history is a restatement, not what was known at the time.**

**Point-in-time options (INFERRED):**
- reporting lags (for example, use fees only 30 or more days old);
- archived copies of DefiLlama API responses or pages, for a revision audit;
- forward collection: daily snapshots kept from now on.

**Other inputs:**
- **Market cap and supply:** CMC weekly snapshots, 2018-11 to 2026-10, point-in-time (§4).
- **Prices, from the Coinbase USD daily archive inventory** (`cryptkeep_data_archive/xs_momentum_20261012_candles_v1/INVENTORY.csv`, SHOWN first and last days):

  | Listed before 2022 | Listed 2022–2024 | Listed 2025–2026 | Absent |
  |---|---|---|---|
  | AAVE (2020-12), UNI (2020-09), CRV (2021-03), COMP (2020-06), SNX (2020-12), SUSHI (2021-03) | LDO (2022-11), AERO (2024-02), JTO (2023-12) | PUMP (2025-07), SKY (2025-07), ENA (2025-06), PENDLE (2025-03), ETHFI (2025-02), MORPHO (2025-02), CAKE (2025-06), RAY (2026-01), HYPE (2026-02), BNB (2025-10) | DYDX, GMX |

  Delisted: JUP (2022-06 to 2023-09), and MKR (2020-06 to 2026-01-12; SKY migration, so a redenomination case).

**What that means (INFERRED):**
- The tokens with the largest holder value (HYPE, PUMP) have under 15 months of Coinbase history.
- Earlier history must come from Binance archives, which hold 677 pairs including delisted ones, to 2026-10-09. HYPE's presence there is UNVERIFIED.

**Execution:**
- Burn-type accrual needs no action; staker-type accrual doesn't reach a custodial account (§2).
- Many of these tokens have no Coinbase EUR market (the B0 and NEAR-1 notes found the EUR archive limited). Execution costs for small DeFi tokens are unmeasured; E1 covers BTC and ETH only.

## 8. Potential economic magnitude and statistical power (INFERRED)

**Costs.** At the XSECT-CHAR-1 primary cost of 0.75% per side, a monthly-rebalanced long-only portfolio with 25% one-way turnover a month costs about 0.75% × 2 × 0.25 × 12 = **4.5% a year**. Any net-yield premium must exceed that before it adds value.

**Power, with an assumed tracking error of 20–35% a year** for a top-tercile portfolio of about 7 tokens against a 20-token universe:
- With **2 years** of data, the smallest excess return detectable at t = 2 is about 2 × (0.20 to 0.35) ÷ √2 = **about 28–50% a year**.
- Detecting a **10% a year** excess needs about 16–49 years.
- **So a historical test on this universe can confirm only an implausibly large effect. A null result would not count against the mechanism.**

**Upside, if real:**
- The more plausible use is **loss avoidance**: excluding tokens whose issuance exceeds their holder distributions. The Four Pillars figures (−76% to −89% for net-diluting programs) suggest the avoided losses could be large next to costs, though with no control group.
- That use needs fewer data: CMC supply growth is point-in-time, and holder revenue is needed only to rank "net diluter" versus "net accruer".

## 9. Overlap with existing work

- **XSECT-CHAR-1 H4 (supply growth, CMC proxy):** shares the dilution side. Net holder yield extends H4 with the distribution side (draft `xsect_char_1_20261205/PREREGISTRATION_DRAFT.md` §2 and the H-table).
- **My Dec 10 supply-dilution assessment:** same mechanism, avoidance framing. I recommended no investment then, pending validated supply data. This assessment adds the distribution side and the event dates.
- **Cong & He staking carry (scout 2026-10-29 T04 #8, primary checked):**
  - long-only high-carry +49.4% a year, Sharpe 0.61, max drawdown 90.4%;
  - 66 tokens, 2018-07 to 2022-11;
  - no costs seen.

  Staking yield is mostly issuance-funded, not customer-funded, and staking-type yield doesn't reach a Coinbase account. **Different mechanism.**
- **Scout classification (v4, 2026-12-06), row 2026-10-29_T04#10:** coded "paid data or forward collection needed", although the lead says DefiLlama is free.
  - This is partly right: point-in-time history does need forward collection.
  - But free restated history exists, so "paid data" overstates the barrier.
  - Recorded here; not a disposition change.
- **E-series, the incumbent and momentum work:** no overlap.

## 10. Evaluation proposal: AFC-003 (staged; each stage needs owner authorization where marked)

**Stage A — data reliability audit** (needs authorization: dataset acquisition, free). The question: are DefiLlama fee, revenue and holders-revenue histories stable enough to use?
- **Sample:** a fixed list of about 30 protocols with the largest reported holders revenue, mapped to tokens by hand with the mapping recorded.
- **Steps:**
  1. Pull the current daily series.
  2. Compare them with independently archived copies (Wayback Machine snapshots of the same API endpoints or pages) at dated points.
  3. Report the share of protocol-months restated by more than 10%, and when methodology changes occurred.
- **Output:** a per-protocol reliability flag.
- **Resources:** about one session; no spending.
- **Stop rule:** if restatements are widespread, historical cross-sectional tests are invalid. Only the forward log (Stage C) remains.

**Stage B — dated-event study** (needs run authorization; uses existing price archives plus Stage A).
- **Events:** publicly dated starts and changes of revenue-funded buybacks, burns or fee switches. Examples:
  - UNI fee switch 2025-12-25;
  - JUP Jan 2025, dYdX Mar 2025;
  - the HYPE Assistance Fund start;
  - PUMP Jul 2025, AAVE Apr 2025;

  plus switch-offs and cuts. Each date is taken from governance or official announcements, so it is point-in-time. Expected events: about 15–30.
- **Measure:** token return from the next daily open after the announcement over 30, 90 and 180 days, against the same-period return of:
  - an equal-weight basket of fee-generating tokens without such a program;
  - BTC.
- **Split** by whether the program's distributions exceed realised supply growth (CMC). This is the net-accrual test.
- **Report:** event-level results, median, leave-top-3-out and costs at 0.75% per side.
- **Label: descriptive.** At this N, no promotion is possible.
- **Resources:** about a day, one independent review, minutes of compute.

**Stage C — forward point-in-time log** (needs collection authorization; free).
- **What:** a daily snapshot of DefiLlama fees, revenue and holders revenue for the fixed protocol list, plus Coinbase prices for the mapped tokens. Each snapshot is stored with its retrieval time.
- **Why:** after 12 months it gives the only revision-free data for a net-yield sort.
- **Resources:** one small scheduled job. **This is new collection.**

**Stage D — conditional cross-sectional test.** Only if Stage A finds the data reliable, or Stage C has accumulated enough history.
- **Rule:** monthly; rank tokens by net holder yield (burn-type holder revenue over the last 90 days, lagged 30 days, annualised, ÷ CMC market cap, minus 90-day CMC supply growth).
- **Portfolio:** long the top tercile, equal weight, trading only the differences, in a continuous $1,000 account.
- **Benchmarks:** the equal-weight fee-token universe; BTC; cash.
- **Also report:** the avoidance variant (the universe excluding the bottom tercile, net diluters) against the universe.
- **Verdict classes:** the AGENTS.md classes. **A null result is labelled "insufficient power" unless the confidence interval rules out effects as large as 4.5% a year, the cost hurdle.**

**What would invalidate the mechanism for this account, stated in advance:**
- Stage B shows net-accrual programmes doing no better than non-program peers at the median, net of costs;
- Stage A shows histories too revised to rank;
- burn-type holder revenue is negligible for Coinbase-tradable tokens.

## 11. Recommendation

1. **Authorize Stage A.** It is free and decisive for whether any historical work is valid.
2. **Then Stage B** (descriptive, cheap). Its net-accrual split is the most direct test of the economic claim.
3. **Consider Stage C now:** a forward log costs little, and every month of delay is point-in-time data lost permanently.
4. **Fold net holder yield into the supply-dilution avoidance work** (XSECT-CHAR-1 H4) rather than building a standalone return-generation strategy. The evidence and the power arithmetic favour avoidance over selection.
5. **Status:** **insufficient evidence**, not demonstrated failure. Protocol profitability is demonstrated for a few protocols. Tokenholder profitability is not demonstrated for the group.

**Decisions for the owner:**
- Stage A, data acquisition;
- Stage C, a forward collection job;
- whether net holder yield joins XSECT-CHAR-1 H4 or stands alone.

## Sources
- DefiLlama data definitions: https://defillama.com/data-definitions
- DefiLlama adapter documentation (dimensions): https://docs.llama.fi/list-your-project/other-dashboards/dimensions
- CoinMarketCap Academy, buybacks (2026-09-10): https://coinmarketcap.com/academy/article/crypto-token-buybacks-hit-record-are-they-working
- CryptoRank, "Do buybacks work in 2025" (2025-10-24): https://cryptorank.io/insights/analytics/do-buybacks-work-in-2025
- CryptoDaily, "Protocol revenue isn't tokenholder cash flow" (2026-08-10): https://cryptodaily.co.uk/2026/08/protocol-revenue-is-not-tokenholder-cash-flow
- Greenfield Capital DeFi fundamentals report (Nov 2025): https://greenfieldcapital.com/wp-content/uploads/2025/11/202511_Greenfield_DeFi_Fundamentals_Report.pdf
- DL News on the Greenfield study: https://dlnews.com/articles/defi/defi-markets-are-finally-pricing-fundamentals-new-study-shows/
- Ledger N3XT, "Beyond Beta": https://www.ledger.com/academy/series/n3xt/research-defi-token-returns-market-beta-vs-fundamentals
- The Block, UNIfication passes (2025-12-25): https://www.theblock.co/news/ecosystems/2025-12-25-uniswap-passes-unification-proposal-383742
- Not read (SSRN blocked): https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6901559 ; https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7566845
- Repository:
  - `docs/research/research_scout/reports/2026-10-29_0343Z_T04.md` lines 125–138 (lead 10);
  - `docs/research/research_scout/reports/2026-10-22_2343Z_T04.md` lines 121–141;
  - `docs/research/scout_lead_classification_20261206/v4_scout_lead_classification_20261206.csv` rows 2026-10-29_T04#8 and #10;
  - `docs/research/xsect_char_1_20261205/PREREGISTRATION_DRAFT.md` §2;
  - `cryptkeep_data_archive/xs_momentum_20261012_candles_v1/INVENTORY.csv`.
