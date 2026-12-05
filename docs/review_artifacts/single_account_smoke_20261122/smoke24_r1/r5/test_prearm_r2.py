import unittest
from types import SimpleNamespace

from check_rules_cache import validate


class CacheTest(unittest.TestCase):
    def setUp(self):
        self.rules = SimpleNamespace(venue="coinbase", active=True, canonical_symbol="BTC-USD",
                                     native_symbol="BTC-USD", qty_step=.01, price_tick=.01, min_qty=0, min_notional=1)
        self.ev = dict(updated_ts=1001., sha256="abc")
        self.row = dict(ok=True, active=True, consecutive_failures=0, symbol="BTC-USD", native="BTC-USD",
                        last_success_ts=1002., updated_ts=1001., rules_sha256="abc")
        self.response = dict(ok=True, scope="paper_cache_provisioning", exec_db="/paper/db", results=[self.row])

    def check(self):
        validate(self.response, "/paper/db", self.rules, self.ev, 1000., 1003., 21600.)

    def test_good(self):
        self.check()

    def test_unusable(self):
        for field, value in [("min_qty", None), ("min_notional", -1), ("min_qty", True),
                             ("qty_step", float("inf")), ("price_tick", float("nan")), ("active", 1)]:
            with self.subTest(field=field, value=value):
                self.setUp()
                setattr(self.rules, field, value)
                with self.assertRaises(ValueError):
                    self.check()

    def test_freshness(self):
        for ts in (998., 1004., float("nan")):
            self.ev["updated_ts"] = self.row["updated_ts"] = ts
            with self.assertRaises(ValueError):
                self.check()

    def test_must_match_current_receipt(self):
        self.row["rules_sha256"] = "other"
        with self.assertRaises(ValueError):
            self.check()
        self.response["results"] = []
        with self.assertRaises(ValueError):
            self.check()


if __name__ == "__main__":
    unittest.main()
