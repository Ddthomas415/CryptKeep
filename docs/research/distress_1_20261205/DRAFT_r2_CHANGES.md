# DISTRESS-1: changes for draft r2 (2026-12-05; r1 left unchanged)

r1 = `PREREGISTRATION_DRAFT.md` (SHA-256 6efa9ac67d70f669...). r2 = r1 plus these changes. Author: former research AI;
owner approved incorporating the Binance archive (2026-12-05). Not frozen.

## Why
r1 used Coinbase only, where 2026 may have too few events (16 delistings in the year; fewer resolve by the data end).
`docs/research/raw_archives_20261009/binance_daily_all_incl_delisted.tar.xz` holds 677 Binance USDT pairs ever listed,
from 2017-08-01 (O-236). 193 of them are absent from the 484 pairs trading on 2026-10-09
(`binance_daily_current484.tar.xz`). The archive records no listing status (fetch_summary.json: symbols and row counts
only), so "absent on 2026-10-09" includes renames and migrations (for example BCCUSDT).

## Change 1: second venue, separate outcome definitions
- O1-B (Binance stopped trading): last candle at least 13 weeks before 2026-10-09, pair absent from the 484-pair list,
  and not adjudicated as a rename or migration. Adjudication uses names, tickers and dates only (no returns), and the
  list is written and frozen before any outcome is counted. A pair that reappears under a new ticker is a migration.
- O2 and O3 (collapse, sustained distress) apply to Binance pairs unchanged, using close prices.
- Coinbase and Binance results are reported separately and pooled; pooled results count a coin listed on both venues
  once per venue, with the overlap reported.

## Change 2: test years and event floor
- Binance out-of-sample years: 2019 to 2025 (training from 2017-08 onward on an expanding window), plus 2026 to the last
  decision whose outcome window ends by 2026-10-09.
- The 10-event floor applies per venue-year; a Coinbase year below it is still reported, labelled BLOCKED_DATA for
  that venue-year, and the pooled result decides the verdict.

## Change 3: predictors and universe on Binance
Dollar volume = quote volume (USDT treated as USD; a depeg check on USDT is outside scope and stated). Liquidity floor
USD 10,000 median 30-day quote volume, as in r1. Age = days since the pair's first candle.

## Change 4: licence
Binance data is used for offline research only and is not stored in the repository
(`../derivatives_data_note_20261205/NOTE.md` section 5). A live distress screen, if ever proposed, would need a
permitted data source.
