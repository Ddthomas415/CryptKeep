# Amendment 1 to PREREGISTRATION.md (frozen 77ca3cbd...): data source

Date: 2026-12-05, before any data read or download. Author: former research AI. Reason: an error in the frozen file (O-233).

## Correction
The frozen design says the 12 coins need a new public download because the USD candles in the repo have large gaps. That checked only `research/coinbase_listing_stepB_20261019/`. A complete daily archive already exists: `cryptkeep_data_archive/xs_momentum_20261012_candles_v1/` (Coinbase Exchange public daily candles, 492 USD products, fetched 2026-10-12; PACKAGE.SHA256 d71001f6...; INVENTORY.csv 63cfef54...). Its inventory shows all 12 coins with no internal gaps, each to 2026-10-11 (MATIC-USD to 2025-10-14, delisted), which is exactly the end of period H:

| Coin | First day | Rows | Inventory SHA-256 (first 16) |
|---|---|---|---|
| APT-USD | 2022-10-19 | 1454 | 98b597ed60fe1bcd |
| ARB-USD | 2023-03-23 | 1299 | 9b500e3855e6cbb5 |
| BNB-USD | 2025-10-22 | 355 | 3a8ff0874e3e5286 |
| BONK-USD | 2023-12-14 | 1033 | 3a41f39dccb18f99 |
| INJ-USD | 2022-09-20 | 1483 | f82b231908112390 |
| JTO-USD | 2023-12-07 | 1040 | 26acf294d563f002 |
| MATIC-USD | 2021-03-11 | 1679 | 4d2d9726e6552410 |
| OP-USD | 2022-06-01 | 1594 | b93d1557244cd35e |
| PEPE-USD | 2024-11-13 | 698 | 7f622aa6976fe5cc |
| PYTH-USD | 2025-02-20 | 599 | c0ff4acf66aaf2cc |
| SUI-USD | 2023-05-18 | 1243 | c1d90ee49c7e83ef |
| WIF-USD | 2024-11-13 | 698 | e22ee7a2b8b7e601 |

## Change
- Data: the archive above, hash-checked against its SHA256SUMS and the rows above before use. No download; the "Data" section's download and fetcher steps are withdrawn, and step 3 becomes "verify archive hashes; data report".
- Data reuse is recorded: this archive was used by E6 and VOLFC-1 (`trial_ledger_reconciliation_20261015/data_overlap.csv`); none of the 12 coins was a tested symbol in E10 or MANDATE-3, so no per-coin result was seen on these files.
- Everything else (rule, periods, classification, costs, steps 4-5, case against) is unchanged.
- The fetcher change built for the download (`scripts/research/fetch_coinbase_listing_dates.py` 665f9666...) is not needed for this test; it stays uncommitted and unreviewed, for the owner to keep or discard.
