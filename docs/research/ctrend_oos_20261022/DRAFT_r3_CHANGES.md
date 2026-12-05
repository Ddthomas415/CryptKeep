# CTREND-OOS: changes for draft r3 (proposed 2026-12-05; r2 left unchanged)

Status: proposed changes to `PREREGISTRATION_DRAFT.md` (r2, SHA-256 17f37328..., listed in this folder's
SHA256SUMS). r2 is not edited, so its hash stays valid; r3 = r2 plus the changes below, applied when the design is
next reviewed. Author: former research AI. Owner approved writing it (2026-12-05). Not frozen; a run needs code,
tests, an independent review and a separate owner run approval.

## Why
The CTREND reassessment (arXiv 2611.01951, Pang and Wang, read 2026-12-05) lists defects in the original
implementation. The 20-proposal review (`../proposal_review_20261205/REVIEW.md`, corrections section, item 3)
compared each with r2 and found three open points. Its earlier recommendation to shelve the study is withdrawn
(O-235): the reassessment's collapse to 0.05% weekly is a long-short, full-universe (D0) figure; excluding one asset
with price discrepancies gives 2.66% weekly gross; the largest-100 set gives 1.00% gross; no net or long-only figure
is reported. r2 is long-only on Coinbase coins, and INNBCL is not in the Coinbase archive (SHOWN, INVENTORY.csv).

## Change 1: day counting in averages (correction of my own open point; no design change needed)
Re-reading r2: the SMA helper averages "the last L values including the current day" (section 4, line 76), and D1
requires no internal data gap inside the 210-day lookback (line 101-102). So L values are always L consecutive
calendar days, and an average can never silently skip a missing day; a coin with a gap is ineligible. The
reassessment's defect (a 200-day average that ignored missing observations) cannot occur. Add one sentence to D1:
"Because of the no-gap condition, every L-value indicator spans exactly L calendar days." An omitted Coinbase
interval (no trades that day) counts as a gap.

## Change 2: report how coverage moves the portfolio cut (addition to Phase 1 reporting)
The reassessment found that which coins received forecasts shifted quintile thresholds and cap weights. r2 already
fixes eligibility (D8) and the cut (floor(N/5) of the eligible set). Add to section 8 reporting, descriptive only:
per test week, the number of D1-eligible coins removed by D8, their share of eligible market cap, and the top
holding's weight in the uncapped value-weighted top quintile (section 4 item 6). No verdict change.

## Change 3: redenomination screen (addition to Phase 0)
The reassessment found quotation-unit changes producing spurious price gains. r2's identity map handles ticker
migrations (valid-from and valid-to dates), not unit changes inside one product. Add the XSECT-CHAR-1 screen
(`../xsect_char_1_20261205/PREREGISTRATION_DRAFT.md` section 7): flag any day where the close changes by more than a
factor of 10 and base volume moves the opposite way by more than a factor of 5; adjudicate each flagged product-day as
a unit change or a genuine move before any return or indicator is computed; split unit changes into two series.

## Unchanged
Question, universe, timing, recipe, costs, benchmarks, data gate thresholds and decision rules of r2.
