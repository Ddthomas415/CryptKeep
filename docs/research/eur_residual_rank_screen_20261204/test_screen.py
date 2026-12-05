from datetime import date
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import screen


class ScreenTests(unittest.TestCase):
    decision = date(2022, 1, 2).toordinal()

    def fixture(self):
        bars = {}
        for i, asset in enumerate(screen.ASSETS, 1):
            px = 100.0
            series = {}
            for offset in range(-58, 9):
                px *= math.exp(i * (offset % 7 + 1) / 1000)
                series[self.decision + offset] = (px, px, 1)
            bars[asset] = series
        return bars

    def test_raw_rank_and_equal_exposure(self):
        record = screen.week(self.fixture(), self.decision)
        self.assertEqual(record["picks"]["raw"], ["UNI", "SOL", "LTC"])
        self.assertEqual(len(record["picks"]["residual"]), 3)
        self.assertEqual(record["entry"], "2022-01-03")
        self.assertEqual(record["exit"], "2022-01-10")

    def test_future_and_fill_prices_do_not_change_rank(self):
        bars = self.fixture()
        before = screen.week(bars, self.decision)
        for series in bars.values():
            series[self.decision + 1] = (1_000, 1_000, 1)
            series[self.decision + 8] = (1_001, 1_001, 1)
        after = screen.week(bars, self.decision)
        self.assertEqual(after["picks"], before["picks"])
        self.assertNotEqual(after["net_by_fee"], before["net_by_fee"])

    def test_residual_ranking_removes_synthetic_common_move(self):
        bars = self.fixture()
        asset = screen.ASSETS[0]
        for offset in range(-26, 1):
            d = self.decision + offset
            px = bars[asset][d][1] * math.exp((offset + 27) / 500)
            bars[asset][d] = (px, px, 1)
        picked = screen.ranks(bars, self.decision)
        self.assertNotIn(asset, picked["raw"])
        self.assertEqual(picked["residual"][0], asset)

    def test_missing_or_zero_volume_drops_both_arms(self):
        bars = self.fixture()
        bars["ADA"][self.decision + 8] = (1, 1, 0)
        del bars["ETH"][self.decision - 58]
        record = screen.week(bars, self.decision)
        self.assertNotIn("net_by_fee", record)
        self.assertEqual(record["missing_or_untraded"], [("ADA", "2022-01-10"), ("ETH", "2021-11-05")])

    def test_identifiable_invalid_bar_appears_in_paired_week_diagnostic(self):
        bars = self.fixture()
        day = self.decision + 1
        del bars["ADA"][day]
        screen.add_bar(bars["ADA"], [(day - screen.EPOCH) * 86400, 98, 104, 97, 102, 5])
        record = screen.week(bars, self.decision)
        self.assertNotIn("net_by_fee", record)
        self.assertEqual(record["invalid_bars"], [("ADA", "2022-01-03")])

    def test_weekly_metrics_reconcile_to_selections(self):
        record = screen.week(self.fixture(), self.decision)
        for fee, arms in record["net_by_fee"].items():
            for arm, observations in arms.items():
                values = list(observations.values())
                metrics = record["summary"][fee][arm]
                self.assertEqual(metrics["count"], 3)
                self.assertAlmostEqual(metrics["mean"], sum(values) / 3)
                self.assertEqual(metrics["worst"], min(values))
                self.assertEqual(metrics["positive_fraction"], sum(x > 0 for x in values) / 3)
                self.assertEqual(sum(x["count"] for x in metrics["by_asset"].values()), 3)
            both = record["summary"][fee]
            self.assertAlmostEqual(both["residual_minus_raw"], both["residual"]["mean"] - both["raw"]["mean"])

    def test_oversized_integer_is_invalid_without_losing_its_date(self):
        bars = self.fixture()
        day = self.decision + 1
        del bars["ADA"][day]
        screen.add_bar(bars["ADA"], [(day - screen.EPOCH) * 86400, 98, 104, 100, 102, 10 ** 1000])
        record = screen.week(bars, self.decision)
        self.assertEqual(record["invalid_bars"], [("ADA", "2022-01-03")])
        self.assertNotIn("net_by_fee", record)

    def test_nonfinite_proceeds_drop_the_paired_week(self):
        bars = self.fixture()
        for series in bars.values():
            series[self.decision + 1] = (1e-300, 1, 1)
            series[self.decision + 8] = (1e300, 1, 1)
        record = screen.week(bars, self.decision)
        self.assertEqual(record["valuation_error"], "Non-finite modeled proceeds")
        self.assertNotIn("net_by_fee", record)

    def test_fee_and_slippage_at_both_sides(self):
        expected = 1_000 * (0.9975 / 1.0025) * (0.995 / 1.005) - 1_000
        self.assertAlmostEqual(screen.net(100, 100, 0.005), expected)
        self.assertLess(screen.net(100, 100, 0.009), expected)

    def test_flat_return_is_scale_invariant_at_float_limit(self):
        upper = sys.float_info.max
        self.assertAlmostEqual(screen.net(upper, upper, 0.005), screen.net(1.0, 1.0, 0.005))
        with self.assertRaisesRegex(ValueError, "Non-finite modeled proceeds"):
            screen.net(upper, 1e-300, 0.005)

    def test_invalid_week_blocks_disposition(self):
        with patch.object(screen, "PERIODS", (("check", "2022-01-02", "2022-01-10"),)):
            result = screen.evaluate({})
        self.assertEqual(result["periods"]["check"]["complete_weeks"], 0)
        self.assertEqual(len(result["periods"]["check"]["weeks"]), 1)
        self.assertEqual(result["disposition"], "INCOMPLETE")

    def test_unrecognized_archive_aborts_before_price_reads(self):
        with TemporaryDirectory() as temporary:
            fixture = Path(temporary)
            (fixture / "SHA256SUMS").write_text("wrong identity")
            with self.assertRaisesRegex(ValueError, "Archive identity changed"):
                screen.load(fixture)


if __name__ == "__main__":
    unittest.main()
