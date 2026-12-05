# Result: frozen per-coin trend test on the 12 untested mandate coins (2026-12-05)

Bot relation: STANDALONE; runtime configuration not checked.

- Design: `PREREGISTRATION.md` (frozen, 77ca3cbd...) and `AMENDMENT_1_DATA_SOURCE.md` (c8bafb5e...: archived data, no
  download). Rule unchanged from E10: weight = min(1, 0.50 / annualised 30-day volatility) when the 28-day return is
  above 0, decided Sunday close, traded next open; each coin alone against holding it; fee 0.50% + 0.10% slippage per
  side (classification), fee 0.90% reported only.
- Runner `run_mandate12.py` (f5af35ea...), independently reviewed (engineering Lead AI, work log 2026-12-05T16:36:50Z
  FAIL, fixes 16:41:31Z, recheck PASS 16:43Z). Simulator check: all 20 stored E10 standalone rows reproduced exactly.
- One run, 2026-12-05T16:44:13Z to 16:44:15Z, exit 0, empty stderr. `result.json` SHA-256
  4f2cc619fdddcc39e64e89f09b08d2410d7444d3fada613f60fc1e066ce3bc33. Data report in `check_output.json`.
- Owner approval of the run: 2026-12-05 ("approve").

## Registered classifications (fee 0.50%)

| Coin | Class | D trend / hold Sharpe | D trend / hold max DD | H trend / hold Sharpe | H trend / hold max DD | H end per $1,000, trend / hold |
|---|---|---|---|---|---|---|
| OP | CANDIDATE | 1.438 / 1.075 | 26.9% / 66.3% | -0.270 / -0.609 | 55.3% / 98.3% | $678 / $45 |
| APT | REJECTED_UNDER_TESTED_CONDITIONS | 0.869 / 1.232 | 28.3% / 73.8% | -0.517 / -0.432 | 74.1% / 97.1% | $485 / $106 |
| INJ | INCONCLUSIVE (mixed) | 2.815 / 3.057 | 36.5% / 39.6% | -0.014 / -0.025 | 51.2% / 94.7% | $829 / $211 |
| MATIC | INCONCLUSIVE (mixed; H to 2025-10-12) | 0.389 / 0.394 | 38.4% / 88.0% | -0.154 / -0.516 | 38.9% / 86.8% | $853 / $247 |
| ARB, BNB, BONK, JTO, PEPE, PYTH, SUI, WIF | INCONCLUSIVE (fewer than 365 days in D) | see result.json | | | | |

Period H for the eight short-history coins, descriptive only (trend / hold end per $1,000): ARB $1,094 / $115;
BNB $865 / $872; BONK $687 / $265; JTO $837 / $280; PEPE $875 / $236; PYTH $1,082 / $508; SUI $1,661 / $1,408;
WIF $664 / $144.

Fee 0.90% sensitivity: classifications unchanged except INJ, which becomes REJECTED_UNDER_TESTED_CONDITIONS (H trend
Sharpe -0.100 vs hold -0.027).

## What this does and does not show
- CANDIDATE means the rule beat holding OP on Sharpe and drawdown in both periods. It does not mean profit: in H the
  OP trend sleeve lost 32% while holding lost 95.5%. Same caveat as E10's DOT.
- Across all 12 coins in H, the rule cut drawdowns sharply (holding drawdowns 42-98%), and its ending value beat holding
  for 11 of 12 (BNB is the exception). Only ARB, PYTH and SUI ended H above $1,000 under the rule. This is a risk
  reduction pattern, not a return edge.
- INJ's class depends on the fee level; MATIC's D result is a tie within 0.005 Sharpe.
- Survivorship: the 12 were chosen from today's universe. Coinbase USD candles; EUR conversion costs not modelled;
  0.10% slippage is likely low for the smallest coins.
- Trial accounting: 12 standalone trials (`trial_additions.csv`), fee 0.90% reported only. Coverage rows updated in
  `research/symbol_coverage.csv` (12 lines; no other line changed).

## Failure diagnosis (AGENTS.md "Diagnose every failure")
APT (REJECTED by the frozen Sharpe rule): in D (mostly 2023, rising) the rule ended at $1,280 against $2,299 for
holding, so entry timing lagged the rise; in H it lost far less money than holding ($485 against $106) but with a
lower Sharpe (-0.517 against -0.432). Cause class: entry or exit timing under these conditions; the verdict stands as
registered and is not generalised beyond APT, these periods and these costs. The eight INCONCLUSIVE short-history coins are
"insufficient evidence" (design limit stated before the run), not failures of the rule. No new test is proposed from
these results alone.
