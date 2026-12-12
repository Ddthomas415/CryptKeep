# AFC-004 final disposition record (2026-12-12)

**Status:** the scoped assignment is complete and recommended for owner closure. Only the owner may close it. This record consolidates what exists; nothing was collected, run, built or spent to produce it.

**Labels:** SHOWN (computed from saved files), CLAIMED (third-party), INFERRED, UNVERIFIED.

## 1. Measured results and their verification status

### 1a. A-1, 2026-12-06 subset: independently reproduced (owner, 2026-12-12)
Source: E1 off-server copy `e1_evidence_20261210/e1_offserver_20261206/` (day.tar sha256 05b4da22…). The server copy of these files used in the 10-day run is byte-identical (checked).

| Snapshot | Taker gross best (€100 / €1,000) | Taker net best | Maker-conditional gross best | Maker-conditional net best | Parity deviation | Book-time skew |
|---|---|---|---|---|---|---|
| T0 00:00:30 | D2 +1.55 / +1.54 bp | −197.0 bp | D2 +7.41 bp | −92.3 bp | −4.48 bp | 955 ms |
| A (+2 s) | D2 −7.91 / −8.17 | −206.3 | D2 +8.69 | −91.0 | −2.19 | 891 ms |
| T1 (+1 h) | D1 −2.25 / −2.81 | −200.7 | D2 +2.24 | −97.4 | −0.18 | 677 ms |

Hurdles: taker **202.5 bp** (4 × 50 bp, compounded); maker-conditional **100.6 bp** (4 × 25 bp). **Qualifying observations: 0.**

### 1b. A-1 ten-day extension (2026-12-03 → 12-12): submitted, not independently reproduced beyond Dec 6
- **Source:** E1 server books, copied read-only (`e1_books_20261203_20261212.tar`, a4ad2ebe…); 30 four-book sets, none missing.
- **Taker gross:** best **+2.5 bp** (Dec 7, T0).
- **Maker-conditional gross:** best **+12.8 bp**.
- **Parity deviation:** −4.5 to +4.2 bp.
- **Qualifying observations:** **0 of 120 taker, 0 of 60 maker-conditional.**
- **Depth:** at least €10k within 10 bp on every leg in every set.

### 1c. B-1, Coinbase ↔ Kraken BTC/USD: submitted
- **Data:** 19,064 `live_public` pairs, 2026-03-23 → 11-15, about 30% time coverage.
- **Distribution:** p99.9 about 5.6 bp per direction; 9 snapshots above 10 bp, 3 above 25 bp, 1 above 50 bp.
- **Qualifying observations: 0** above the taker hurdles of 110–130 bp.
- **The single 56 bp snapshot** sits above the lowest maker-conditional hurdle (55 bp). It is very likely a stale Kraken quote, unchanged across five minutes while Coinbase moved about $236 (INFERRED).
- **Verification status:** the owner's acceptance confirms unfavourable cost economics "within the supplied evidence". Whether B-1 itself was reproduced independently is not stated to me, so it is recorded as **submitted**.

## 2. Methodological limitations (preserved)
1. **A-1 sampling:** three snapshots a day over 10 days. Not continuous, and no stress events.
2. **A-1 synchronization:** book timestamps 0.41–1.26 s apart (requests within 1–3 ms), so a small apparent gain can be a timing artifact.
3. **A-1 maker figures are conditional:** they assume full, simultaneous fills at the touch, which E1's fill data has not evaluated.
4. **B-1 quotes:** top-of-book only. Sequential REST quotes with no exchange timestamps, about 5-minute cadence, about 30% time coverage, and the longest gap ≈2,060 h. No Kraken depth.
5. **Fees:** Coinbase is CryptKeep's observed tier (25/50 bp, 2026-10-08). Kraken is the public retail schedule (40/80 and 30/60 bp, CLAIMED); there is no Kraken account.
6. **Not modelled:** order minimums and increments, withdrawal and rebalancing costs, latency competition. Each would only raise the hurdles.
7. **No annual projection** is made, and snapshot persistence is not treated as continuous executable opportunity.

## 3. Original evidence (Mac: `cryptkeep_data_archive/`)
- **`afc004_20261212/`:**
  - code: `a1_cycle.py` (fbdffc1d…), `b1_xvenue.py` (e2b3ad15…);
  - results: `a1_result.json` (2a3f86c0…), `b1_result.json` (6fe79f03…), `AFC004_A1_B1_RESULTS_20261212.md` (25578239…);
  - books: `e1_books/` (tar plus extracted manifest), `SHA256SUMS.txt`.
- **Dec-6 source:** `e1_evidence_20261210/`.
- **Quote source:** `crypto-bot-pro/.cbp_state/data/crypto_edge_research.sqlite`, read-only.
- **Prior assessments:** the engineering Lead AI submission (2026-12-11); `afc004_005_20261212/AFC004_005_REASSESSMENT_20261212.md`.

## 4. Corrections recorded
1. **Quote archive start date:** the quote archive starts **2026-03-23**. The six rows dated 2026-03-18 are `sample_bundle` fixtures, three of them crossed (bid above ask). My earlier "Mar 18 – Nov 15" description was wrong, and the fixtures were excluded from B-1.
2. **Capital table assumption:** the engineering submission's 5–10 bp net per trade does not hold on these routes. Measured **gross** deviations are at most 2.5 bp (A-1 taker) and a p99.9 of about 5.6 bp (B-1).
3. **E1 raw days on the server:** the E1 preservation note (2026-12-10) recorded server raw days as uncopied. The **book files** for 2026-12-03 → 12-12 are now archived. Trades and metadata are still server-only.
4. **AFC-002:** no AFC-002 scope record was located anywhere searched. Reconciliation used the existing execution-cost evidence instead.

## 5. Disposition
**Closed on evidence, pending owner closure:** CEX–CEX arbitrage on BTC/ETH majors (Coinbase four-leg cycle; Coinbase ↔ Kraken), at CryptKeep's observed fee tier and Kraken's published retail tiers.

**Reopen if any of these occurs:**
- an attainable fee tier at or below about 1 bp per leg;
- archived evidence of a dislocation, with exchange timestamps and depth, that exceeds the relevant hurdle (A-1 ≥ 202.5 bp taker / 100.6 bp maker-conditional; B-1 ≥ 110–130 bp taker / 55–65 bp maker-conditional);
- E1 maker-fill evidence showing simultaneous four-leg fills are attainable **and** gross deviations above 100.6 bp.

## 6. Separate unresolved opportunities (not tested; not rejected)
| Opportunity | Why unresolved | What would be needed (not authorized) |
|---|---|---|
| **Stress-only activation** (CEX–CEX during crashes) | No comparable stress event in the covered windows (B-1 coverage ≈30%; A-1 has 3 snapshots a day) | Continuous collection with exchange timestamps and depth on both venues; a Kraken account; latency assessment. Low expected decision value |
| **Stablecoin cross-venue arbitrage** (USDC/USDT/USD) | No stablecoin quote archive; near-zero inventory risk is its distinguishing feature | New collection; venue-specific fee confirmation |
| **DEX–CEX arbitrage** | Documented realized spreads of 1.24–1.62% would clear CryptKeep's fees (CLAIMED, Schwertfeger & Vogt); route status today and capacity UNVERIFIED | An owner policy decision on wallet custody and bridge and smart-contract risk before any research |
