"""Offline tests for e1_eval.py (validation rules, deterministic replay, cost arithmetic, fills, bootstrap, verdicts).
Data comes from e1_collector.py run against the simulated venue in test_e1_collector.py. No market requests."""
import datetime as dt
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e1_eval as E  # noqa: E402
import test_e1_collector as TC  # noqa: E402

NS = E.NS
DAYS = ["2026-12-10", "2026-12-11", "2026-12-12"]


def rewrite_receipt(root, day, product, label, fn_receipt=None, fn_body=None):
    d = os.path.join(root, day, product)
    for n in sorted(os.listdir(d)):
        if n.endswith("_%s.json" % label):
            path = os.path.join(d, n)
            with open(path) as fh:
                rec = json.load(fh)
            if fn_body:
                bpath = os.path.join(d, rec["body_file"])
                with open(bpath, "rb") as fh:
                    body = fn_body(fh.read())
                with open(bpath, "wb") as fh:
                    fh.write(body)
                rec["sha256"], rec["bytes"] = hashlib.sha256(body).hexdigest(), len(body)
            if fn_receipt:
                fn_receipt(rec)
            with open(path, "w") as fh:
                json.dump(rec, fh)
            return
    raise AssertionError("label not found: " + label)


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.master = tempfile.mkdtemp()
        for day in DAYS:
            TC.collect(cls.master, day)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.master)

    def setUp(self):
        self.root = tempfile.mkdtemp()
        os.rmdir(self.root)
        shutil.copytree(self.master, self.root)

    def tearDown(self):
        shutil.rmtree(self.root)


class ValidateTests(Base):
    def test_three_clean_days_pass(self):
        rep = E.validate(self.root, DAYS)
        self.assertEqual(rep["validation"], "PASS")
        for d in rep["days"]:
            self.assertTrue(d["replay_identical"])
            for p in d["products"]:
                self.assertTrue(p["fields_present"], p)
                self.assertTrue(p["coverage_complete"], p)
                self.assertEqual(p["would_exclude_for"], [])

    def test_replay_hash_stable_across_runs(self):
        a = E.validate(self.root, DAYS)["days"][0]["normalized_sha256"]
        b = E.validate(self.root, DAYS)["days"][0]["normalized_sha256"]
        self.assertEqual(a, b)

    def test_validate_computes_no_costs(self):
        rep = E.validate(self.root, DAYS)
        rep.pop("note")
        rep = json.dumps(rep)
        for word in ("cost", "maker_", "taker_", "D_strict", "fill"):
            self.assertNotIn(word, rep)

    def test_two_days_incomplete_and_gap_day_not_consecutive(self):
        self.assertEqual(E.validate(self.root, DAYS[:2])["validation"], "INCOMPLETE")
        self.assertEqual(E.validate(self.root, [DAYS[0], DAYS[1], "2026-12-14"])["validation"], "FAIL")  # no data

    def test_missing_source_time_fails_validation(self):
        def drop(body):
            b = json.loads(body)
            del b["pricebook"]["time"]
            return json.dumps(b).encode()
        rewrite_receipt(self.root, DAYS[1], "ETH-EUR", "book_A", fn_body=drop)
        rep = E.validate(self.root, DAYS)
        self.assertEqual(rep["validation"], "FAIL")
        prod = [p for p in rep["days"][1]["products"] if p["product"] == "ETH-EUR"][0]
        self.assertIn("book_A:source_time", prod["fields_missing"])

    def test_unknown_clock_status_fails_validation(self):
        path = os.path.join(self.root, DAYS[0], "BTC-USD", "clock_T1.json")
        with open(path, "w") as fh:
            json.dump({"kernel": {"synchronized": "UNKNOWN"}}, fh)
        rep = E.validate(self.root, DAYS)
        self.assertEqual(rep["validation"], "FAIL")

    def test_d6_not_synchronized_fails_validation(self):
        path = os.path.join(self.root, DAYS[1], "ETH-EUR", "clock_T0.json")
        with open(path, "w") as fh:
            json.dump({"kernel": {"synchronized": False}}, fh)
        rep = E.validate(self.root, DAYS)
        self.assertEqual(rep["validation"], "FAIL")
        prod = [x for x in rep["days"][1]["products"] if x["product"] == "ETH-EUR"][0]
        self.assertTrue(prod["fields_present"])
        self.assertFalse(prod["would_qualify"])
        self.assertFalse(rep["days"][1]["day_pass"])
        self.assertTrue(rep["days"][0]["day_pass"] and rep["days"][2]["day_pass"])

    def test_d6_stale_arrival_book_fails_validation(self):
        def stale(body):
            b = json.loads(body)
            b["pricebook"]["time"] = TC.iso(E.parse_time_ns(b["pricebook"]["time"]) - 10 * NS)
            return json.dumps(b).encode()
        rewrite_receipt(self.root, DAYS[0], "BTC-USD", "book_A", fn_body=stale)
        rep = E.validate(self.root, DAYS)
        self.assertEqual(rep["validation"], "FAIL")
        prod = [x for x in rep["days"][0]["products"] if x["product"] == "BTC-USD"][0]
        self.assertIn("book_A:SOURCE_TIME_WINDOW", prod["would_exclude_for"])

    def test_d6_flag_or_rules_failure_fails_validation(self):
        def bad(body):
            b = json.loads(body)
            b["limit_only"] = True
            del b["base_increment"]
            return json.dumps(b).encode()
        rewrite_receipt(self.root, DAYS[2], "ETH-USD", "meta_T0_a1", fn_body=bad)
        self.assertEqual(E.validate(self.root, DAYS)["validation"], "FAIL")

    def test_not_synchronized_is_present_but_excludes(self):
        path = os.path.join(self.root, DAYS[0], "BTC-USD", "clock_T0.json")
        with open(path, "w") as fh:
            json.dump({"kernel": {"synchronized": False}}, fh)
        res = E.evaluate_product_day(self.root, DAYS[0], "BTC-USD")
        self.assertTrue(res["fields_present"])
        self.assertIn("clock_T0:NOT_SYNCHRONIZED", res["excluded"])

    def _validation_day_fails(self, product, label, fn_body=None, fn_receipt=None):
        rewrite_receipt(self.root, DAYS[2], product, label, fn_body=fn_body, fn_receipt=fn_receipt)
        rep = E.validate(self.root, DAYS)
        self.assertEqual(rep["validation"], "FAIL")
        prod = [x for x in rep["days"][2]["products"] if x["product"] == product][0]
        self.assertFalse(prod["books_and_metadata_complete"])
        return prod

    def test_validation_fails_on_empty_book_side(self):
        def empty(body):
            b = json.loads(body)
            b["pricebook"]["bids"] = []
            return json.dumps(b).encode()
        self._validation_day_fails("BTC-EUR", "book_A", fn_body=empty)

    def test_validation_fails_on_crossed_book(self):
        def cross(body):
            b = json.loads(body)
            b["pricebook"]["bids"][0]["price"] = "99999.00"
            return json.dumps(b).encode()
        self._validation_day_fails("BTC-USD", "book_T0", fn_body=cross)

    def test_validation_fails_on_wrong_book_product(self):
        def other(body):
            b = json.loads(body)
            b["pricebook"]["product_id"] = "ETH-EUR"
            return json.dumps(b).encode()
        self._validation_day_fails("BTC-EUR", "book_T1", fn_body=other)

    def test_validation_fails_on_failed_metadata(self):
        self._validation_day_fails("ETH-USD", "meta_T1_a1", fn_receipt=lambda r: r.update(http_status=503))

    def test_validation_fails_on_book_url_mismatch(self):
        prod = self._validation_day_fails(
            "BTC-EUR", "book_A", fn_receipt=lambda r: r.update(url=r["url"].replace("BTC-EUR", "ETH-EUR")))
        self.assertIn("book_A:URL_MISMATCH", prod["structural_failures"])

    def test_validation_reports_would_qualify(self):
        rep = E.validate(self.root, DAYS)
        self.assertTrue(all(x["would_qualify"] for d in rep["days"] for x in d["products"]))

    def test_hash_mismatch(self):
        d = os.path.join(self.root, DAYS[0], "BTC-EUR")
        body = [n for n in sorted(os.listdir(d)) if n.endswith("_book_T1.body")][0]
        with open(os.path.join(d, body), "ab") as fh:
            fh.write(b" ")
        res = E.evaluate_product_day(self.root, DAYS[0], "BTC-EUR")
        self.assertFalse(res["fields_present"])
        self.assertTrue(any(r.startswith("HASH_MISMATCH") for r in res["excluded"]))


class RuleTests(Base):
    def ev(self, product="BTC-EUR", day=DAYS[0]):
        return E.evaluate_product_day(self.root, day, product)

    def test_clean_product_day_qualifies(self):
        res = self.ev()
        self.assertEqual(res["excluded"], [])
        self.assertEqual(res["actual_t0_ns"], E.day_start_ns(DAYS[0]) + 30 * NS)

    def test_arrival_initiation_outside_window(self):
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "book_A",
                        fn_receipt=lambda r: r.update(request_ns=r["request_ns"] + 600_000_000))
        self.assertIn("book_A:INITIATION_WINDOW", self.ev()["excluded"])

    def test_t1_initiation_before_anchor(self):
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "book_T1",
                        fn_receipt=lambda r: r.update(request_ns=r["request_ns"] - 600_000_000))
        self.assertIn("book_T1:INITIATION_WINDOW", self.ev()["excluded"])

    def test_response_over_5s(self):
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "book_A",
                        fn_receipt=lambda r: r.update(receipt_ns=r["request_ns"] + 5 * NS + 1))
        self.assertIn("book_A:RESPONSE_OVER_5S", self.ev()["excluded"])

    def _shift_source(self, label, delta_ns, product="BTC-EUR"):
        def shift(body):
            b = json.loads(body)
            t = E.parse_time_ns(b["pricebook"]["time"]) + delta_ns
            b["pricebook"]["time"] = TC.iso(t)
            return json.dumps(b).encode()
        rewrite_receipt(self.root, DAYS[0], product, label, fn_body=shift)

    def test_source_time_too_old(self):
        self._shift_source("book_A", -900_000_000)      # anchor - 0.2 s - 0.9 s = anchor - 1.1 s
        self.assertIn("book_A:SOURCE_TIME_WINDOW", self.ev()["excluded"])

    def test_source_time_at_lower_bound_qualifies(self):
        self._shift_source("book_T0", -800_000_000)     # exactly anchor - 1.0 s
        self.assertEqual(self.ev()["excluded"], [])

    def test_source_time_after_receipt(self):
        self._shift_source("book_T1", 900_000_000)      # anchor + 0.7 s > receipt (anchor + 0.56 s)
        self.assertIn("book_T1:SOURCE_TIME_AFTER_RECEIPT", self.ev()["excluded"])

    def test_crossed_book(self):
        def cross(body):
            b = json.loads(body)
            b["pricebook"]["bids"][0]["price"] = "60000.00"
            return json.dumps(b).encode()
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "book_A", fn_body=cross)
        self.assertIn("book_A:BOOK_CROSSED", self.ev()["excluded"])

    def test_metadata_flag_true(self):
        def flag(body):
            b = json.loads(body)
            b["post_only"] = True
            return json.dumps(b).encode()
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "meta_T1_a1", fn_body=flag)
        self.assertIn("meta_T1:FLAG_post_only", self.ev()["excluded"])

    def test_metadata_flag_missing(self):
        def drop(body):
            b = json.loads(body)
            del b["auction_mode"]
            return json.dumps(b).encode()
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "meta_T0_a1", fn_body=drop)
        self.assertIn("meta_T0:FLAG_auction_mode", self.ev()["excluded"])

    def test_trade_id_gap(self):
        def gap(body):
            rows = json.loads(body)
            del rows[len(rows) // 2]
            return json.dumps(rows).encode()
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "trades_r0002_a1", fn_body=gap)
        res = self.ev()
        self.assertIn("trades:ID_GAP", res["excluded"])
        self.assertEqual(res["coverage"]["missing_ids"], 1)

    def test_conflicting_duplicate(self):
        def conflict(body):
            rows = json.loads(body)
            rows[-1]["price"] = "1.00000000"     # this id also appears in request 2? use boundary overlap
            return json.dumps(rows).encode()
        # request 1 (newest) and request 2 (older) share no ids in the simulation; add the same id with a different price
        def dup(body):
            rows = json.loads(body)
            extra = dict(rows[0], price="1.00000000")
            return json.dumps(rows + [extra]).encode()
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "trades_r0002_a1", fn_body=dup)
        self.assertIn("trades:CONFLICTING_DUPLICATE", self.ev()["excluded"])

    def test_no_trade_before_t0(self):
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "trades_r0002_a1", fn_body=lambda b: b"[]")
        res = self.ev()
        self.assertIn("trades:NO_TRADE_BEFORE_T0", res["excluded"])

    def test_failed_request_excludes(self):
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "trades_r0002_a1",
                        fn_receipt=lambda r: r.update(http_status=503))
        self.assertIn("trades:REQUEST_FAILED", self.ev()["excluded"])

    def test_fetch_too_early(self):
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "trades_r0001_a1",
                        fn_receipt=lambda r: r.update(request_ns=r["request_ns"] - 2 * NS))
        self.assertIn("trades:FETCH_TOO_EARLY", self.ev()["excluded"])

    def test_page_after_deadline_does_not_count(self):
        def late(r):
            r["receipt_ns"] = self.ev()["t1_ns"] + 1800 * NS + 1
            r["request_ns"] = r["receipt_ns"] - NS
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "trades_r0002_a1", fn_receipt=late)
        self.assertIn("trades:REQUEST_FAILED", self.ev()["excluded"])

    def test_trades_from_another_product_url_excluded(self):
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "trades_r0002_a1",
                        fn_receipt=lambda r: r.update(url=r["url"].replace("BTC-EUR", "ETH-EUR")))
        res = self.ev()
        self.assertIn("trades:URL_MISMATCH", res["excluded"])

    def test_metadata_url_mismatch(self):
        rewrite_receipt(self.root, DAYS[0], "BTC-EUR", "meta_T0_a1",
                        fn_receipt=lambda r: r.update(url=r["url"] + "x"))
        self.assertIn("meta_T0:URL_MISMATCH", self.ev()["excluded"])

    def test_missing_day(self):
        res = E.evaluate_product_day(self.root, "2026-12-20", "BTC-EUR")
        self.assertEqual(res["excluded"], ["NO_DATA"])

    def test_actual_t0_record_mismatch(self):
        p = os.path.join(self.root, DAYS[0], "BTC-EUR", "actual_t0.json")
        with open(p, "w") as fh:
            json.dump({"actual_t0_ns": 1}, fh)
        self.assertIn("ACTUAL_T0_RECORD_MISMATCH", self.ev()["excluded"])


def synthetic_pd(day="2026-12-10", product="BTC-EUR", bid="99.95", ask="100.05", arr_bid=None, arr_ask=None,
                 t1_bid=None, t1_ask=None, prints=(), depth="10", inc="0.01", minf="1"):
    a_ns, t1_ns = 1000 * NS, 4600 * NS

    def book(b, a):
        bp, ap = Decimal(b), Decimal(a)
        return {"bids": [[str(bp - Decimal("0.01") * i), depth] for i in range(50)],
                "asks": [[str(ap + Decimal("0.01") * i), depth] for i in range(50)]}
    return {"day": day, "product": product, "excluded": [], "a_ns": a_ns, "t1_ns": t1_ns,
            "books": {"T0": book(bid, ask), "A": book(arr_bid or bid, arr_ask or ask), "T1": book(t1_bid or bid, t1_ask or ask)},
            "meta": {"T0": {"rules": {"base_increment": inc, "quote_increment": "0.01", "min_market_funds": minf}}},
            "coverage": {"window": [{"ns": a_ns + (i + 1) * NS, "price": p, "size": z, "side": s}
                                    for i, (p, z, s) in enumerate(prints)]}}


class CostTests(unittest.TestCase):
    def test_cost_formula_buy_taker(self):
        # q=1, mid0=100, executed at 100.05, taker 50 bps: 10000 * (0.05 + 0.50025) / 100 = 55.025
        self.assertAlmostEqual(E.cost_bps([(Decimal("100.05"), E.TAKER)], Decimal(1), Decimal(100), 1), 55.025, places=9)

    def test_cost_formula_sell_maker(self):
        # SELL q=1 at 100.05 maker 25 bps: 10000 * (-(100.05-100) + 0.250125) / 100 = 20.0125
        self.assertAlmostEqual(E.cost_bps([(Decimal("100.05"), E.MAKER)], Decimal(1), Decimal(100), -1), 20.0125, places=9)

    def test_q_floored_to_increment(self):
        ev = E.event(synthetic_pd(bid="99.99", ask="100.01", inc="0.3"), "BUY")
        self.assertEqual(Decimal(ev["q"]), Decimal("4.8"))      # 500/100 = 5 -> floor to 0.3 multiple = 4.8

    def test_strict_fill_buy(self):
        ev = E.event(synthetic_pd(prints=[("99.94", "0.001", "sell")]), "BUY")
        self.assertEqual((ev["f_strict"], ev["f_optimistic"], ev["f_queue"]), ("1", "1", "1"))
        # maker: 5 at 99.95 + 25 bps; mid0 100: 10000*((-0.05*5) + 499.75*0.0025)/500 = 19.9875
        self.assertAlmostEqual(ev["maker_strict_base"], 19.9875, places=9)
        # taker: walk asks from 100.05, depth 10 per level -> all 5 at 100.05: 55.025
        self.assertAlmostEqual(ev["taker_base"], 55.025, places=9)
        self.assertAlmostEqual(ev["D_strict_base"], 19.9875 - 55.025, places=9)

    def test_at_limit_print_is_optimistic_only(self):
        ev = E.event(synthetic_pd(prints=[("99.95", "0.001", "buy")]), "BUY")
        self.assertEqual((ev["f_strict"], ev["f_optimistic"]), ("0", "1"))

    def test_print_at_A_or_T1_boundary_ignored(self):
        pd = synthetic_pd()
        pd["coverage"]["window"] = [{"ns": pd["a_ns"], "price": "1", "size": "1", "side": "sell"},
                                    {"ns": pd["t1_ns"], "price": "1", "size": "1", "side": "sell"}]
        ev = E.event(pd, "BUY")
        self.assertEqual((ev["f_strict"], ev["prints"]), ("0", 0))

    def test_no_fill_full_t1_fallback(self):
        ev = E.event(synthetic_pd(t1_ask="100.25"), "BUY")
        self.assertEqual(ev["f_strict"], "0")
        # 5 at 100.25 taker: 10000*((0.25*5) + 501.25*0.005)/500 = 75.125
        self.assertAlmostEqual(ev["maker_strict_base"], 75.125, places=9)

    def test_post_only_rejection(self):
        ev = E.event(synthetic_pd(arr_bid="99.90", arr_ask="99.95", prints=[("99.0", "1", "sell")]), "BUY")
        self.assertTrue(ev["rejected"])
        self.assertEqual((ev["f_strict"], ev["f_queue"], ev["f_optimistic"]), ("0", "0", "0"))
        self.assertNotIn("maker_f1", ev)

    def test_sell_rejection_and_fill(self):
        self.assertTrue(E.event(synthetic_pd(arr_bid="100.05", arr_ask="100.10"), "SELL")["rejected"])
        ev = E.event(synthetic_pd(prints=[("100.06", "1", "buy")]), "SELL")
        self.assertEqual(ev["f_strict"], "1")

    def test_queue_fraction(self):
        # displayed Q_A at limit 99.95 = 10 (depth); at-limit maker-side volume 12.5 -> (12.5 - 10) / 5 = 0.5
        ev = E.event(synthetic_pd(prints=[("99.95", "12.5", "buy"), ("99.95", "100", "sell")]), "BUY")
        self.assertEqual(Decimal(ev["f_queue"]), Decimal("0.5"))
        self.assertEqual(ev["f_strict"], "0")

    def test_queue_unavailable_beyond_displayed_depth(self):
        pd = synthetic_pd(arr_bid="101.00", arr_ask="101.10")   # limit 99.95 below the 50 displayed bids
        ev = E.event(pd, "BUY")
        self.assertIsNone(ev["f_queue"])
        self.assertIsNone(ev["D_queue_base"])
        self.assertIsNotNone(ev["D_strict_base"])

    def test_depth_exclusions(self):
        self.assertIn("ARRIVAL_DEPTH", E.event(synthetic_pd(depth="0.01"), "BUY")["excluded"])
        pd = synthetic_pd()
        pd["books"]["T1"]["asks"] = [["100.05", "1"]]
        self.assertIn("T1_DEPTH", E.event(pd, "BUY")["excluded"])

    def test_min_market_funds(self):
        self.assertIn("Q_BELOW_MIN_MARKET_FUNDS", E.event(synthetic_pd(minf="600"), "BUY")["excluded"])

    def test_q_not_positive(self):
        self.assertIn("Q_NOT_POSITIVE", E.event(synthetic_pd(inc="10"), "BUY")["excluded"])

    def test_taker90_sensitivity_changes_taker_fee_only(self):
        ev = E.event(synthetic_pd(prints=[("99.94", "1", "sell")]), "BUY")
        self.assertAlmostEqual(ev["maker_strict_t90"], ev["maker_strict_base"], places=12)   # full maker fill
        self.assertAlmostEqual(ev["taker_t90"] - ev["taker_base"], 10000 * 500.25 * 0.004 / 500, places=9)

    def test_excluded_product_day_excludes_both_sides(self):
        pd = synthetic_pd()
        pd["excluded"] = ["book_A:SOURCE_TIME_WINDOW"]
        for side in ("BUY", "SELL"):
            self.assertEqual(E.event(pd, side)["excluded"], ["book_A:SOURCE_TIME_WINDOW"])


class InferenceTests(unittest.TestCase):
    def test_quantile(self):
        self.assertEqual(E.quantile([1.0, 2.0, 3.0, 4.0], 0.5), 2.5)
        self.assertEqual(E.quantile([5.0], 0.975), 5.0)
        self.assertIsNone(E.quantile([], 0.5))

    def test_bootstrap_deterministic_and_empty_count(self):
        days = [[] for _ in range(56)]
        days[0] = [-20.0, -21.0]
        a, b = E.bootstrap(days, 7, 1), E.bootstrap(days, 7, 1)
        self.assertEqual(a, b)
        self.assertGreater(a["empty_resamples"], 0)

    def test_bootstrap_constant(self):
        r = E.bootstrap([[-30.0]] * 56, 7, 20261201)
        self.assertEqual((r["ci95_lower"], r["ci95_upper"], r["empty_resamples"]), (-30.0, -30.0, 0))

    def _panel(self, d_value, excluded_days=0, only_first_day=False):
        days = [(dt.date(2026, 12, 14) + dt.timedelta(days=i)).isoformat() for i in range(56)]
        orig = E.evaluate_product_day

        def fake(root, day, product):
            i = days.index(day)
            pd = synthetic_pd(day=day, product=product, prints=[("99.94", "1", "sell")] if d_value < 0 else [],
                              t1_ask="100.05")
            if i < excluded_days or (only_first_day and i > 0):
                pd["excluded"] = ["NO_DATA"]
            return pd
        E.evaluate_product_day = fake
        try:
            return E.analyze_panel("unused", "E", days)[0]
        finally:
            E.evaluate_product_day = orig

    def test_verdict_supported(self):
        r = self._panel(-1)
        self.assertEqual(r["verdict"], "MAKER SUPPORTED")
        self.assertEqual(r["valid_events"], 224)
        # BUY fills (D = 19.9875 - 55.025); SELL never fills and its T1 fallback equals the taker walk (D = 0)
        self.assertAlmostEqual(r["primary"]["mean_D"], (19.9875 - 55.025) / 2, places=9)
        self.assertAlmostEqual(r["by_product_side"]["BTC-EUR SELL"]["mean_D_strict"], 0.0, places=9)

    def test_verdict_not_worth_it(self):
        r = self._panel(+1)     # no fills: maker = taker at an unchanged T1 book plus the same fee -> D = 0
        self.assertEqual(r["verdict"], "MAKER NOT WORTH IT")

    def test_degraded_caps_supported(self):
        r = self._panel(-1, excluded_days=6)      # 24/224 = 10.7% excluded
        self.assertTrue(r["degraded"])
        self.assertEqual(r["verdict"], "INCONCLUSIVE")

    def test_below_ten_percent_not_degraded(self):
        r = self._panel(-1, excluded_days=5)      # 20/224 = 8.9% excluded
        self.assertFalse(r["degraded"])
        self.assertEqual(r["verdict"], "MAKER SUPPORTED")
        self.assertEqual(r["exclusions"]["reason"], {"NO_DATA": 20})

    def test_empty_resamples_inconclusive(self):
        r = self._panel(-1, only_first_day=True)
        self.assertEqual(r["verdict"], "INCONCLUSIVE")
        self.assertGreater(r["primary"]["empty_resamples"], 0)


class EndToEndTests(unittest.TestCase):
    """56 collected study days (simulated venue) through analyze, plus CLI exclusive-output behaviour."""

    def test_analyze_cli(self):
        root = tempfile.mkdtemp()
        try:
            start = dt.date(2026, 12, 14)
            days = [(start + dt.timedelta(days=i)).isoformat() for i in range(56)]
            for day in days:
                TC.collect(root, day)
            out = os.path.join(root, "analysis.json")
            self.assertEqual(E.main(["analyze", "--root", root, "--start", days[0], "--out", out]), 0)
            with open(out) as fh:
                res = json.load(fh)
            self.assertEqual(res["panels"]["E"]["valid_events"], 224)
            self.assertEqual(res["panels"]["U"]["valid_events"], 224)
            self.assertIn(res["panels"]["E"]["verdict"], ("MAKER SUPPORTED", "MAKER NOT WORTH IT", "INCONCLUSIVE"))
            with self.assertRaises(FileExistsError):
                E.main(["analyze", "--root", root, "--start", days[0], "--out", out])
            out2 = os.path.join(root, "analysis2.json")
            E.main(["analyze", "--root", root, "--start", days[0], "--out", out2])
            with open(out, "rb") as a, open(out2, "rb") as b:
                self.assertEqual(a.read(), b.read())
        finally:
            shutil.rmtree(root)


if __name__ == "__main__":
    unittest.main()
