# REG-1: investor regret on Coinbase USD — executable evaluation protocol (DRAFT for owner consideration, NOT FROZEN)

Lead AI (research), 2026-12-12. Prepared under the owner's approval of preparation only. No strategy evaluation was run, nothing was acquired or spent, and the repository is unchanged.

**What was computed to prepare it (SHOWN):** a count-only data qualification on the existing archives (`qualify.py`, `global_deciles.py`). It reuses NEAR-1's eligibility code, so it uses only data up to each signal Sunday. It computes no holding-period returns, no selections and no turnover. Outputs: `qualification.json`, `global_deciles.json`.

## 0. Status of the inputs I was asked to incorporate
- **"248 weekly formations": not reproduced.** On the NEAR-1 universe and calendar there are **251** formation weeks (Stage A 160, Stage B 91). **250** of them have at least 30 eligible coins with a market cap and a 7-day return, i.e. at least 3 coins in every capitalization decile. The one short week is 2021-12-12 (28 coins).
  - I found no record of the 248 derivation in the repo, the archive, the scout reports or the Dec 11–12 sessions.
  - This protocol therefore fixes the **rule** (§3 gate), not a number. The run reports its own count. If AFC's 248 comes from a rule I haven't applied (a different start date, window or exclusion), send the rule; it can replace §3's before the freeze.
- **Internal capitalization deciles: adopted, with evidence (SHOWN).**
  - Internal deciles are formed within each week's eligible, market-cap-mapped Coinbase set. Every decile gets 3–9 coins in every gated week.
  - Global CMC top-1,000 rank deciles would leave a **median of 5 of 10 deciles empty** (maximum 7). Median coins per global decile: 45, 22, 3, 3, 1, then 0 for the rest.
  - The reference-group construction is AFC's statement. I haven't read the crypto paper, so it remains UNVERIFIED by me.

## 1. What this is and isn't
- **It is:** a venue-specific adaptation of the regret mechanism (Arisoy, Bali & Tang 2024; Atilgan et al. 2025; the crypto paper as AFC describes it) to Coinbase USD spot, long-only, weekly.
- **It isn't:** a replication of the original paper. Venue, universe, capitalization source, frequency and costs all differ.
- **Neither stage is unseen data:** E6 and NEAR-1 already used this archive. Stage A probably overlaps the paper's sample (period UNVERIFIED); Stage B probably doesn't.

## 2. Inputs (pinned, existing only)
- Coinbase USD daily candles, `xs_momentum_20261012_candles_v1`: 492 products, 89 delisted at fetch, to 2026-10-11. Pins as in NEAR-1 (`near1.py` PIN; all 494 SHA256SUMS lines verified there).
- CMC weekly snapshots `cmc_weekly_and_trending.tar.xz` (sha 05223937…): 414 Sunday snapshots, 2018-11-04 to 2026-10-04, top 1,000 by market cap.
- Identity map v3 `identity_map.json` (sha 06402231…).

## 3. Universe, gate and timing
- **Eligibility:** exactly NEAR-1 §3–4 (XSECT-CHAR-1 §4 rules, the 365-day history rule, the redenomination screen), plus a CMC market cap and a valid 7-day return.
- **Capitalization timing:** use the **latest snapshot dated strictly before the signal Sunday** (a 7-day lag). The snapshot's time of day isn't documented, so same-Sunday use could leak. Coverage is identical either way (SHOWN: 250 gated weeks under both).
- **Gate:** a week trades only if at least 30 coins qualify (3 per decile). A short week holds cash and is reported. The stage starts at the first gated Monday, so Stage A starts 2021-12-20.
- **Calendar:**
  - Stage A: Mondays 2021-12-20 to 2024-12-30 (expected 159 weeks).
  - Stage B: 2025-01-06 to 2026-09-28, exit 2026-10-05 (91 weeks).
- **Timing:** signal at Sunday's UTC close; trade at Monday's open; hold to the next Monday's open.
- **Asset identity:**
  - A product with several CMC IDs uses the ID with the larger market cap (NEAR-1 rule).
  - **Continuation pairs RNDR/RENDER and MATIC/POL count once.** Both members were eligible together in 25 weeks (SHOWN). In those weeks only the member with the higher 30-day median dollar volume is kept. NEAR-1 double-counted them; this fixes that.
- **Delisting:** NEAR-1 §4. A coin stays eligible until its last candle. With no valid open at exit, it sells at the first valid open within 7 days less costs; otherwise it's written off at 0%, with 50% and last-close sensitivities.

## 4. Signal (one construction)
- **Capitalization deciles:** within each gated week's qualifying set, by lagged market cap. Ties are broken by product ID.
- **REG_i = max of the 7-day returns of coin i's decile peers (excluding i) − R_i(7d).** If i is its decile's best coin, REG is negative, not zero. Excluding i keeps the measure defined in 3-coin deciles.
- **Direction:** high regret is expected to earn more (equity evidence). **The sign and window are AFC's to confirm from the paper before the freeze.** If the paper differs, its sign and window replace these. That is a substitution, not a second variant.
- **Portfolio:** long-only, top regret quintile (floor of 20% of qualifying coins, minimum 5), **equal-weighted.**
  - Why equal weight: the equity effect is stronger equal-weighted, a small account can hold equal weights, and value-weighting would concentrate in 1–3 coins.
  - The P&L is reported split by capitalization tercile so the size dependence is visible.

## 5. Capital accounting and costs
- **Account:** one continuous $1,000 account per stage, rebalanced weekly to equal weights. Only differences are traded; costs fall on traded notional. Cash earns 0%. Weeks with fewer than 5 names hold cash.
- **Costs:** 0.75% per side (base) and 1.15% (stress). Report the break-even cost per side, the absolute hurdle, and the relative hurdle against each benchmark (2c·(T_s − T_b), NEAR-1 §5).
- **Currency:** Coinbase USD. EUR execution qualification is separate and later; it is not a gate for this study.

## 6. Benchmarks
All use the **same qualifying universe**, rules and costs. They are reported, never selected.
1. Equal-weight qualifying universe.
2. **Ordinary momentum:** top quintile by 28-day return.
3. **Peer-relative momentum:** top quintile by R_i(7d) − mean 7-day return of i's decile peers.
4. **Peer-relative reversal:** the bottom quintile of the same measure.
5. BTC buy-and-hold, and cash.

**Why benchmark 4 is decisive (INFERRED from the definitions):**
- Within a decile, ranking by REG equals ranking by −R_i, which is also the peer-relative reversal ranking. The only difference is the decile's upper-tail term: REG = −(peer-relative momentum) + (decile max − decile mean).
- So "regret beats peer-relative reversal" isolates the regret-specific part.
- "Regret beats ordinary and peer-relative momentum" answers a different question: whether buying laggards beats buying winners.

## 7. Measurements, kept separate
1. **Absolute net profitability:** ending value, compounded return, annualised return.
2. **Incremental performance:** weekly excess over each benchmark, with stationary-bootstrap intervals (mean block 4, seed 20261211, B = 10,000) and Newey–West t (4 lags).
3. **Capital impairment:** max drawdown, worst 4-week loss, delisting and write-off count and P&L, weeks in cash.
4. **Predictive test (weekly Fama–MacBeth, rank-scaled):** holding return on own R(7d), decile mean R(7d), decile peer-max R(7d), 28-day momentum, 52-week nearness, 30-day MAX, Amihud, 30-day volatility and log market cap. **The regret hypothesis is a positive coefficient on decile peer-max.** REG itself isn't entered, because it is an exact combination of own return and peer max.
5. **Uncertainty and power:** 90% and 95% intervals, the minimum detectable effect against each benchmark, leave-top-3-weeks-out, by calendar year.
6. **Turnover:** mean weekly one-way turnover of each account.

## 8. Labels (fixed now)
| Label | Condition |
|---|---|
| **ECONOMIC** | Positive absolute net, and positive excess over EW and over peer-relative reversal, in both stages at base cost |
| **PREDICTIVE_NOT_ECONOMIC** | Peer-max coefficient positive with NW t ≥ 2 in both stages, but the economic conditions fail; the cause is classified as costs, turnover, momentum overlap or small caps |
| **NO_EVIDENCE** | Neither of the above, with intervals that exclude the cost hurdle |
| **INCONCLUSIVE** | Neither of the above, and not powered |
| **BLOCKED_DATA** | Pins fail, or Stage A has fewer than 100 gated weeks |

**Any label applies to this adaptation only.** It does not reject the mechanism in other venues, weightings or long-short form.

## 9. Trials
- Strategy cells: 1 strategy × 2 cost levels = **2.** Benchmarks, sensitivities and splits aren't cells.
- Nominal count on this archive: E6 9 + NEAR-1 2 + REG-1 2 = **13, not independent.**

## 10. Limitations known now (SHOWN unless marked)
- **Coverage:**
  - Coins with no CMC market cap (unmapped, or outside the top 1,000) are excluded: median **32% of eligible coins in Stage A and 46% in Stage B.**
  - The study covers the larger, mapped part of the Coinbase universe only.
  - Small deciles: 3–9 coins.
- **Survivorship:** products delisted before about 2022 are absent from the candle archive, and CMC's top-1,000 cut drops coins that fell out.
- **Capitalization quality:** CMC supply is derived (cap ÷ price) and has known reclassification artefacts (RA-1). Ranks into deciles are less sensitive to this than levels (INFERRED).
- **Execution:** Sunday close and Monday open are effectively one instant. Small-coin costs are modelled, not measured.
- **Unverified paper details:** sign, window and the original weighting.

## 11. Build and review
- **Build:** one script reusing `near1.py` (Panel, features, simulate, bootstrap). About one day.
- **Synthetic tests:**
  - no look-ahead: signal ≤ Sunday, cap ≤ Sunday − 7;
  - decile assignment and tie-breaks;
  - peer-max excluding self;
  - continuation dedup;
  - the collinearity guard;
  - netting and turnover;
  - delisting valuation.
- **Hand checks:** 25 seeded (coin, week) REG values recomputed from raw candles and snapshots.
- **Review:** an independent pre-run review, then the freeze (hashes of protocol, code and inputs), one run, and an independent post-run verification.
- **Compute:** minutes. No new data, no spending.

## 12. Needed before the freeze
1. **AFC:** the paper's regret sign and window, if they differ from §4, and the rule behind "248".
2. **Owner:** authorization to freeze and run once.
