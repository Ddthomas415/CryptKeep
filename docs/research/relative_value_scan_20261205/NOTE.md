# Relative value, cross-exchange divergence and relationship stability: evidence scan and proposals (2026-12-05)

Lead AI (research), on the owner's assignment of 2026-12-05. Desk research plus local archive metadata (coin names and
row counts only). No prices read, nothing run, nothing downloaded. Labels: SHOWN (read here), CLAIMED (reported by a
source, not verified), INFERRED.

## 1. What the evidence says, positive and negative

| Source | What it tested | Result | Credibility notes |
|---|---|---|---|
| Fil and Kristoufek, IEEE Access 2020 (abstract SHOWN) | Distance and cointegration pairs, 26 Binance coins, daily, hourly, 5-minute | Daily distance -0.07% a month; 5-minute +11.61% a month; "sensitive to transaction costs" | Cost level not in the abstract |
| Tadi and Kortchemski, arXiv 2109.10662 (SHOWN) | Cointegration pairs and Johansen baskets, BitMEX minute data, 2018-2019 | Sharpe 6.6-7.9 | Perpetuals (shorting), maker rebate -0.025%; commissions are 26-35% of profit; one 9-month window, no holdout |
| bryanvine/alpha-research paper 3 (SHOWN, code public) | PCA-residual and cointegration stat-arb, Binance daily (30 coins) and hourly (about 50), 2023-2026 | Daily net Sharpe -0.58 at 5 bp; 210 in-sample cointegrated pairs: -0.87 gross out of sample; hourly edge only in illiquid coins at 5 bp (1.83), -1.39 at 50 bp | Attributes the hourly "edge" to stale prices in illiquid coins |
| Aroesler1/crypto_stat_arb (README SHOWN) | Market-cap-bracket relative value, CMC point-in-time panel with delisted coins | Survivor-only +0.55 Sharpe vs point-in-time -0.42 (gap +0.97); rank 150-500: snapshot 2.02, survivor-only 1.37, point-in-time -0.14; a 2.30 headline retracted | Documents its own proxies: funding missing treated as zero, static perpetual-listing snapshot, shortability shown for only 29% of member-days. Most careful implementation found |
| AIMS QFE 2026, adaptive copula pairs (SHOWN) | Binance perpetuals, 10 coins, hourly, 2021-2023 | Standalone pairs sleeves -14.3% to -16.3% net at about 0.12% round trip; the "overlay" tracks buy-and-hold (correlation 1.00) | Internal inconsistencies, including an appendix table labelled "illustrative; replace with actual values from your backtest output" |
| abailey81/Crypto-Statistical-Arbitrage (README SHOWN) | Altcoin stat-arb and BTC futures curve | Claims Sharpe 1.61 and 5.81 (95% win rate over 44,652 trades) | No data provenance, fill model or shorting method stated; 0.20% four-leg round trip. Not credible without code inspection (INFERRED) |
| ccollins80/crypto-stat-arb (README SHOWN) | 12 hourly pairs, market-neutral | Walk-forward Sharpe 2.52 at 7 bp | Venue and data unstated; its observation count is inconsistent with its stated period |
| Makarov and Schoar, JFE 2020 (summary SHOWN) | Bitcoin prices on 34 exchanges in 19 countries | Cross-country gaps large and persistent (Korea up to 40%), driven by capital controls; within-country gaps typically under 1%; crypto-to-crypto spreads about 10 times smaller than fiat spreads | Peer-reviewed; arbitrage-limits paper, not a trading-signal test |
| Coinbase premium (CryptoQuant and press, SHOWN as commentary) | Coinbase BTC-USD minus Binance BTC-USDT as US-demand gauge | Widely cited as a demand signal | No peer-reviewed test of its predictive value found in this search: CLAIMED |
| Cross-exchange price formation, arXiv 2108.09750 (SHOWN) | 14 BTC markets, 50 ms | Explains 10-37% of 500 ms returns; fee regime affects which venue leads | Sub-second; nothing at hours or days |

**Finding 1 (INFERRED from the table, consistent across independent sources).** Published crypto pairs and stat-arb
profits appear only at minute or 5-minute frequency, with near-zero or negative fees (maker rebates) and shorting
through perpetuals. At daily frequency, results are flat or negative before costs (Fil and Kristoufek; bryanvine).
In-sample cointegration does not persist out of sample (bryanvine: 210 pairs negative before costs). The one careful
point-in-time implementation turns positive survivor-only results negative once dead coins are included (Aroesler1).
CryptKeep trades Coinbase spot at 0.25% maker and 0.50% taker per side, with no shorting. None of the positive
results was obtained under conditions close to that.

**Finding 2 (SHOWN, CryptKeep's own records).** Long-only relative rotation has already been tested three ways at daily
or weekly frequency: E6 cross-sectional momentum (FAIL), the EUR residual-rank screen (DO_NOT_ADVANCE; residual never
beat raw), and the EUR 14-day catch-up screen (INCOMPLETE, 9 events). These are tested results for those designs, not a
rejection of every relative-value mechanism.

**Finding 3 (SHOWN, local metadata).** The Coinbase daily archive (492 USD products) and the Binance daily archive (677
USDT pairs) share 287 tickers; 252 have at least 365 days on Coinbase; 50 of the 287 were delisted on Coinbase by
2026-10-12. Ticker matches still need an identity check (shared tickers can be different assets). A daily
cross-exchange price-divergence panel can therefore be built offline, for hundreds of coins, from 2017-2019 onward.

**Finding 4 (CLAIMED, external; affects existing designs).** Aroesler1's survivorship gap (+0.97 Sharpe) is a
quantified warning for any study on current-listed data. Study A's hourly archive holds products listed at fetch only;
LOWVOL-1 already states the same limit. Study A should state the expected direction of this bias in its limits.

## 2. Long-only or short-only? (per mechanism)
- Market-neutral pairs and baskets: need a short leg. Coinbase spot cannot short; perpetual shorting would change the
  account, costs and risk. A long-only version (hold the cheaper member of a related basket instead of a fixed mix)
  keeps market exposure and captures only the long side of the convergence. No evidence was found that the long side
  alone earns more than costs at daily frequency; CryptKeep's own long-only rotations failed (Finding 2).
- Cross-exchange divergence used as a signal (not arbitrage): directional, so it is long-only compatible. Buy on
  Coinbase when the signal is favourable, hold cash otherwise.
- Relationship stability: a measurement, needs no position at all.

## 3. Proposals (each a design to write only after owner approval; nothing here authorizes a run)

**XVENUE-1: does the Coinbase-Binance daily price gap predict Coinbase returns?**
- Mechanism: a coin trading richer on Coinbase than on Binance may signal US-centred demand that has not yet spread
  (Makarov and Schoar: gaps open with demand and close slowly where arbitrage is costly). Competing explanations:
  USDT trading away from USD (common to every coin), stale closes in thin coins, close-time mismatch, ticker identity
  errors.
- Construction: daily close ratio Coinbase USD / Binance USDT per co-listed coin. Split it into the common part
  (cross-sectional median of all coins that day, which absorbs the USDT/USD rate and broad US-versus-offshore demand) and
  the coin-specific residual. Test both: the common part as a market-exposure signal, the residual as a cross-sectional
  signal, one week ahead, Coinbase returns, controls as in XSECT-CHAR-1.
- Why it is new: no peer-reviewed test of the Coinbase premium's predictive value was found; the coin-level residual
  across hundreds of coins has not been tested in CryptKeep or in the sources above.
- Data: local archives only (Finding 3); offline research use only for Binance data (licence note).
- Cost: low. Prior: modest; the common part is the better-documented channel.

**RELSTAB-1: do crypto price relationships persist long enough to trade?**
- A measurement before any relative-value trading design: for every pair (and for data-driven clusters built only from
  past correlations) in the Coinbase daily universe, how often does a relationship found in one window (cointegration,
  high correlation, spread half-life) still hold in the next, compared with a null built by permuting dates? Reported by
  liquidity tier and frequency (daily; hourly where the 395-product archive allows).
- Decision value: if persistence is no better than the null, every pairs or basket design is closed for this universe
  with evidence; if it is better in some tier, that tier is where a long-only rotation design would start.
- Cost: low; no portfolio simulation.

**Not proposed: market-neutral pairs or basket arbitrage.** Reason: requires shorting the account does not have, and
the only positive published results rely on minute frequency and fee rebates (Finding 1). Reopen if the account gains
perpetual or margin access with maker rebates, or if RELSTAB-1 shows persistence well above the null at daily
frequency.

**Change proposed to an existing draft (one line, flagged):** add to Study A's limits that the hourly archive is
current-listed only and that survivorship biases results upward, with the Aroesler1 magnitude cited as an external
example.

## 4. Open points
- The owner's message mentions an external implementation with funding-data substitution and look-ahead defects. The
  closest match found is Aroesler1/crypto_stat_arb, which documents its own funding and listing proxies; if a different
  repository was meant, its name is needed to inspect it.
- Source code of bryanvine/alpha-research and Aroesler1 was not opened (only their published pages); their data-provenance
  statements above are CLAIMED until the code is read.
