from datetime import date
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

import calendar_screen as s


MON = date(2022, 1, 3)
SAT = MON - 2 * s.DAY
BASES = tuple("ABCDEF")


def market():
    series = {SAT - i * s.DAY: (100, 100, 2000) for i in range(29)}
    for off, price in enumerate((100, 104, 200, 202)):
        series[MON + off * s.DAY] = (price, 5000 if off == 0 else price, 1000)
    return {base + "-EUR": series.copy() for base in BASES}


class CalendarTests(unittest.TestCase):
    def setUp(self):
        self.model = s.load_base().model_cash

    def test_matched_assets_allocation_and_intended_opens(self):
        fixture = market()
        fixture["F-EUR"][MON] = (999, 999, 0)
        row = s.episode(BASES, fixture, MON, self.model)
        self.assertEqual(row["eligibility_cutoff_candle"], "2022-01-01")
        self.assertAlmostEqual(row["allocated_per_asset_eur"] * len(row["trades"]), 1000)
        self.assertEqual(row["eligibility"]["F"], "ELIGIBLE")
        self.assertEqual(row["trades"]["F"]["monday"]["status"], "CASH_NO_TRADE_AT_ENTRY")
        chosen = row["trades"]["A"]
        self.assertEqual([(v["entry_open"], v["exit_open"]) for v in chosen.values()], [("100", "104"), ("200", "202")])
        self.assertAlmostEqual(chosen["monday"]["economics"]["gross"]["pnl_eur"], 40 / 6)

    def test_universe_boundaries_and_floor(self):
        fixture = market()
        del fixture["B-EUR"][SAT - 28 * s.DAY]
        fixture["C-EUR"][SAT] = (100, 100, 0)
        for i in range(28):
            fixture["D-EUR"][SAT - i * s.DAY] = (100, 100, 999)
            fixture["E-EUR"][SAT - i * s.DAY] = (100, 100, 1000)
        data = s.episode((*BASES, "Z"), fixture, MON, self.model)
        self.assertEqual(data["eligibility"], dict(zip((*BASES, "Z"), (
            "ELIGIBLE", "MISSING_HISTORY", "ZERO_VOLUME_HISTORY", "BELOW_TURNOVER_FLOOR",
            "ELIGIBLE", "ELIGIBLE", "NO_ARCHIVED_EUR_PRODUCT"))))
        self.assertEqual(data["trades"], {})

    def test_missing_entry_or_exit_never_resolves_pair(self):
        for offset, reason in ((0, "ENTRY_UNKNOWN"), (1, "EXIT_UNKNOWN"), (3, "EXIT_UNKNOWN")):
            with self.subTest(offset=offset):
                fixture = market()
                del fixture["A-EUR"][MON + offset * s.DAY]
                row = s.episode(BASES, fixture, MON, self.model)
                self.assertEqual(row["trades"]["A"]["wednesday" if offset == 3 else "monday"]["status"], reason)
                stats = s.metrics([row])
                self.assertEqual(stats["unresolved_asset_pairs"], 1)
                self.assertEqual(stats["resolved_asset_pairs"], 5)
                self.assertEqual(stats["gate"], "INCOMPLETE")

    def test_costs_reconcile_at_flat_price_and_fractional_budget(self):
        fixture = market()
        for book in fixture.values():
            book[MON + s.DAY] = (100, 100, 1000)
        row = s.episode(BASES, fixture, MON, self.model)
        for case in ("base", "stress"):
            econ = s.metrics([row])["paired_totals"][case]["monday"]
            self.assertAlmostEqual(econ["pnl_eur"], -econ["fee_eur"] - econ["adverse_eur"])
            self.assertLess(econ["pnl_eur"], 0)

    def test_positive_relative_and_positive_absolute_are_required(self):
        fixture = market()
        advance = s.metrics([s.episode(BASES, fixture, MON, self.model)])
        self.assertEqual(advance["gate"], "MEETS_DESCRIPTIVE_RULE")
        self.assertAlmostEqual(advance["stress_delta_without_max_week_eur"], 0)
        for book in fixture.values():
            book[MON + s.DAY] = (101, 101, 1000)
            book[MON + 3 * s.DAY] = (198, 198, 1000)
        outcome = s.metrics([s.episode(BASES, fixture, MON, self.model)])
        self.assertGreater(outcome["paired_totals"]["stress"]["monday_minus_wednesday_eur"], 0)
        self.assertEqual(outcome["gate"], "DO_NOT_ADVANCE")

    def test_calendar_boundaries_and_both_eras(self):
        result = s.evaluate(BASES, {}, self.model)
        self.assertEqual(result["weeks"][0]["week_monday"], "2022-01-03")
        self.assertEqual(result["weeks"][-1]["week_monday"], "2026-11-23")
        self.assertEqual([era["weeks"] for era in result["periods"].values()], [104, 152])
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_changed_dependency_stops_before_importing_it(self):
        with patch.object(s, "BASE_HASH", "different"):
            with self.assertRaisesRegex(ValueError, "differs from reviewed source"):
                s.load_base()

    def test_exact_tie_and_exact_break_even_do_not_advance(self):
        fixture = market()
        for i, book in enumerate(fixture.values(), start=1):
            mon_entry, wed_entry = 25 * (i + 1), 25 * (i + 4)
            for offset, price in enumerate((mon_entry, mon_entry * 26 // 25, wed_entry, wed_entry * 26 // 25)):
                book[MON + offset * s.DAY] = (price, price, 1000)
        stats = s.metrics([s.episode(BASES, fixture, MON, self.model)])
        self.assertEqual(stats["paired_totals"]["stress"]["monday_minus_wednesday_eur"], 0)
        self.assertEqual(stats["gate"], "DO_NOT_ADVANCE")
        fee, adverse = (Fraction(str(v)) for v in s.SCENARIOS["stress"])
        breakeven = (1 + adverse) * (1 + fee) / ((1 - adverse) * (1 - fee))
        for book in fixture.values():
            book[MON] = (breakeven.denominator, 1, 1000)
            book[MON + s.DAY] = (breakeven.numerator, 1, 1000)
            book[MON + 2 * s.DAY] = (1, 1, 1000)
            book[MON + 3 * s.DAY] = (1, 1, 1000)
        stats = s.metrics([s.episode(BASES, fixture, MON, self.model)])
        self.assertEqual(stats["paired_totals"]["stress"]["monday"]["pnl_eur"], 0)
        self.assertEqual(stats["gate"], "DO_NOT_ADVANCE")

    def test_invalid_archive_has_receipt_and_is_not_retried(self):
        helper = SimpleNamespace(archive=Mock(side_effect=ValueError("invalid candle")), MANIFEST="fixture")
        with TemporaryDirectory() as d:
            directory = Path(d)
            self.assertEqual(s.run_once(directory, directory, "fixture", helper), "INVALID_ARCHIVE")
            self.assertEqual(json.loads((directory / "result.json").read_text())["status"], "INVALID_ARCHIVE")
            with self.assertRaises(FileExistsError):
                s.run_once(directory, directory, "fixture", helper)
            helper.archive.assert_called_once()

    def test_existing_symlink_cannot_redirect_result(self):
        helper = SimpleNamespace(archive=Mock(), MANIFEST="fixture")
        with TemporaryDirectory() as d:
            directory = Path(d)
            missing = directory / "do_not_create"
            (directory / "result.json").symlink_to(missing)
            with self.assertRaises(FileExistsError):
                s.run_once(directory, directory, "fixture", helper)
            self.assertFalse(missing.exists())
            helper.archive.assert_not_called()

    def test_archive_price_decoder_does_not_merge_distinct_decimals(self):
        helper = s.load_base()
        high = helper.json.loads("[1641168000, 90, 110, 100.0000000000000001, 100, 3000]")
        low = helper.json.loads("[1641168000, 90, 110, 100.0000000000000000, 100, 3000]")
        self.assertEqual(float(high[3]), float(low[3]))  # The original parser loses the difference.
        self.assertEqual(helper.parse_row(high)[1][0] - helper.parse_row(low)[1][0], Decimal("0.0000000000000001"))

    def test_run_directory_cannot_be_a_symlink(self):
        helper = SimpleNamespace(archive=Mock(), MANIFEST="fixture")
        with TemporaryDirectory() as d:
            parent = Path(d)
            other = parent / "other"
            other.mkdir()
            alias = parent / "run"
            alias.symlink_to(other, target_is_directory=True)
            with self.assertRaises(OSError):
                s.run_once(alias, parent, "fixture", helper)
            self.assertFalse((other / "result.json").exists())
            helper.archive.assert_not_called()


if __name__ == "__main__":
    unittest.main()
