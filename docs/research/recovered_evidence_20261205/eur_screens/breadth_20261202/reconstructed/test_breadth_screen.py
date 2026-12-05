from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import breadth_screen as s


MONDAY = date(2022, 1, 3)
SATURDAY = MONDAY - 2 * s.DAY
BASES = tuple("ABCDEF")


def book(returns=(0.2, 0.2, 0.1, -0.1, -0.1, -0.1)):
    result = {}
    for base, rr in zip(BASES, returns):
        series = {SATURDAY - i * s.DAY: (100, 100, 2000) for i in range(29)}
        series[SATURDAY] = (100, 100 * (1 + rr), 2000)
        series[MONDAY] = (200, 9000, 2000)
        series[MONDAY + 7 * s.DAY] = (220, 1, 2000)
        result[base + "-EUR"] = series
    return result


class ScreenTests(unittest.TestCase):
    def test_candle_open_column_and_sanity(self):
        day, values = s.parse_row([1641168000, 90, 125, 117, 110, 1])
        self.assertEqual(day, MONDAY)
        self.assertEqual(values, (117, 110, 1))
        for bad in ([1641168001, 90, 125, 117, 110, 1],
                    [1641168000, 90, 125, 89, 110, 1],
                    [1641168000, 90, 125, 117, float("nan"), 1]):
            with self.assertRaises(ValueError):
                s.parse_row(bad)

    def test_no_future_signal_tie_break_and_exactly_half_cash(self):
        row = s.episode(BASES, book(), MONDAY)
        self.assertEqual(row["selected"], "A-EUR")
        self.assertEqual(row["positive_count"], 3)
        self.assertFalse(row["filter_takes"])
        self.assertEqual(row["signal_last_candle"], "2022-01-01")
        self.assertEqual((row["entry_raw_open"], row["exit_raw_open"]), (200, 220))
        self.assertAlmostEqual(row["scenarios"]["gross_reference"]["pnl_eur"], 100)
        self.assertTrue(s.episode(BASES, book((0.2, 0.2, 0.1, 0.1, -0.1, -0.1)), MONDAY)["filter_takes"])

    def test_all_universe_gaps_are_explicit(self):
        books = book()
        del books["A-EUR"][SATURDAY - 5 * s.DAY]
        books["B-EUR"][SATURDAY - 4 * s.DAY] = (100, 100, 0)
        books["C-EUR"] = {d: (op, cl, 1) for d,(op, cl, _) in books["C-EUR"].items()}
        row = s.episode((*BASES, "NOTHERE"), books, MONDAY)
        self.assertEqual(row["eligibility"]["A"], "MISSING_HISTORY")
        self.assertEqual(row["eligibility"]["B"], "ZERO_VOLUME_HISTORY")
        self.assertEqual(row["eligibility"]["C"], "BELOW_TURNOVER_FLOOR")
        self.assertEqual(row["eligibility"]["NOTHERE"], "NO_ARCHIVED_EUR_PRODUCT")
        self.assertEqual(row["status"], "CASH_NO_SIGNAL")

    def test_entry_and_exit_are_not_carried_forward(self):
        books = book()
        key = "A-EUR"
        del books[key][MONDAY]
        self.assertEqual(s.episode(BASES, books, MONDAY)["status"], "ENTRY_UNKNOWN")
        books[key][MONDAY] = (200, 210, 0)
        self.assertEqual(s.episode(BASES, books, MONDAY)["status"], "CASH_NO_TRADE_AT_ENTRY")
        books[key][MONDAY] = (200, 210, 2000)
        books[key][MONDAY + 7 * s.DAY] = (200, 200, 0)
        row = s.episode(BASES, books, MONDAY)
        self.assertEqual(row["status"], "EXIT_UNKNOWN")
        self.assertEqual(s.summary([row])["gate"], "INCOMPLETE")

    def test_cost_cash_and_totals(self):
        for fee in s.FEES.values():
            v = s.model_cash(100, 100, fee, s.ADVERSE)
            self.assertAlmostEqual(v["pnl_eur"], -v["fee_eur"] - v["adverse_eur"])
            self.assertLess(v["pnl_eur"], 0)
            expected = s.CAPITAL * (1 - fee) * (1 - s.ADVERSE) / ((1 + fee) * (1 + s.ADVERSE))
            self.assertAlmostEqual(v["pnl_eur"] + s.CAPITAL, expected)

    def test_advance_requires_enough_pairs_net_positive_and_incremental_gain(self):
        kept = s.episode(BASES, book((0.2, 0.2, 0.1, 0.1, -0.1, -0.1)), MONDAY)
        losers = book()
        losers["A-EUR"][MONDAY + 7 * s.DAY] = (190, 190, 2000)
        skipped = s.episode(BASES, losers, MONDAY)
        rows = [kept] * 20 + [skipped] * 10
        self.assertEqual(s.summary(rows)["gate"], "MEETS_DESCRIPTIVE_ADVANCEMENT_RULE")
        self.assertEqual(s.summary(rows[:-1])["gate"], "INCOMPLETE")
        equivalent_gain = dict(kept, filter_takes=False)
        self.assertEqual(s.summary([kept] * 20 + [equivalent_gain] * 10)["gate"], "DO_NOT_ADVANCE")
        self.assertEqual(s.summary([dict(skipped, filter_takes=True)] * 20 + [skipped] * 10)["gate"], "DO_NOT_ADVANCE")
        self.assertEqual(s.summary(rows + [{"status": "EXIT_UNKNOWN"}])["gate"], "INCOMPLETE")

    def test_fixed_calendar_never_exceeds_archive_end(self):
        result = s.run(BASES, {})
        self.assertEqual(result["weeks"][0]["entry_day"], "2022-01-03")
        self.assertEqual(result["weeks"][-1]["exit_day"], "2026-11-30")
        self.assertEqual(len(result["weeks"]), 256)
        self.assertEqual(result["status"], "INCOMPLETE")

    def test_archive_hash_mismatch_stops_before_reading_prices(self):
        with TemporaryDirectory() as directory:
            (Path(directory) / "SHA256SUMS").write_text("tampered\n")
            with self.assertRaisesRegex(ValueError, "frozen manifest"):
                s.archive(Path(directory))


if __name__ == "__main__":
    unittest.main()
