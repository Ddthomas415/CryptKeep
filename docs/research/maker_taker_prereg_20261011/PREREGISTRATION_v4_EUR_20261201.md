# Maker versus taker execution (E1): v4, EUR pairs added, freeze text

Date: 2026-12-01. Author: Claude. Risk: HIGH (financial research methodology).
Bot relation: STANDALONE (public market data only; no bot, runner, order or account path).

**Status: FREEZE TEXT, PENDING OWNER APPROVAL. Not independently reviewed.**
- Owner, 2026-12-01: "Approved to extend and freeze maker_taker_prereg_20261011 to cover our Coinbase EUR pairs
  (BTC-EUR, ETH-EUR), documentation/spec only—do not start any market measurement or order test until I review and
  approve the frozen spec."
- This file's SHA-256 is recorded in the work log. On the owner's approval it is the frozen E1 registration. Any later
  change is a new dated version; this file is never edited.
- Nothing collects, requests, schedules or orders under this document. A collector, host and start date need a
  separate approval after the freeze.

## 0. Relation to earlier versions
- Preserved unchanged: v1 `PREREGISTRATION_draft_v1.md` (21f925a3...), v2 `PREREGISTRATION.md` (22eb1cca...),
  v3 `PREREGISTRATION_draft_v3.md` (2df939fe958ec68592af79a6c161bc1a04aa3fc0d240924bb2a289be18c3694b).
- **Every clause of v3 applies to both panels unless this file replaces it.** That includes the operator's
  2026-10-11 choice of delayed execution with an arrival-book observation, A = actual T0 + 2 s, T1 = actual T0 + 60 min,
  the three fill scenarios with strict trade-through as primary, same-quantity paired methods, exclusion rules,
  the day-block bootstrap, the -10 bps decision rule, the >10% DEGRADED rule, three discarded validation days, the
  fixed 56-day sample and the single end analysis.
- v3 left five gates open (its section 9; `e1_readiness_reconciliation_20261028.md` "Exactly What Remains").
  Sections 3-7 below close them for the freeze, each fail-closed where evidence cannot be obtained in advance.

## 1. What v4 changes
| Clause | v3 | v4 |
|---|---|---|
| Products | BTC-USD, ETH-USD | Panel E: BTC-EUR, ETH-EUR. Panel U: BTC-USD, ETH-USD (v3 design) |
| Decision-bearing result | One verdict | Panel E verdict only, for the account's maker/taker decision; Panel U verdict secondary |
| Reference notional | $500 | Panel E EUR 500; Panel U $500 |
| Fees | Gate open: product fees unconfirmed | Fixed-fee model at the owner-stated account tier 25/50 bps (section 3) |
| Arrival freshness | Gate open: no number | Numeric rule (section 4) |
| Coverage/side/status semantics | Gate open | Section 5 |
| Empty resamples | Gate open | Panel INCONCLUSIVE (section 6) |

No other threshold, fill rule, timeout, sample length or exclusion rule changes.

## 2. Products, panels and events
- **Panel E (primary for the account decision):** BTC-EUR and ETH-EUR on Coinbase. Each UTC day: one hypothetical BUY
  resting at the best bid and one SELL resting at the best ask per product, each sized from a EUR 500 reference
  notional. That gives 4 events per day, nominal 224 over 56 days.
- **Panel U (secondary):** BTC-USD and ETH-USD exactly as v3, $500 reference notional, 224 nominal events.
- The two panels are never pooled, netted or converted across currencies. No FX rate is used anywhere; every cost
  is in basis points of its own quote-currency notional.
- Panel U keeps v3's descriptive Monday subset (the frozen forward test is priced in USD). Panel E has no Monday subset.
- Each product has its own T0 (target 00:00:30 UTC, within v3's 120 s tolerance), its own A = its actual T0 + 2 s
  and its own T1 = its actual T0 + 60 min. A late capture is not backdated.

## 3. Fees: fixed-fee comparison
- **Model fees for all four products: maker 25 bps, taker 50 bps per side.**
- Evidence:
  - SHOWN: account-level spot tier 25/50 bps in the saved normalized observation of 2026-10-11T22:33:20Z
    (`research/coinbase_fee_observation_20261011_review_followup_1.json`, has_promo_fee=false,
    has_cost_plus_commission=false).
  - Owner fact, recorded 2026-11-30: the account is EUR-denominated. Owner statement, 2026-11-30: "actual EUR Coinbase
    fees (0.25% maker / 0.50% taker)".
  - UNVERIFIED: product-specific all-in rates for BTC-EUR, ETH-EUR, BTC-USD and ETH-USD; fee currency; rounding.
- v3 section 3 said "Do not freeze from this account-only evidence", and also described the study as "a fixed-fee
  comparison, not actual charged fees". v4 freezes as that fixed-fee comparison. The owner's approval of this file
  replaces v3's fee gate and adopts 25/50 bps for the whole study; it does not verify product fees. If the real tier
  differs, the divergence is reported and the registered result is not recomputed.
- Fee arithmetic follows v3 section 8: quote fee = x * P * r in quote units. A bps result does not depend on the fee
  currency as long as the fee is proportional to executed quote value; a non-proportional fee convention is reported
  as a deviation.
- Reporting only, no verdict (project rule: costs at the confirmed tier and at 0.90%): D recomputed with the taker
  fee at 90 bps per side and the maker fee unchanged.

## 4. Arrival observability (closes v3 section 4)
For each event, the arrival book qualifies only if all of the following hold. Otherwise the event is excluded for
both methods and all scenarios.
1. The arrival request is initiated in [A, A + 1 s], measured on the collector's UTC clock.
2. The response is received within 5 s of initiation. This is the per-request bound of the approved public shadow
   protocol (`btc_eth_forward_experiment_20261112/PUBLIC_SHADOW_PROTOCOL_20261113.md`).
3. The book carries a source timestamp t_s, and A - 1 s <= t_s <= A + 5 s.
4. t_s is not later than the local receipt time. This is the frozen v3.3 rule against future-dated quotes
   (`CRITERIA_DRAFT_V3_3.md` line 79).
5. The collector host records that its clock is NTP-synchronized at T0 and at T1. If the status is unknown or not
   synchronized, the event is excluded.
- A missing source timestamp excludes the event. This differs from the v3.3 Monday observer, where a missing source
  time may qualify with freshness UNKNOWN, because E1's identifying assumption is the book state at A (v3 section 4).
- The 1 s initiation window and the [-1 s, +5 s] source-time band are **new numbers adopted by the owner's approval
  of this file**. The 10 s age bound in v3.3 is the project's only frozen quote-freshness precedent; it is too wide for
  a book meant to stand for the state 2 s after T0, so v4 uses the 5 s request bound instead.
- A qualifying arrival book is still an observation of the public book, not proof that an order would have been
  accepted at A. Eligibility, post-only rejection and the paired taker walk use this same book (v3 sections 4-5).

## 5. Sources, semantics, coverage and product status (closes v3 section 7 gates)
- **Books:** Advanced Trade public `product_book` for T0, A and T1, per v2/v3. **Trades:** Coinbase Exchange public
  `/products/{id}/trades`, using contiguous integer trade IDs for coverage. Product ids BTC-EUR, ETH-EUR, BTC-USD
  and ETH-USD. No other source substitutes for a failed request.
- **Trade side:** the Exchange trade `side` field is read as the maker order's side, not the aggressor's. This is the
  convention recorded in the reviewed Monday observer source (`capture_candidate_execution_diagnostic.py`,
  sha256 87e14268..., field `trade_side_semantics`). It is used only by the queue-inferred scenario, counting
  at-limit prints whose maker side equals the hypothetical order's side. The primary strict trade-through scenario
  uses price only.
- **Interval coverage:** an event's trade record covers [A, T1] only if the collector holds:
  - at least one trade with time < A and at least one with time > T1;
  - every trade ID between them, with no gaps or duplicates that disagree.
  A quiet interval is covered only by such boundary trades with consecutive IDs, never by an empty response. Thin
  EUR books may make this harder; a failure is an exclusion, never a waiver.
- **Product status and rules:** Exchange product metadata (`/products/{id}`) is captured at T0 and T1 of every event
  day, with the fields the reviewed diagnostic source already reads (`diagnostic_proof_20261113/
  before_freshness_instrumentation.py` lines 22 and 54):
  - status, plus the flags trading_disabled, cancel_only, post_only, limit_only and auction_mode;
  - base_increment, quote_increment and min_market_funds.
  A status other than online, or any of the five flags not false, at T0 or T1 excludes that product's events.
  q = floor_to_base_increment(500 / mid0) must be positive with q * mid0 >= min_market_funds. Limit prices are the touch
  prices, which are already on quote_increment.
- **Depth:** insufficient arrival depth for q, or insufficient T1 depth for any residual up to q, excludes the event
  (v3 section 5). EUR books are expected to be thinner; exclusions count toward that panel's 10% DEGRADED limit.

## 6. Inference and decision (closes v3 sections 7 and 9 gates)
- Each panel is analysed separately with v3's circular day-block bootstrap:
  - 10,000 resamples;
  - primary block 7 days, sensitivity blocks 3 and 14;
  - all of a day's events stay together.
  Seeds: Panel U 20261011 (v3), Panel E 20261201.
- **Empty resamples:** if any of a panel's 10,000 primary resamples contains no valid paired event, that panel's
  verdict is INCONCLUSIVE, and the count is reported. There is no imputation, zero-fill or redraw.
- Verdicts per panel: MAKER SUPPORTED if the 95% CI upper bound of mean D is below -10 bps; MAKER NOT WORTH IT if the
  lower bound is above -10 bps; otherwise INCONCLUSIVE. A panel with more than 10% exclusions is DEGRADED and cannot be
  MAKER SUPPORTED. Secondary scenarios cannot upgrade a primary result.
- **Multiplicity:** only the Panel E verdict bears on the account's execution decision. Panel U is reported with its
  own verdict as research context, for the USD-priced forward test. It cannot justify maker execution on the EUR
  account, and a Panel U result never changes a Panel E verdict. No pooled or best-of-two result is computed.
- Always reported, per panel:
  - fill rates and fractions under all three scenarios;
  - D by product and side;
  - the 95th-percentile maker-method cost;
  - block-length sensitivity;
  - the 90 bps taker reporting sensitivity;
  - exclusions by reason, day, product and side;
  - the empty-resample count.

## 7. Validation, schedule and scope
- Three consecutive validation days cover all four products. No costs or fills are computed. They must show:
  - every section 4 field is present (source timestamp, initiation and receipt times, NTP status);
  - section 5 coverage works;
  - byte-identical deterministic replay of the raw files.
  If the chosen endpoint does not supply a source timestamp, validation fails and E1 does not start; the rule is not
  relaxed.
- The 56-day sample starts on the first UTC day after validation passes; both panels run on the same days. One
  analysis at the end; interim checks are data-health counts only. No extension, shortening, tuning or replacement
  source.
- The analysis script is written, reviewed and hashed before study day 1.
- Not authorized by this document: any request to Coinbase, collector code, host, schedule, account access,
  credential use, order or order test, and any change to the v3.3 forward test, the bot or a strategy.

## 8. What a result can and cannot change (unchanged from v3)
A Panel E MAKER SUPPORTED result may justify only a separately approved paper ledger at the maker fee plus the
measured non-fill cost. It does not change the v3.3 forward test, enable orders, measure realized fills (none exist),
or show strategy profitability. All fills are CF-MODELLED.

## 9. Known limits carried into the freeze
- Public prints cannot show a fill of an order that was never placed. Realized maker fill probability stays
  UNVERIFIED; queue position is inferred, not observed.
- Product-specific and current fee rates are not verified; this is a fixed-fee comparison (section 3).
- Two-snapshot-plus-arrival observation cannot show cancellations or intra-window book evolution (v3 section 7).
- The always-on host is not chosen. A Mac pilot lost 4 of 43 slots in one night
  (`claude_cowork_direction_20261028.md`, addendum 2026-10-29); host reliability is part of the separate collector
  approval.
