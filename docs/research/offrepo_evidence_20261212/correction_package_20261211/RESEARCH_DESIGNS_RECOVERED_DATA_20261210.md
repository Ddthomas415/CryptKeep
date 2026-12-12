# Research designs using recovered and existing market data (2026-12-10)

Prepared by the Lead AI (research). These are designs only: nothing has been run, and running any of them needs owner authorization. Labels: SHOWN (read in data or records), CLAIMED, INFERRED.

**Data used:**
- `.cbp_state/data/crypto_edge_research.sqlite` on the owner's Mac, read-only (`immutable=1`). Coinbase BTC/USD 5-level book: 15,485 snapshots, 2026-07-02 to 11-15. Coinbase and Kraken BTC/USD quotes: 19,064 shared-cycle pairs. OKX BTC perp basis: 18,814. OKX open interest: 15,484. Gaps: 382 over 1 h, including Aug 14–23 and Nov 4–12.
- E1 books and trades for BTC-EUR, ETH-EUR, BTC-USD and ETH-USD. Day 12-06 is preserved in `cryptkeep_data_archive/e1_evidence_20261210`; 12-03 onward is on the server.
- Existing candle archives: Coinbase USD (492 products), Coinbase EUR (to 12-01), Binance daily.

**Multi-symbol rule for all three designs:** BTC/USD measurements are reported as BTC/USD results. They are never applied to altcoins as if they transfer. Where no altcoin ground truth exists, the altcoin quantity is reported as UNMEASURED, or as an unvalidated estimate with that label.

## D1. Empirical execution cost (first priority)
**Question:** what does a CryptKeep-sized order actually cost, component by component, and how far are the cost assumptions in existing studies from measured values?

**Components, kept separate in every output:**
| Component | Definition | Data that measures it | Status |
|---|---|---|---|
| Fee | Exchange commission by account tier and order type | Account's observed tier and the D3 baseline (0.50% taker; 0.25% maker as sensitivity only; work log 60290) | Known by schedule; not measured from fills |
| Quoted spread | (ask − bid) / mid at the snapshot | Book and quote snapshots | Measurable for BTC/USD (Mac DB) and the E1 pairs |
| Depth | Notional available within the first 5 levels, and within ±5/10/25 bps of mid | 5-level book (`bid_notional`, levels) | Measurable for BTC/USD; for E1 pairs at E1 capture times |
| Slippage (modelled) | Cost of walking the book for order size Q against mid at the snapshot, beyond the half-spread | Same | Measurable as a simulation on snapshots, not as fills |
| Realized execution cost | Fill price against the arrival mid, plus fees, for real or paper orders | Real or paper fills | **No fill data exists** for CryptKeep strategies. E1 measures maker-fill feasibility from trades, not CryptKeep's own fills. |

**Measurements on existing data:**
1. BTC/USD (Mac DB): distribution of quoted spread, depth and modelled slippage for Q = $100, $250, $500, $1,000, $5,000. By hour of day, by weekday, and on the 5% highest-volatility days. Compared with the per-side slippage each study assumed: 5 bps (BTC+ETH harness), 10 bps (E10), 25 bps (E6, leader and CMC studies). Reported as an implied upper and lower bound on cost drag per study.
2. E1 pairs (preserved and server days): the same components for BTC-EUR and ETH-EUR at E1's capture windows. That gives EUR versus USD for the same assets.
3. Fees: the scheduled fee per side against the measured spread and slippage. Fees, not spread, are expected to dominate for BTC (INFERRED from the median spread of about 0.001 bps). The design reports the split rather than assuming it.

**Altcoins, no transfer assumed:**
- Candle-based spread estimators (Corwin-Schultz, Abdi-Ranaldo; frozen before any look) are calibrated on BTC/USD and on the E1 ETH pairs against measured spreads. The result says whether the estimator tracks measured spreads for those two assets.
- That does not validate it for altcoins. Applied to the 25 symbols, its output is labelled "unvalidated estimate".
- Altcoin ground truth would need either new collection (owner decision) or a downloadable altcoin trade/quote archive. Kraken time-and-sales is listed in scout lead `2026-10-21_0743Z_T08.md` #3; downloading needs approval.

**What would show the assumptions are wrong:** the measured BTC/USD half-spread plus slippage at $1,000 exceeds an assumed per-side slippage, or falls an order of magnitude below it. Both are reported; neither changes a registered verdict. Corrections are recorded under the result-status rule.

**Limits:** USD book for BTC; snapshots at 5-minute cadence (fleeting liquidity unobserved); Coinbase Exchange book versus the Advanced Trade account interface (same matching engine, INFERRED, not verified); the Nov 4–12 and Aug 14–23 gaps.

## D2. Cross-venue pricing
**Question:** are BTC price differences between venues large and persistent enough, at 5-minute or longer horizons, to matter after fees? Does one venue lead at those horizons?

**Measurements:**
1. 19,064 shared-cycle Coinbase/Kraken quote pairs:
   - mid-price gap distribution;
   - frequency and size of executable crossings (one venue's bid above the other's ask) against the sum of both venues' taker fees;
   - persistence of a gap across consecutive cycles.
2. Lead-lag at lags of 1–12 cycles (5–60 min) on mid returns. **Limit (SHOWN):** payloads hold bid and ask with no exchange timestamp, and the two requests in a cycle are seconds apart, so sub-cycle leadership cannot be resolved.
3. OKX BTC perp against the Coinbase spot mid (18,814 basis snapshots): premium behaviour around the largest 1% of 5-minute moves.
4. **Multi-symbol, from existing archives:** daily-close divergence for the mandate symbols between Coinbase USD and Binance USDT (shared 00:00 UTC close, stablecoin adjustment stated). This identifies which symbols show persistent cross-venue gaps. It is a daily-scale result, not the BTC 5-minute result extended.

**Overlap:** XVENUE-1 and HOURLY-LEADLAG-1 drafts (`relative_value_scan_20261205/NOTE.md:55–67`; not run). The owner kept longer-horizon transmission open on 2026-12-09.

**Executable reality check:** any crossing must exceed both venues' fees plus transfer or inventory costs. The account trades on Coinbase only (EUR), so a Kraken leg is not currently executable. The measurement is information about price formation, not a trading rule.

## D3. Deleveraging events based on open interest
**Terminology (fixed):**
- **"OI-based deleveraging event"** = a fall in OKX BTC perp open interest beyond a threshold within a window, frozen before any look.
- It is **not** a confirmed liquidation. An OI fall is consistent with forced or voluntary closing.
- The dataset holds no liquidation prints (tables: funding, basis, quotes, open interest, order book, raw funding). Confirmed liquidations need exchange liquidation data. LIQ-1 used a separate two-hour markout file.

**Question (the owner's open item, 2026-12-09, point 7):** after such events, does delaying a long entry by k cycles change the entry price against entering at once, net of the scheduled fee? Report the distribution of outcomes, not a strategy.

**Design:**
- Threshold and window frozen beforehand (one primary and at most two sensitivities, counted as trials).
- Controls: same-hour non-event windows matched on prior 1-hour volatility.
- Outcomes over 15 min to 24 h.
- Events clustered within 6 h count once.
- **Limit:** BTC only; about 4 months; one market regime. The Nov 4–12 gap removes part of the mid-November long flush.

**Multi-symbol extension:** Binance public futures "metrics" archives (open interest for at least 1,000 symbols; `derivatives_data_note_20261205.md:19–34`) would give altcoin OI events. Downloading needs approval. Altcoin results are not inferred from BTC.

## Order and authorization
- **INFERRED priority:** D1 first (it affects the cost assumptions of every study and is the most directly measurable); then D2 items 1 and 4; then D3.
- Each needs owner authorization to run, a frozen design and an independent review of its runner, per standing practice.
- No subagent work is proposed.


## Note (2026-12-11)
The final qualifications for D2 (asynchronous observations versus executable crossings) and D3 (missed gains, non-execution, incremental costs) are in `CORRECTION_PROPOSAL_20261210_v2.md`, section "Final qualifications (v2.1)". They govern where they differ from this file.

---
## D1 decision-value note (2026-12-11; arithmetic on a saved result, nothing run)
- Breadth-gated weekly EUR momentum (`recovered_evidence_20261205/eur_screens/breadth_20261202/result.json`, reproduction of the Dec 2 original; DO_NOT_ADVANCE stands): all-in break-even cost per side = gross P&L / turnover = 804.33/80,804 = 99.5 bp (2022-23) and 1,427.21/131,427 = 108.6 bp (2024-26). Modeled base 75 bp (50 fee + 25 adverse) passes; stress 115 bp (90 + 25) fails. Headroom at base: ~25-34 bp per side.
- So the verdict turns on the true all-in cost of the EUR products actually traded (eligible: BTC, ETH, SOL, ADA, LTC; XRP, DOGE, AVAX, LINK, DOT, MATIC, UNI, ATOM, FIL partly). The account's fee tier is UNVERIFIED for these pairs.
- D1 on existing data measures BTC-EUR and ETH-EUR books (E1) and BTC-USD (collector) only. It cannot settle this verdict. What would: E1-style book capture for the other eligible EUR products (collection; owner approval) — flagged one-line proposal, not a plan change.
- Limits: one in-sample hypothesis, sums of independent EUR 1,000 weeks (not an account), filter vs simpler exposure reduction untested.
