# Derivatives and signed-flow data: sources, fields, traps and licence (2026-12-05)

Author: former research AI. Owner approved this note and two sample downloads (2026-12-05). Purpose: the basis for
any acquisition the owner may authorize for Study D (joint derivatives positioning, P11 extension) and P06 (signed
order flow). No bulk data acquired; no analysis run.

## 1. What CryptKeep already holds
- Funding: Binance BTC (from 2019-09-10) and ETH (from 2019-11-27) only (`research/crash_brake_20261013/binance_funding_raw.jsonl`,
  15,309 lines); a two-asset file `research/funding_carry_raw_20261012.json`; about 75 days of OKX BTC funding
  (`docs/research/funding_join_coverage_review_20261005.md`).
- Open interest, basis: none found under `research/`, `docs/research`, `data/` (searched 2026-12-05).
- Binance daily spot candles (677 USDT pairs incl. delisted, `docs/research/raw_archives_20261009/`) keep time, OHLC and
  quote volume only; taker-buy volume was not kept.

## 2. Free source checked: Binance Vision (data.binance.vision)
SHOWN by public bucket listing (no file downloaded except the two samples):
- `data/futures/um/monthly/fundingRate/<SYMBOL>/`: at least 1,000 symbol folders. BTCUSDT: 83 monthly files,
  2020-01 to 2026-11.
- `data/futures/um/daily/metrics/<SYMBOL>/`: at least 1,000 symbol folders. BTCUSDT from 2020-09-01; SOLUSDT from
  2021-12-01 (listing truncated, later dates not seen).
- Each file has a `.CHECKSUM` (SHA-256); both samples matched.

SHOWN by the two samples (stored outside the repo: `cryptkeep_data_archive/binance_vision_samples_20261205/`):

| File | Bytes | SHA-256 | Columns | Rows |
|---|---|---|---|---|
| BTCUSDT-fundingRate-2026-11.zip | 897 | 984610400ab023b5... | calc_time (ms), funding_interval_hours, last_funding_rate | 90, 2026-11-01 00:00 to 11-30 16:00, interval 8 h |
| BTCUSDT-metrics-2026-06-25.zip | 11,316 | 56e0751dabd8108d... | create_time (text, UTC), symbol, sum_open_interest, sum_open_interest_value, count_toptrader_long_short_ratio, sum_toptrader_long_short_ratio, count_long_short_ratio, sum_taker_long_short_vol_ratio | 288, 5-minute, 00:00 to 23:55 |

Observations:
- Funding carries its own interval (`funding_interval_hours`), so assets with 4-hour or 1-hour funding can be
  normalized per hour. 30 of 89 gaps are 28,799 s rather than 28,800 s: calc_time is not exactly on the grid; round to
  the funding interval. Funding is a rate per interval, not a settled payment.
- Metrics contain open interest in coins and in USD, three positioning ratios and a taker buy/sell volume ratio. The
  taker ratio is an aggregate signed-flow measure (P06) available free at 5-minute resolution for futures.
- Timestamps (issue #491, opening post SHOWN 2026-12-05): from 2026-06-25 the `create_time` label reportedly marks the
  start of the 5-minute period instead of the end, and the 06-24 and 06-25 files both carry a 00:00 row. The sample is
  consistent with start labels (00:00 to 23:55 in the 06-25 file); confirming the duplicate needs the 06-24 file. A
  reversal on 2026-11-16 and off-grid labels are reported in later comments (CLAIMED; not visible here).
  Rule for any loader: assign the label convention by date range, use only values whose period has ended before the
  decision time, and drop or adjudicate duplicate midnight rows.
- Spot archives use microsecond timestamps from 2025-01-01 (forum thread quoting the repository README); futures
  reportedly unaffected (CLAIMED).

## 3. Signed flow for P06
- Futures klines and spot klines on Binance Vision include taker-buy volume (repository README, CLAIMED); trades and
  aggTrades include a buyer-maker flag. Taker-buy volume in daily or hourly klines is the cheap route: one file per
  symbol per month instead of every trade. Individual trades are only worth fetching if the aggregate fails.

## 4. Other source (not checked in depth)
- Coinalyze API: funding and open-interest endpoints, free tier; the outside reviewer reports intraday retention of
  about 1,500-2,000 points and longer daily history (CLAIMED).
- Paid vendors (for example Tardis) exist; no purchase recommended.

## 5. Licence (SHOWN: Binance Vision Terms of Use, version 1.0, last updated 2026-08-26)
- Permitted: personal non-production historical backtesting, academic research.
- Prohibited: live proprietary trading execution, automated commercial order generation, integration into trading
  bots, redistribution or hosting; derivative works carry CC BY-NC-SA 4.0. Amendments do not affect data downloaded
  under earlier terms.
- Practical rules adopted here: (1) Vision files stay outside the repository, which may be public, so they are not
  hosted or redistributed; (2) they are used for offline research only; (3) no live CryptKeep component reads them;
  a strategy that reaches live use takes its inputs from a source whose terms permit it. Whether a strategy developed
  through permitted research may later trade on other data is a legal question for the owner; this note does not
  decide it. Whether these terms cover the Binance API data fetched on 2026-10-09 is UNVERIFIED.

## 6. Acquisition sizing (for a later owner decision; nothing requested yet)
At the sample sizes (metrics about 11 KB per symbol-day; funding about 1 KB per symbol-month), the 25-coin mandate set
over 2020-2026 would be roughly 25 x 2,200 days x 11 KB = about 600 MB of metrics and well under 1 MB of funding
(INFERRED from two samples; file sizes vary by symbol). Mandate coins without a Binance USD-M contract would have no
data; coverage per coin is to be counted from the listing before any download.

## Dated correction (2026-12-05, independent sample check)

- The saved funding timestamps are integer milliseconds. Of 90 rows, 50 land on
  the eight-hour grid and 40 are 1-5 ms after it. The one-second characterization
  is consistent with truncating fractional-second gaps; it is not an offset
  measured in the file. Preserve raw timestamps for point-in-time availability;
  any normalized interval key must not make a value available earlier.
- At the observed 897 bytes per monthly funding ZIP and 83 months, 25 complete
  series would be about 1.86 MB before checksum sidecars, not under 1 MB. This is
  a sizing illustration, not measured 25-coin coverage.
- The June 25 metrics ZIP matches the quoted 288 labels, from 00:00 through
  23:55 UTC. This is consistent with [issue #491](https://github.com/binance/binance-public-data/issues/491),
  not a local reproduction of the June 24-25 duplicate or availability convention.
  The taker ratio is a one-venue futures imbalance proxy, not international signed
  volume or evidence of Coinbase EUR order flow.
