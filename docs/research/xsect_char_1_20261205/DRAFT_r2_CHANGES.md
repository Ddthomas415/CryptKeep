# XSECT-CHAR-1: changes for draft r2 (2026-12-05; r1 left unchanged)

r1 = `PREREGISTRATION_DRAFT.md` (SHA-256 d423269e8d126595...). r2 = r1 plus these changes. Author: former research AI;
owner approved incorporating the Binance archive (2026-12-05). Not frozen.

## Why
O-236: the Binance daily archive (677 USDT pairs incl. delisted, from 2017-08-01, quote volume) was missed. It gives a
second venue for every characteristic and, for H3 (abnormal volume), the same venue as the source paper (Garfinkel,
Hsiao, Hu: Binance, 2018-2021), so a test after 2021 is out of that paper's sample.

## Change 1: Binance replication set
- Universe: USDT pairs, same exclusions and gap rules as r1 section 4, median 30-day quote volume at least
  USD 1,000,000 (Binance volumes are larger than Coinbase's; the floor is fixed here, before any return is seen).
- H1, H2, H3, H5, H6, H7 computed the same way with quote volume as dollar volume. H4 (supply growth) needs the CMC
  identity map, which covers Coinbase products only; H4 is not replicated.
- Periods: discovery 2019-01 to 2024-12, confirmation 2025-01 to 2026-09, as r1 (Binance discovery may start earlier
  than Coinbase's; Phase 0 counts decide).
- Role: confirmatory. Coinbase remains the primary test and Holm family (7 tests). A Coinbase PREDICTIVE result is
  reported as REPLICATED if the Binance mean slope has the same sign in both periods; Binance-only effects are
  reported as descriptive, not as discoveries.

## Change 2: H3 out of the source paper's sample
On Binance, H3 is additionally reported for 2022-2026 alone (after the paper's sample ends). The paper's conditioning
on margin availability is still not tested (no dated margin or perpetual-listing data on file; the funding listing in
`../derivatives_data_note_20261205/NOTE.md` could supply perpetual listing dates if downloaded later).

## Change 3: hourly companion
Study A (`../hourly_leadlag_1_20261205/`) is the hourly form of H5 on the 395-product Coinbase hourly archive.

## Change 4: licence
Binance data is used for offline research only and is not stored in the repository
(`../derivatives_data_note_20261205/NOTE.md` section 5).
