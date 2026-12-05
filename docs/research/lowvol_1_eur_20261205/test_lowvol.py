from collections import Counter
from datetime import date
import json
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import lowvol


def bars_for(start, end, varying=True):
    return {asset: {d: (100., 100. * math.exp((d % 2) * i / 200) if varying else 100., 1.)
                    for d in range(start, end + 1)} for i, asset in enumerate(lowvol.ASSETS)}


class LowVolTests(unittest.TestCase):
    decision, entry, exit_, block = next(lowvol.calendar())

    def fixture(self, varying=True):
        return bars_for(self.decision - 90, self.exit_, varying)

    def test_calendar_coverage_and_lag(self):
        windows = list(lowvol.calendar())
        self.assertEqual(Counter(w[3] for w in windows), {"2022-23": 22, "2024-26": 34})
        self.assertEqual(date.fromordinal(windows[0][0]).isoformat(), "2022-02-28")
        self.assertEqual(date.fromordinal(windows[0][1]).isoformat(), "2022-03-02")
        self.assertEqual(date.fromordinal(windows[-1][2]).isoformat(), "2026-11-02")
        self.assertTrue(all(e - d == 2 for d, e, _, _ in windows))
        self.assertTrue(all(a[2] == b[1] for a, b in zip(windows, windows[1:])))

    def test_bottom_four_and_ties(self):
        picks, scores, _ = lowvol.ranks(self.fixture(), self.decision)
        self.assertEqual(picks, list(lowvol.ASSETS[:4]))
        self.assertEqual(scores["ADA"], 0)
        tied, scores, _ = lowvol.ranks(self.fixture(varying=False), self.decision)
        self.assertEqual(tied, list(lowvol.ASSETS[:4]))
        self.assertEqual(set(scores.values()), {0})

    def test_future_open_and_volume_do_not_change_rank(self):
        bars = self.fixture()
        original = lowvol.episode(bars, self.decision, self.entry, self.exit_, self.block)
        bars["ADA"][self.entry] = (50., 75., 10000.)
        bars["ADA"][self.exit_] = (200., 225., 9000.)
        changed = lowvol.episode(bars, self.decision, self.entry, self.exit_, self.block)
        for key in ("picks", "scores", "daily_turnover_proxy_eur"):
            self.assertEqual(original[key], changed[key])
        self.assertNotEqual(original["fees"], changed["fees"])

    def test_cost_capital_turnover_ledger(self):
        result = lowvol.episode(self.fixture(varying=False), self.decision, self.entry, self.exit_, self.block)
        for name, fee in lowvol.FEES.items():
            rails = result["fees"][name]
            s = lowvol.SLIPPAGE
            oracle = 1000 * ((1 - s) * (1 - fee) / ((1 + s) * (1 + fee)) - 1)
            for arm, count in (("selection", 4), ("control", 12)):
                row = rails[arm]
                self.assertEqual(len(row["legs"]), count)
                self.assertAlmostEqual(row["bought_eur"] * (1 + fee), 1000)
                self.assertAlmostEqual(row["net_eur"], oracle)
                self.assertEqual(row["gross_eur"], 0)
                self.assertAlmostEqual(row["cost_drag_eur"], -oracle)
                self.assertAlmostEqual(row["fee_eur"], fee * (row["bought_eur"] + row["sold_eur"]))
                self.assertAlmostEqual(row["round_trip_turnover"], (row["bought_eur"] + row["sold_eur"]) / 1000)
            # Thin capacity is disclosed, not used to discard a pick.
            self.assertTrue(rails["selection"]["legs"]["ADA"]["above_daily_turnover_proxy"])

    def test_mark_drawdown_and_worst_terminal_can_disagree(self):
        self.assertAlmostEqual(lowvol.drawdown([970, 940]), .06)
        self.assertAlmostEqual(lowvol.drawdown([1100, 880, 980]), .20)
        summary = self.summary(2, 4, 2, 3)
        s = summary["pooled"]["primary"]
        s["selection"].update(worst_drawdown=.06, worst_net_eur=-60)
        s["control"].update(worst_drawdown=.20, worst_net_eur=-20)
        answer = lowvol.verdict(summary)
        self.assertTrue(answer["risk_reduction"])
        self.assertTrue(answer["downside_disagreement"])

    def test_tied_downside_does_not_favor_an_arm(self):
        summary = self.summary(2, 4, 2, 3)
        primary = summary["pooled"]["primary"]
        primary["selection"]["worst_drawdown"] = .06
        primary["control"]["worst_drawdown"] = .20
        self.assertTrue(lowvol.verdict(summary)["risk_reduction"])
        self.assertFalse(lowvol.verdict(summary)["downside_disagreement"])

        primary["selection"].update(worst_drawdown=.20, worst_net_eur=-60)
        self.assertFalse(lowvol.verdict(summary)["risk_reduction"])
        self.assertFalse(lowvol.verdict(summary)["downside_disagreement"])

    def test_identical_returns_are_exactly_tied_even_on_different_price_levels(self):
        bars = {asset: {d: (float(i) * (2 if d == self.exit_ else 1), float(i), 1.)
                        for d in range(self.decision - 90, self.exit_ + 1)}
                for i, asset in enumerate(lowvol.ASSETS, 1)}
        episode = lowvol.episode(bars, self.decision, self.entry, self.exit_, self.block)
        for fee in lowvol.FEES:
            row = lowvol.summarize([episode], fee)
            self.assertGreater(row["selection"]["mean_net_eur"], 0)
            self.assertEqual(row["mean_paired_net_eur"], 0)
            self.assertEqual(row["selection"]["worst_drawdown"], row["control"]["worst_drawdown"])

    def test_bad_required_rows_prevent_a_paired_result(self):
        bars = self.fixture()
        del bars["ADA"][self.decision - 90]
        bars["AVAX"][self.entry + 1] = None
        bars["UNI"][self.exit_] = (100., 100., 0.)
        record = lowvol.episode(bars, self.decision, self.entry, self.exit_, self.block)
        self.assertNotIn("fees", record)
        self.assertEqual([(r["asset"], r["reason"]) for r in record["bar_errors"]],
                         [("ADA", "missing"), ("AVAX", "invalid"), ("UNI", "zero_volume")])
        self.assertEqual(record["bar_errors"][2]["date"], "2022-04-02")

    def test_reconciliation_and_missing_episode(self):
        windows = list(lowvol.calendar())
        bars = bars_for(windows[0][0] - 90, windows[-1][2], varying=False)
        got = lowvol.evaluate(bars)
        self.assertEqual((got["episode_count"], got["complete_episodes"]), (56, 56))
        self.assertEqual(got["disposition"], "DO_NOT_ADVANCE")
        primary = got["summary"]["pooled"]["primary"]
        self.assertAlmostEqual(primary["mean_paired_net_eur"], 0)
        picked = primary["selection"]["by_asset"]
        self.assertEqual(sum(row["count"] for row in picked.values()), 56 * 4)
        self.assertAlmostEqual(sum(row["sum_net_eur"] for row in picked.values()),
                               56 * primary["selection"]["mean_net_eur"])
        del bars["ADA"][windows[-1][2]]
        incomplete = lowvol.evaluate(bars)
        self.assertEqual((incomplete["disposition"], incomplete["complete_episodes"]), ("INCOMPLETE", 55))
        self.assertIsNone(incomplete["summary"]["pooled"]["primary"])

    @staticmethod
    def summary(pooled, spread, first, second):
        return {tag: {"primary": {"mean_paired_net_eur": diff,
                                 "selection": {"mean_net_eur": pooled, "worst_drawdown": .1,
                                               "worst_net_eur": -30},
                                 "control": {"worst_drawdown": .1, "worst_net_eur": -30},
                                 "positive_paired_fraction": 2/3}}
                for tag, diff in (("pooled", spread), ("2022-23", first), ("2024-26", second))}

    def test_return_gate_uses_paired_means_not_win_rate(self):
        for pooled, spread, first, second in ((0, 1, 1, 1), (1, 0, 1, 1), (1, 1, -1, 1), (1, 1, 1, 0)):
            self.assertEqual(lowvol.verdict(self.summary(pooled, spread, first, second))["disposition"],
                             "DO_NOT_ADVANCE")
        self.assertEqual(lowvol.verdict(self.summary(1, 1, 1, 1))["disposition"], "FRESH_VALIDATION_CANDIDATE")

    def test_pinned_archive_mismatch_refused_before_loading(self):
        with TemporaryDirectory() as d, patch("lowvol.runpy.run_path") as reader:
            archive = Path(d)
            (archive / "SHA256SUMS").write_text("unrelated\n")
            with self.assertRaisesRegex(ValueError, "manifest changed"):
                lowvol.load_archive(archive)
            reader.assert_not_called()

    def test_output_is_exclusive_and_reserved_before_archive_load(self):
        with TemporaryDirectory() as d:
            output = Path(d) / "result.json"

            def refuse(_):
                self.assertTrue(output.is_file())
                self.assertEqual(output.stat().st_size, 0)
                raise ValueError("fixture refusal")

            with patch("lowvol.load_archive", side_effect=refuse) as loader:
                self.assertEqual(lowvol.run(Path(d), output), "INCOMPLETE")
                self.assertEqual(json.loads(output.read_text())["error"], "fixture refusal")
                with self.assertRaises(FileExistsError):
                    lowvol.run(Path(d), output)
                self.assertEqual(loader.call_count, 1)


if __name__ == "__main__":
    unittest.main()
