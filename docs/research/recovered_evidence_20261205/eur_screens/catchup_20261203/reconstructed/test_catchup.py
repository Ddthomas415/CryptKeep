from datetime import date
from decimal import Decimal
from fractions import Fraction
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

import catchup as c


MONDAY = date(2022, 1, 3)
SATURDAY = MONDAY - 2*c.DAY
BASES = tuple("ABCDEFG")
RETURNS = (12, 9, 6, -8, -5, -5, 2)


def fixture():
    out = {}
    for i, (base, move) in enumerate(zip(BASES, RETURNS)):
        volume = 5000 - i * 300
        bar = {SATURDAY - n*c.DAY: (100, 100, volume) for n in range(29)}
        bar[SATURDAY] = (100, 100 + move, volume)
        bar[MONDAY] = (200, 5000, 0 if base == "B" else volume)
        bar[MONDAY + c.HOLD] = (220 if base in "DE" else 190, 5000, volume)
        out[base+"-EUR"] = bar
    return out


class CatchupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.calendar = c.load_calendar()

    def test_point_in_time_ranks_same_follower_universe_and_tie(self):
        data = c.event(BASES, fixture(), MONDAY)
        self.assertEqual(data["leaders"], ["A", "B", "C"])
        self.assertEqual(data["followers"], ["D", "E", "F", "G"])
        self.assertEqual(data["picked"], ["D", "E"])
        self.assertEqual(data["leader_return_7d"], Fraction(9, 100))
        self.assertEqual(data["follower_return_7d"], Fraction(-4, 100))
        self.assertEqual(data["sides"]["laggards"]["D"]["entry_open"], "200")
        self.assertEqual(data["sides"]["laggards"]["D"]["exit_open"], "220")
        self.assertEqual(data["sides"]["laggards"]["D"]["pnl_eur"]["gross"], 50)
        self.assertEqual(data["sides"]["follower_basket"]["D"]["pnl_eur"]["gross"], 25)

    def test_no_trigger_if_followers_are_up_and_no_pair_substitution(self):
        books = fixture()
        for base in "DEFG":
            books[base+"-EUR"][SATURDAY] = (100, 105, 2000)
        data = c.event((*BASES, "NONE"), books, MONDAY)
        self.assertEqual(data["status"], "CASH_NO_TRIGGER")
        self.assertEqual(data["eligibility"]["NONE"], "NO_ARCHIVED_EUR_PRODUCT")
        self.assertNotIn("sides", data)
        del books["E-EUR"]
        del books["F-EUR"]
        self.assertEqual(c.event(BASES, books, MONDAY)["status"],
                         "CASH_INSUFFICIENT_ELIGIBILITY")

    def test_eligibility_compares_exact_turnover_at_floor(self):
        below = Decimal("99999.999999999999999999999999")
        books = {base+"-EUR": {SATURDAY-i*c.DAY: (100, value, 1) for i in range(29)}
                 for base, value in (("A", below), ("B", Decimal("100000")))}
        self.assertEqual(self.calendar.universe(("A",), books, SATURDAY)["A"], "ELIGIBLE")
        status, stats = c.eligibility_and_stats(("A", "B"), books, SATURDAY)
        self.assertEqual(status, {"A": "BELOW_TURNOVER_FLOOR", "B": "ELIGIBLE"})
        self.assertEqual(stats["B"]["median_turnover_eur"], 100000)

    def test_bad_entry_or_exit_different_from_known_untraded_entry(self):
        for offset, leg_status in ((0, "ENTRY_UNKNOWN"), (14, "EXIT_UNKNOWN")):
            books = fixture()
            del books["D-EUR"][MONDAY + offset*c.DAY]
            data = c.event(BASES, books, MONDAY)
            self.assertEqual(data["status"], "TRIGGER_UNRESOLVED")
            self.assertEqual(data["sides"]["laggards"]["D"]["status"], leg_status)
        books = fixture()
        books["D-EUR"][MONDAY] = (200, 200, 0)
        data = c.event(BASES, books, MONDAY)
        self.assertEqual(data["sides"]["laggards"]["D"]["status"], "CASH_NO_TRADE_AT_ENTRY")
        self.assertEqual(data["status"], "TRIGGER_VALUED")

    def test_fee_exact_break_even(self):
        fee, slip = (Fraction(x) for x in c.COSTS["stress"])
        ratio = (1 + fee) * (1 + slip) / ((1 - fee) * (1 - slip))
        prices = {MONDAY: (ratio.denominator, 1, 1), MONDAY + c.HOLD: (ratio.numerator, 1, 1)}
        self.assertEqual(c.leg(prices, MONDAY, Fraction(500))["pnl_eur"]["stress"], 0)
        raw_decimals = self.calendar.load_base().json.loads("[100.0000000000000001,100]")
        prices = {MONDAY: (raw_decimals[1], 1, 1), MONDAY + c.HOLD: (raw_decimals[0], 1, 1)}
        self.assertEqual(c.leg(prices, MONDAY, Fraction(500))["pnl_eur"]["gross"], Fraction(5, 10**16))

    def test_sparse_unknown_relative_and_absolute_rules(self):
        good = c.event(BASES, fixture(), MONDAY)
        repeat = [good] * c.MIN_INVESTED_EVENTS
        self.assertEqual(c.summarize(repeat)["period_status"], "MEETS_DESCRIPTIVE_RULE")
        self.assertEqual(c.summarize(repeat[:-1])["period_status"], "INCOMPLETE")
        self.assertEqual(c.summarize(repeat+[{"status": "TRIGGER_UNRESOLVED"}])["period_status"], "INCOMPLETE")
        for selected, other in ((Decimal("201"), Decimal("190")), (230, 250)):
            books = fixture()
            for base in "DEFG":
                books[base+"-EUR"][MONDAY+c.HOLD] = (selected if base in "DE" else other, 1, 1000)
            bad = c.event(BASES, books, MONDAY)
            self.assertEqual(c.summarize([bad]*c.MIN_INVESTED_EVENTS)["period_status"], "DO_NOT_ADVANCE")

    def test_fixed_nonoverlapping_calendar_and_periods(self):
        data = c.evaluate(BASES, {})
        self.assertEqual(data["episodes"][0]["entry_day"], "2022-01-03")
        self.assertEqual(data["episodes"][-1]["exit_day"], "2026-11-30")
        for earlier, later in zip(data["episodes"], data["episodes"][1:]):
            self.assertEqual(earlier["exit_day"], later["entry_day"])
        self.assertEqual([x["scheduled_windows"] for x in data["periods"].values()], [52, 76])
        self.assertEqual(data["status"], "INCOMPLETE")

    def test_malformed_archive_records_invalid_and_cannot_be_rerun(self):
        mock_archive = Mock(side_effect=ValueError("fixture invalid"))
        helper = SimpleNamespace(archive=mock_archive, MANIFEST="fixture")
        calendar = SimpleNamespace(load_base=lambda: helper, BASE_HASH="fixture")
        with TemporaryDirectory() as d:
            path = Path(d)
            self.assertEqual(c.run_once(path, path, "fixture", calendar), "INVALID_ARCHIVE")
            self.assertEqual(json.loads((path/"result.json").read_text())["status"], "INVALID_ARCHIVE")
            with self.assertRaises(FileExistsError):
                c.run_once(path, path, "fixture", calendar)
            mock_archive.assert_called_once()


if __name__ == "__main__":
    unittest.main()
