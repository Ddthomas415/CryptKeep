# AFC-004 / AFC-005 reassessment: incremental economic and engineering findings (2026-12-12)

**Scope.** Read-only. Inputs: existing local data and records, plus public desk sources. No data was acquired, nothing was spent and nothing was run beyond schema and coverage checks. This builds on the engineering Lead AI's 2026-12-11 submission and does not repeat it (its figures are reused only where stated). **Labels:** SHOWN (checked in a saved file), CLAIMED (third-party text), INFERRED, UNVERIFIED.

## 1. AFC-004: cross-market arbitrage

### 1.1 Which mechanisms actually earned money in the deployed systems, and which transfer
The working paper's profitable routes (Schwertfeger & Vogt, Table 4.1, CLAIMED) combined four distinct things:

| Component | Evidence | Adaptable to CryptKeep? |
|---|---|---|
| **Static AMM pricing on low-TVL chains**: the counterparty is the liquidity provider, not a faster trader | DeFiChain/SEI routes; average realized spreads **1.24–1.62%** (DFI/SOL/ETH bots) | Only through DEX and wallet operations (not authorized now; an operating-policy decision, see 1.5) |
| **Shock persistence**: dislocations last long enough for multiple executions | paper §4 ("if arbitrage opportunities occur, they often persist") | **Yes, as a design principle.** Activate only during dislocations, not continuous market-making |
| **Low CEX maker fee with hidden orders** (8–16 bp) | §5 | **No at the current tier.** CryptKeep's observed Coinbase tier is **25 bp maker / 50 bp taker** (SHOWN, `research/coinbase_fee_observation_20261008.json`) |
| **Shared, prefunded inventory**: no per-trade transfer, periodic rebalancing | §4 | **Yes**, and it is the only structure that avoids settlement delay |

**Incremental point (INFERRED):** the 1.24–1.62% DeFiChain-type spreads would clear CryptKeep's fees (≈25 bp CEX maker + ≈30 bp DEX fee ≈ 55 bp, before transfers and failed legs). The *mechanism* is therefore not fee-killed at our tier, but only on that route class. The 23 bp SEI spread (the engineering Lead AI's 31 bp threshold) is. The binding constraints for the high-spread class are operational:
- wallet custody;
- bridge and smart-contract risk;
- capacity (≈$600 trades against a ≈$2.2M TVL pool);
- inventory loss ($4,350 DFI, about 30% of the dD6K bot's trading profit, CLAIMED).

They are not fee economics. Whether such routes still exist (DeFiChain's state today) is UNVERIFIED.

### 1.2 Routes CryptKeep could reach without wallets, with fee hurdles at the observed tier
| Route | Legs | Hurdle before rebalancing (maker-only / taker) | Inventory risk | Existing data to measure it |
|---|---|---|---|---|
| **A. Within-Coinbase EUR/USD triangle** (BTC-EUR, BTC-USD, ETH-USD, ETH-EUR) | 4, one venue, no transfers, no FX conversion | **≈100 bp / ≈200 bp** | none at completion (legs net out) | **SHOWN: E1 synchronous books for exactly these four products** (Dec 3–6, off-server copy in `e1_evidence_20261210/`) |
| **B. Coinbase ↔ Kraken BTC/USD, prefunded both sides** | 2 | **≥25 + Kraken maker / ≥50 + Kraken taker** (Kraken fee for this account not observed) | yes (BTC on both venues) | **SHOWN: 19,094 Coinbase and 19,079 Kraken BTC/USD quote snapshots, 2026-03-23 → 11-15**, about 5-minute cadence, same capture timestamp per pair, no exchange timestamps |
| C. Stablecoin cross-venue (USDC/USDT/USD) | 2 | venue-specific | **near zero**, which removes the S&V inventory-loss channel | **none**; it would need new collection |

**Contradictory evidence, weighted:**
- Crépellière, Pelster & Zeisberger (CLAIMED, abstract): CEX price differences "decreased greatly from April 2018 onward"; exploiting them "is hardly possible".
- Coinbase BTC-USD's quoted spread was median 0.001 bp in the recovered book data (SHOWN earlier, Update 6), so normal-condition cross-venue gaps on majors are expected to be a few bp.

At 50–200 bp hurdles, routes A and B can only pay in stress episodes. The open question is **how many hours a year the gap exceeds the hurdle with depth ≥ trade size**. Existing data can answer that; nobody has measured it.

**Data correction (mine):** I earlier described the quote archive as "Mar 18 – Nov 15". The six rows dated 2026-03-18 are `sample_bundle` fixtures, not market data. Three of the Kraken fixture rows are crossed (bid > ask). Live data (`live_public`) starts 2026-03-23 and has 0 crossed quotes. The fixtures must be excluded from any measurement.

### 1.3 Shared capital and potential net contribution
- **Overlay idea:** inventory could double as strategy holdings (BTC/ETH already held for the trend rule). Arbitrage inventory P&L would then not be incremental; only the venue split, prefunding and rebalancing would be.
- **Against it (INFERRED):** the incumbent is paper-only and in cash for long periods, so inventory is intermittent. Prefunding two venues doubles counterparty exposure.
- **Contribution at €1k–€25k:** the capital-sensitivity table already submitted stands. With 5–10 bp net per completed trade, ≥740 trades a year are needed at €10k for 5%. Routes A and B can only meet that if stress-episode frequency is far higher than the literature implies. **Expected contribution: ≈0 at the current fee tier (INFERRED, not measured).** That is insufficient evidence, not demonstrated failure.

### 1.4 Smallest economically justified evaluation (needs authorization; existing data only, no cost)
1. **A-1, triangle deviation (≈2 hours).** From the E1 synchronous books, compute the four-leg deviation (BTC-implied vs ETH-implied EUR/USD) after walking each book to €100/€1,000 depth. Count snapshots above the 100 bp and 200 bp hurdles.
2. **B-1, cross-venue gap census (≈half day; equals the already-accepted design D2, restricted to `live_public`).** Count hours and episodes in which Coinbase bid − Kraken ask (or the reverse) exceeds 50/75/90 bp for ≥2 consecutive snapshots. Report with the caveat that 5-minute stale snapshots *overstate* capturable frequency.

**Decision value:** if both show only a handful of qualifying hours a year, CEX–CEX arbitrage on majors is closed **at the current fee tier**, with evidence. It reopens only with a lower fee tier or a stress-only activation design. If they show more, a paper-only capture study becomes justified. Either way, this replaces modelling with a measured frequency.

### 1.5 Engineering and operating requirements (if ever pursued)
| Route | What's needed |
|---|---|
| A | Synchronous multi-book reads (E1 already does this), atomic multi-leg order handling with leg-failure unwind (the router does single-venue submission and reconciliation only, per the prior submission), and a per-venue balance ledger |
| B | All of A, plus a second exchange account and API keys, cross-venue balance reconciliation and a rebalancing policy |
| DEX–CEX class | Wallet key custody, gas and bridge handling, and smart-contract interaction. This is a new operational and security risk class, so it is an **owner policy decision** before any research effort |

## 2. AFC-005: financial-uncertainty premium

### 2.1 Point-in-time data: a correction to the prior pathway
- **ALFRED holds only two vintages of this release, 2023-02-23 and 2026-08-05** (SHOWN, ALFRED release download dates, rid 670). The prior submission's "a dated 2023 vintage can supply earlier observations for a 2023 decision" is true only for decisions near February 2023. A 2024 or 2025 decision would sit on a vintage that ends before 2023, without the recent 12–24 months the beta needs. **ALFRED alone cannot support a point-in-time test in any period.**
- **New pathway, CLAIMED:** the producer's page says the indexes are "typically updated twice per year" and that "Vintages" are kept in a Google Drive folder. If that folder holds pre-2023 releases with dates, a semiannual point-in-time series is possible **without changing the hypothesis**. Whether it does is UNVERIFIED; inspecting it is data acquisition and needs your approval.
- **Why the vintages matter (INFERRED from the LMN method):** the one-month-ahead index is a model estimate with full-sample parameters. Revisions come from re-estimation, so the paper's use of "lagged values" does not remove look-ahead.
- **Real-time re-estimation is not a practical substitute.** The producer publishes the R code, but the financial dataset includes many financial series (some from commercial databases, per the LMN papers — UNVERIFIED for the current set), so a full rebuild is not reproducible from free data.

### 2.2 Separating the four stages
| Stage | Feasible now? | Barrier type |
|---|---|---|
| **Historical discovery** (does the sign replicate on CryptKeep's universe?) | **Yes, with revised data, labelled as such.** USD archive: 492 products, 89 delisted, 2017→2026 (SHOWN, XSECT-CHAR-1 draft §2). With a 24-month window, about 90 monthly formations from ~2019; **2022-01 → 2026-11 (~59 months) lies outside Colak's 2014–21 sample**, a genuinely new period. Market-cap weights from CMC weekly snapshots, 2018-11 → 2026-10 (supply proxy) | Revised FINU (bounded by 2.3) |
| **Point-in-time signal** | Only if producer vintages exist (2.1) | **Genuine methodological barrier** |
| **Long-only economics** | Same replay: low-beta tercile against a same-universe control matched on volatility and momentum | Universe differs (Coinbase vs a broad CMC universe): different population, same hypothesis |
| **EUR execution** | Separate, later: only 14 of 25 mandate assets have EUR markets (SHOWN, prior submission) | **Execution-only limitation**; it does not block discovery |

### 2.3 A way to bound revision bias without pre-2023 vintages
The two ALFRED vintages overlap through ~2022. Computing every coin's 24-month FINU beta under **both** vintages over 2016–2022 and comparing:
- tercile membership agreement;
- Spearman rank correlation of betas.

This measures directly how much revision changes the signal.
- **If agreement is high (e.g. ≥90% tercile agreement):** a revised-data discovery replay is informative.
- **If it is low:** revised-data results are not trustworthy, and only producer vintages can carry the hypothesis.

This uses two small public files: an acquisition that needs approval, but no cost.

### 2.4 Economic plausibility checks (challenge the favourable evidence)
- **Implausible headline.** Colak's low-exposure tercile earns **+30.4% a month** on average (CLAIMED, value-weighted). For a value-weighted crypto portfolio over 2014–21 that scale is implausible unless the tercile excludes the largest coins or the universe is dominated by micro-caps (INFERRED). It must be checked before any replay is trusted. The Coinbase-listed universe, larger-cap and survivorship-reduced, should be expected to show far less.
- **Closest existing evidence is modest and fragile.** LOWVOL-1 (low own-volatility selection, EUR) gave **+€9.33 per €1,000 episode**, falling to **−€16.26** without its three best episodes (SHOWN, owner-verified, 2026-12-09). If low FINU beta correlates with low volatility, expect similar modest economics. The volatility-matched control is therefore essential.
- **Contradictory evidence.** Aimable's opposite sign (+0.26 to +0.33 coefficients, CLAIMED) uses full-sample exposures, so it is not a same-method replication. It keeps the question open rather than closing it.
- **Turnover:** 24-month rolling betas change slowly, so turnover should be low (INFERRED). The prior 3.3–5.7% annual cost drag at 25% monthly replacement is an upper-range scenario.

## 3. Recommendations, ranked by decision value per cost

| # | Action (each needs your authorization) | Cost | Decision it settles |
|---|---|---|---|
| 1 | **AFC-005 vintage check:** list the producer's vintage folder (names and dates only), and run the two-vintage revision test (2.3) | ≈half day, no spend | Whether a point-in-time test is possible at all, and whether revised-data discovery is trustworthy |
| 2 | **AFC-004 A-1 and B-1** on existing E1 and quote data | ≈1 day, no spend, no new data | Whether CEX–CEX arbitrage on majors is closed at the current fee tier |
| 3 | **AFC-005 revised-data discovery replay** (one frozen specification = Colak's; long-only vs matched control; 2019–2026, with 2022–26 as the new-sample period) | 1–2 days | Whether the sign replicates on CryptKeep's universe; run only if #1 shows stable rankings |
| — | **AFC-004 DEX–CEX route class** | owner policy decision on wallet and bridge risk | Whether that class is in scope at all; no research effort before it |

**Not recommended:** any build, a paper capture study before #2, a revised-data replay before #1, or proxy uncertainty measures (VIX etc.) as substitutes. Colak finds them unpriced, so they would change the hypothesis.

## 4. Unresolved questions
- **AFC-004:** Kraken fees for this account; DeFiChain/SEI route status today; whether any Coinbase fee tier below 25/50 bp is attainable at CryptKeep volume.
- **AFC-005:**
  - the contents and dates of the producer's vintage folder;
  - how Colak's universe and weighting produce +30.4% a month;
  - F-009's specification (still not located, as in the prior submission);
  - FINU-beta correlation with own volatility on the Coinbase universe.

**Sources:**
- [Schwertfeger & Vogt working paper](https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2025-Greece/papers/Arbitragetradingbetweendecentralandcentralcryptocurrencyexchanges.pdf)
- [Crépellière, Pelster & Zeisberger, abstract](https://www.blockchain.uzh.ch/publication/arbitrage-in-the-market-for-cryptocurrencies/)
- [Ludvigson uncertainty data page](https://sydneyludvigson.com/macro-and-financial-uncertainty-indexes)
- [ALFRED release download dates](https://alfred.stlouisfed.org/release/downloaddates?rid=670)
- [FRED LMNUF1M](https://fred.stlouisfed.org/series/LMNUF1M)
- [Colak et al. working manuscript](https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2025-Greece/papers/Financial_Uncertainty___Names1.pdf)
- **Local files:** `research/coinbase_fee_observation_20261008.json`; `.cbp_state/data/crypto_edge_research.sqlite` (schema and counts only); `cryptkeep_data_archive/e1_evidence_20261210/`; XSECT-CHAR-1 draft §2.
