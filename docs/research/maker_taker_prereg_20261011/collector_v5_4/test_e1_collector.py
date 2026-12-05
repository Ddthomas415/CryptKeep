"""Offline tests for e1_collector.py: virtual clock, simulated public endpoints, localhost HTTP only. No market requests."""
import ctypes
import http.server
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import e1_collector as C  # noqa: E402

NS = C.NS


class VirtualClock:
    """Discrete-event clock: time advances only when every registered thread is sleeping or waiting."""

    def __init__(self, t):
        self.t, self.cv, self.active, self.blocked, self.sleepers = t, threading.Condition(), 0, 0, []

    def now(self):
        with self.cv:
            return self.t

    def enter(self):
        with self.cv:
            self.active += 1

    def leave(self):
        with self.cv:
            self.active -= 1
            self._adv()

    def make_event(self):
        return VEvent(self)

    def sleep_until(self, target):
        with self.cv:
            if target <= self.t:
                return
            self.sleepers.append([target])
            self.blocked += 1
            self._adv()
            while self.t < target:
                self.cv.wait()

    def _adv(self):
        while self.active > 0 and self.blocked == self.active and self.sleepers:
            self.t = max(self.t, min(e[0] for e in self.sleepers))
            for e in [e for e in self.sleepers if e[0] <= self.t]:
                self.sleepers.remove(e)
                self.blocked -= 1
            self.cv.notify_all()


class VEvent:
    def __init__(self, clock):
        self.c, self.flag, self.n = clock, False, 0

    def set(self):
        with self.c.cv:
            if not self.flag:
                self.flag = True
                self.c.blocked -= self.n
                self.n = 0
                self.c.cv.notify_all()

    def wait(self):
        with self.c.cv:
            if self.flag:
                return
            self.n += 1
            self.c.blocked += 1
            self.c._adv()
            while not self.flag:
                self.c.cv.wait()


MIDS = {"BTC-EUR": "50000", "ETH-EUR": "3000", "BTC-USD": "60000", "ETH-USD": "3500"}


def iso(ns):
    s, frac = divmod(ns, NS)
    import time as _t
    return _t.strftime("%Y-%m-%dT%H:%M:%S", _t.gmtime(s)) + ".%06dZ" % (frac // 1000)


class FakeVenue:
    """Simulated Advanced Trade product_book, Exchange product metadata and Exchange trades (contiguous IDs)."""

    def __init__(self, day, trade_every_s=2, lag_ns=700_000_000, latency_ns=60_000_000, quiet=None):
        self.start = C.day_start_ns(day)
        self.slow = {}          # (label-kind, product) -> virtual response time in ns, consumed once
        self.raise_on = {}      # (kind, product) -> exception to raise once from inside the request
        self.lag, self.latency = lag_ns, latency_ns
        self.log, self.lock = [], threading.Lock()
        self.fail = {}          # (kind, product) -> number of failures to inject
        self.book_hook = None   # function(product, body_dict, request_ns) -> body_dict
        self.trades = {}
        for k, p in enumerate(C.PRODUCTS):
            mid = int(MIDS[p]) * 100
            rows, tid, t = [], 1000 + 1_000_000 * k, self.start - 2 * 3600 * NS
            while t < self.start + 3 * 3600 * NS:
                if not (quiet and quiet[0] <= t - self.start < quiet[1]):
                    off = ((tid * 7919) % 21) - 10
                    price = mid + off
                    rows.append({"trade_id": tid, "side": "buy" if tid % 2 else "sell", "size": "0.01000000",
                                 "price": "%d.%02d000000" % divmod(price, 100), "time": iso(t)})
                    tid += 1
                t += trade_every_s * NS
            self.trades[p] = rows
        self.trade_ns = {p: [C.parse_time_ns(r["time"]) for r in rows] for p, rows in self.trades.items()}
        self.page_size = 1000   # the exchange maximum; tests may lower it to simulate busy days cheaply

    def get(self, url, clock, on_start=None):
        req = clock.now()
        if on_start is not None:
            on_start(req)
        u = urllib.parse.urlparse(url)
        qs = dict(urllib.parse.parse_qsl(u.query))
        with self.lock:
            self.log.append((req, url))
        if "product_book" in u.path:
            p, kind = qs["product_id"], "book"
        elif u.path.endswith("/trades"):
            p, kind = u.path.split("/")[2], "trades"
        else:
            p, kind = u.path.split("/")[2], "meta"
        with self.lock:
            boom = self.raise_on.pop((kind, p), None)
        if boom:
            raise boom
        with self.lock:
            slow = self.slow.pop((kind, p), None)
        if slow:
            clock.sleep_until(req + slow)
            return req, req + slow, None, {}, b"", "timeout:simulated"
        with self.lock:
            left = self.fail.get((kind, p), 0)
            if left:
                self.fail[(kind, p)] = left - 1
                return req, req + self.latency, 503, {}, b"unavailable", None
        if kind == "book":
            mid = int(MIDS[p]) * 100
            bids = [{"price": "%d.%02d" % divmod(mid - 1 - i, 100), "size": "0.5"} for i in range(50)]
            asks = [{"price": "%d.%02d" % divmod(mid + 1 + i, 100), "size": "0.5"} for i in range(50)]
            body = {"pricebook": {"product_id": p, "bids": bids, "asks": asks, "time": iso(req - self.lag)}}
            if self.book_hook:
                body = self.book_hook(p, body, req)
            return req, req + self.latency, 200, {"content-type": "application/json"}, json.dumps(body).encode(), None
        if kind == "meta":
            body = {"id": p, "base_currency": p[:3], "quote_currency": p[4:], "status": "online",
                    "base_increment": "0.00000001", "quote_increment": "0.01", "min_market_funds": "1",
                    "trading_disabled": False, "cancel_only": False, "post_only": False, "limit_only": False,
                    "auction_mode": False}
            return req, req + self.latency, 200, {}, json.dumps(body).encode(), None
        after = int(qs["after"]) if "after" in qs else None
        rows = [r for r, tn in zip(self.trades[p], self.trade_ns[p]) if tn <= req and (after is None or r["trade_id"] < after)]
        page = sorted(rows, key=lambda r: -r["trade_id"])[:self.page_size]
        headers = {"cb-before": str(page[0]["trade_id"]), "cb-after": str(page[-1]["trade_id"])} if page else {}
        return req, req + self.latency, 200, headers, json.dumps(page).encode(), None


def synced():
    return {"method": "test", "synchronized": True, "maxerror_us": 1000, "esterror_us": 10}


def secondary():
    return {"method": "test", "value": "yes"}


def collect(root, day, venue=None, start_offset_ns=0, kernel=synced):
    venue = venue or FakeVenue(day)
    clock = VirtualClock(C.day_start_ns(day) + start_offset_ns)
    rc = C.run(day, root, clock=clock, transport=venue, kernel=kernel, secondary=secondary)
    return rc, venue


def receipts(root, day, product):
    d = os.path.join(root, day, product)
    out = []
    for n in sorted(os.listdir(d)):
        if n[:4].isdigit() and n.endswith(".json"):
            with open(os.path.join(d, n)) as fh:
                out.append(json.load(fh))
    return out


REAL_FREE_BYTES = C.free_bytes
# The guard reads free space through C.free_bytes. Test machines may have less than DISK_RESERVE free, so every test in
# this module sees a very large free figure unless it sets its own; test_free_bytes_is_statvfs checks the real one.
C.free_bytes = lambda path: 1 << 60


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.day = "2026-12-10"
        self.start = C.day_start_ns(self.day)

    def tearDown(self):
        shutil.rmtree(self.root)

    def test_full_day_timing_and_files(self):
        rc, venue = collect(self.root, self.day)
        self.assertEqual(rc, 0)
        for p in C.PRODUCTS:
            recs = receipts(self.root, self.day, p)
            books = {r["label"]: r for r in recs if r["label"].startswith("book_")}
            t0 = books["book_T0"]["request_ns"] - NS // 2
            self.assertEqual(t0, self.start + 30 * NS)
            self.assertEqual(books["book_A"]["request_ns"], t0 + 2 * NS + NS // 2)
            self.assertEqual(books["book_T1"]["request_ns"], t0 + 3600 * NS + NS // 2)
            metas = [r for r in recs if r["label"].startswith("meta_")]
            self.assertEqual(sorted(r["label"] for r in metas), ["meta_T0_a1", "meta_T1_a1"])
            trades = [r for r in recs if r["label"].startswith("trades_")]
            self.assertGreaterEqual(min(r["request_ns"] for r in trades), t0 + 3600 * NS + 60 * NS)
            with open(os.path.join(self.root, self.day, p, "trades_summary.json")) as fh:
                self.assertEqual(json.load(fh)["stop"], "BOUNDARIES_HELD")
            for k in ("T0", "A", "T1"):
                self.assertTrue(os.path.exists(os.path.join(self.root, self.day, p, "clock_%s.json" % k)))
            for r in recs:
                with open(os.path.join(self.root, self.day, p, r["body_file"]), "rb") as fh:
                    body = fh.read()
                import hashlib
                self.assertEqual(hashlib.sha256(body).hexdigest(), r["sha256"])
        with open(os.path.join(self.root, self.day, "run_end.json")) as fh:
            self.assertEqual(json.load(fh)["thread_errors"], [])
        with open(os.path.join(self.root, self.day, "run.json")) as fh:
            self.assertEqual(json.load(fh)["registration_sha256"], C.REGISTRATION_SHA256)

    def test_only_public_hosts_and_get(self):
        _, venue = collect(self.root, self.day)
        hosts = {urllib.parse.urlparse(u).netloc for _, u in venue.log}
        self.assertEqual(hosts, {"api.coinbase.com", "api.exchange.coinbase.com"})

    def test_exchange_pacing(self):
        _, venue = collect(self.root, self.day)
        ex = sorted(t for t, u in venue.log if "exchange" in u)
        self.assertTrue(all(b - a >= C.EXCHANGE_MIN_GAP for a, b in zip(ex, ex[1:])))

    def test_second_run_same_day_refused(self):
        collect(self.root, self.day)
        with self.assertRaises(FileExistsError):
            collect(self.root, self.day)

    def test_late_start_within_tolerance_requests_at_once(self):
        rc, _ = collect(self.root, self.day, start_offset_ns=100 * NS)
        self.assertEqual(rc, 0)
        b = [r for r in receipts(self.root, self.day, "BTC-EUR") if r["label"] == "book_T0"][0]
        self.assertEqual(b["request_ns"], self.start + 100 * NS)

    def test_start_beyond_tolerance_skips(self):
        rc, venue = collect(self.root, self.day, start_offset_ns=151 * NS)
        self.assertEqual(rc, 0)
        self.assertEqual(venue.log, [])
        for p in C.PRODUCTS:
            self.assertTrue(os.path.exists(os.path.join(self.root, self.day, p, "SKIPPED_T0_LATE.json")))

    def test_failed_trade_request_three_attempts_then_stop(self):
        venue = FakeVenue(self.day)
        venue.fail[("trades", "ETH-EUR")] = 3
        collect(self.root, self.day, venue)
        trades = [r for r in receipts(self.root, self.day, "ETH-EUR") if r["label"].startswith("trades_")]
        self.assertEqual([r["attempt"] for r in trades], [1, 2, 3])
        self.assertEqual({r["request_no"] for r in trades}, {1})
        self.assertEqual(trades[1]["request_ns"] - trades[0]["receipt_ns"] >= 0, True)
        with open(os.path.join(self.root, self.day, "ETH-EUR", "trades_summary.json")) as fh:
            self.assertEqual(json.load(fh)["stop"], "NEWEST_FAILED")

    def test_two_failures_then_success_continues(self):
        venue = FakeVenue(self.day)
        venue.fail[("trades", "BTC-USD")] = 2
        collect(self.root, self.day, venue)
        with open(os.path.join(self.root, self.day, "BTC-USD", "trades_summary.json")) as fh:
            self.assertEqual(json.load(fh)["stop"], "BOUNDARIES_HELD")

    def test_quiet_after_t1_polls_every_60s_then_deadline(self):
        # no trades from 00:59 to 03:00 (the end of the simulated stream): no trade after T1 is ever held
        venue = FakeVenue(self.day, quiet=(59 * 60 * NS, 3 * 3600 * NS))
        collect(self.root, self.day, venue)
        recs = receipts(self.root, self.day, "BTC-EUR")
        t0 = [r for r in recs if r["label"] == "book_T0"][0]["request_ns"] - NS // 2
        t1 = t0 + 3600 * NS
        newest = [r["request_ns"] for r in recs if r.get("kind") == "newest"]
        self.assertTrue(all(b - a >= 60 * NS for a, b in zip(newest, newest[1:])))
        self.assertTrue(all(r["request_ns"] < t1 + 1800 * NS for r in recs if r["label"].startswith("trades_")))
        with open(os.path.join(self.root, self.day, "BTC-EUR", "trades_summary.json")) as fh:
            self.assertEqual(json.load(fh)["stop"], "DEADLINE")

    def test_late_trade_after_quiet_spell_is_picked_up(self):
        venue = FakeVenue(self.day, quiet=(59 * 60 * NS, 63 * 60 * NS))   # first trade after T1 at ~01:03
        collect(self.root, self.day, venue)
        with open(os.path.join(self.root, self.day, "BTC-EUR", "trades_summary.json")) as fh:
            self.assertEqual(json.load(fh)["stop"], "BOUNDARIES_HELD")

    def test_page_cap(self):
        old = C.PAGE_CAP
        C.PAGE_CAP = 0   # at one trade per 2 s, the newest page plus one older page already reach before T0
        try:
            collect(self.root, self.day)
        finally:
            C.PAGE_CAP = old
        with open(os.path.join(self.root, self.day, "BTC-EUR", "trades_summary.json")) as fh:
            self.assertEqual(json.load(fh)["stop"], "PAGE_CAP")

    def test_page_cap_allows_busy_day(self):
        """v5 amendment 1: on 2026-12-05 BTC-USD needed about 444 older pages and the old cap of 300 stopped it before
        T0. Here pages hold 5 trades at one trade per 2 s, so reaching before T0 needs about 366 older pages."""
        self.assertEqual(C.PAGE_CAP, 2000)
        venue = FakeVenue(self.day)
        venue.page_size = 5
        collect(self.root, self.day, venue)
        with open(os.path.join(self.root, self.day, "BTC-EUR", "trades_summary.json")) as fh:
            s = json.load(fh)
        self.assertEqual(s["stop"], "BOUNDARIES_HELD")
        self.assertGreater(s["older_pages"], 300)

    def test_metadata_retries(self):
        venue = FakeVenue(self.day)
        venue.fail[("meta", "BTC-EUR")] = 1
        collect(self.root, self.day, venue)
        labels = [r["label"] for r in receipts(self.root, self.day, "BTC-EUR") if r["label"].startswith("meta_")]
        self.assertEqual(labels, ["meta_T0_a1", "meta_T0_a2", "meta_T1_a1"])

    def test_slow_t0_response_does_not_delay_arrival_request(self):
        venue = FakeVenue(self.day)
        venue.slow[("book", "ETH-EUR")] = 4_900_000_000     # T0 response takes 4.9 s (still unanswered at A + 0.5 s)
        rc, _ = collect(self.root, self.day, venue)
        self.assertEqual(rc, 0)
        recs = {r["label"]: r for r in receipts(self.root, self.day, "ETH-EUR")}
        t0 = recs["book_T0"]["request_ns"] - NS // 2
        self.assertEqual(recs["book_A"]["request_ns"], t0 + 2 * NS + NS // 2)
        self.assertEqual(recs["book_T0"]["receipt_ns"] - recs["book_T0"]["request_ns"], 4_900_000_000)

    def test_raising_transport_is_a_recorded_failed_attempt(self):
        import http.client
        venue = FakeVenue(self.day)
        venue.raise_on[("trades", "ETH-EUR")] = http.client.IncompleteRead(b"[", 100)
        venue.raise_on[("meta", "BTC-EUR")] = http.client.IncompleteRead(b"{", 100)
        rc, _ = collect(self.root, self.day, venue)
        self.assertEqual(rc, 0)
        trades = [r for r in receipts(self.root, self.day, "ETH-EUR") if r["label"].startswith("trades_")]
        self.assertTrue(trades[0]["error"].startswith("exception:IncompleteRead"))
        self.assertEqual((trades[1]["request_no"], trades[1]["attempt"]), (1, 2))
        with open(os.path.join(self.root, self.day, "ETH-EUR", "trades_summary.json")) as fh:
            self.assertEqual(json.load(fh)["stop"], "BOUNDARIES_HELD")
        metas = [r["label"] for r in receipts(self.root, self.day, "BTC-EUR") if r["label"].startswith("meta_")]
        self.assertEqual(metas, ["meta_T0_a1", "meta_T0_a2", "meta_T1_a1"])

    def test_parse_time_ns(self):
        self.assertEqual(C.parse_time_ns("2026-12-10T00:00:30Z"), self.start + 30 * NS)
        self.assertEqual(C.parse_time_ns("2026-12-10T00:00:30.5Z"), self.start + 30 * NS + NS // 2)
        self.assertEqual(C.parse_time_ns("2026-12-10T00:00:30.123456789Z") % NS, 123456789)
        for bad in ("2026-12-10T00:00:30+00:00", "2026-02-30T00:00:00Z", "", None, 5, "2026-12-10T00:00:30.1234567891Z"):
            self.assertIsNone(C.parse_time_ns(bad))

    def test_kernel_clock_state_shape(self):
        rec = C.kernel_clock_state()
        self.assertIn(rec["synchronized"], (True, False, "UNKNOWN"))
        if ctypes.sizeof(ctypes.c_long) == 8:
            self.assertEqual(rec["struct_size"], 208)


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        if "truncated" in self.path:            # declares 100 bytes, sends 10, closes
            self.send_response(200)
            self.send_header("Content-Length", "100")
            self.end_headers()
            self.wfile.write(b"0123456789")
            self.close_connection = True
            return
        if "badstatus" in self.path:            # not an HTTP status line
            self.wfile.write(b"GARBAGE\r\n\r\n")
            self.close_connection = True
            return
        if "redirect" in self.path:
            self.send_response(302)
            self.send_header("Location", "/x")
            self.end_headers()
            return
        code = 500 if "fail" in self.path else 200
        body = b'{"ok": true}'
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("CB-AFTER", "123")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class TransportTests(unittest.TestCase):
    """Real urllib path against a localhost server (no external network)."""

    @classmethod
    def setUpClass(cls):
        cls.srv = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = "http://127.0.0.1:%d" % cls.srv.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def test_ok(self):
        req, rec, status, headers, body, err = C.Transport().get(self.base + "/x", C.RealClock())
        self.assertEqual((status, err, body, headers.get("cb-after")), (200, None, b'{"ok": true}', "123"))
        self.assertLessEqual(req, rec)

    def test_http_error_recorded(self):
        res = C.Transport().get(self.base + "/fail", C.RealClock())
        self.assertEqual((res[2], res[5]), (500, None))

    def test_connection_error_recorded(self):
        s = __import__("socket").socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        res = C.Transport().get("http://127.0.0.1:%d/x" % port, C.RealClock())
        self.assertIsNone(res[2])
        self.assertTrue(res[5])

    def test_truncated_body_recorded_not_raised(self):
        res = C.Transport().get(self.base + "/truncated", C.RealClock())
        self.assertTrue(res[5] == "incomplete_body" or res[5].startswith("IncompleteRead"), res[5])

    def test_bad_status_line_recorded_not_raised(self):
        res = C.Transport().get(self.base + "/badstatus", C.RealClock())
        self.assertIsNone(res[2])
        self.assertTrue(res[5])

    def test_redirect_not_followed(self):
        res = C.Transport().get(self.base + "/redirect", C.RealClock())
        self.assertEqual(res[2], 302)

    def test_proxy_environment_ignored(self):
        old = os.environ.get("http_proxy")
        os.environ["http_proxy"] = "http://127.0.0.1:9"          # a dead proxy: must not be used
        try:
            res = C.Transport().get(self.base + "/x", C.RealClock())
        finally:
            if old is None:
                os.environ.pop("http_proxy")
            else:
                os.environ["http_proxy"] = old
        self.assertEqual((res[2], res[5]), (200, None))

    def test_on_start_receives_initiation_time(self):
        seen = []
        res = C.Transport().get(self.base + "/x", C.RealClock(), seen.append)
        self.assertEqual(seen, [res[0]])

    def test_over_5s_recorded(self):
        class Slow(C.RealClock):
            n = 0

            def now(self):
                Slow.n += 1
                return 0 if Slow.n == 1 else 6 * NS
        res = C.Transport().get(self.base + "/x", Slow())
        self.assertEqual(res[5], "over_5s")


import errno  # noqa: E402
import e1_eval as E  # noqa: E402


def tree_bytes(root):
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(root) for f in fs)


class DiskGuardTests(unittest.TestCase):
    """v5 amendment 2: one serialized disk guard on the single write path."""

    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.day = "2026-12-10"
        self.saved = (C.RUN_BYTE_BUDGET, C.DISK_RESERVE, C.free_bytes, C.Store._write)

    def tearDown(self):
        C.RUN_BYTE_BUDGET, C.DISK_RESERVE, C.free_bytes, write = self.saved
        C.Store._write = staticmethod(write)
        shutil.rmtree(self.root)

    def full_run_bytes(self):
        other = tempfile.mkdtemp()
        try:
            self.assertEqual(collect(other, self.day)[0], 0)
            return tree_bytes(other)
        finally:
            shutil.rmtree(other)

    def run_end(self):
        with open(os.path.join(self.root, self.day, "run_end.json")) as fh:
            return json.load(fh)

    def day_report(self):
        return E.validate(self.root, [self.day])["days"][0]

    def test_defaults(self):
        self.assertEqual(C.DISK_RESERVE, 10 * 1024 ** 3)
        self.assertEqual(C.RUN_BYTE_BUDGET, 2 * 1024 ** 3)
        self.assertEqual(C.FINAL_ALLOWANCE, 64 * 1024)
        self.assertEqual(C.VERSION, "e1-collector-v5-5")

    def test_untripped_run_still_passes_validation(self):
        rc, _ = collect(self.root, self.day)
        self.assertEqual(rc, 0)
        end = self.run_end()
        self.assertEqual(end["thread_errors"], [])
        self.assertIsNone(end["disk_guard"]["stopped"])
        self.assertFalse(os.path.exists(os.path.join(self.root, self.day, "disk_guard_stop.json")))
        self.assertTrue(self.day_report()["day_pass"])

    def test_budget_trip_stops_every_writer_and_fails_the_day(self):
        full = self.full_run_bytes()
        C.RUN_BYTE_BUDGET = full // 2 + C.FINAL_ALLOWANCE
        rc, _ = collect(self.root, self.day)
        self.assertEqual(rc, 2)
        end = self.run_end()
        self.assertEqual(end["disk_guard"]["stopped"], "RUN_BYTE_BUDGET")
        self.assertTrue(end["thread_errors"])
        self.assertTrue(all("DiskGuardStop" in e or "RUN_BYTE_BUDGET" in json.dumps(e) for e in end["thread_errors"]),
                        end["thread_errors"])
        on_disk = tree_bytes(self.root)
        self.assertLessEqual(on_disk, C.RUN_BYTE_BUDGET)
        run_end_size = os.path.getsize(os.path.join(self.root, self.day, "run_end.json"))
        self.assertEqual(on_disk - run_end_size, end["disk_guard"]["bytes_written"])   # accounting matches the disk
        with open(os.path.join(self.root, self.day, "disk_guard_stop.json")) as fh:
            self.assertEqual(json.load(fh)["stop"], "RUN_BYTE_BUDGET")
        rep = self.day_report()
        self.assertFalse(rep["day_pass"])
        self.assertTrue(rep["thread_errors"])

    def test_reserve_trip_with_injected_free_space(self):
        full = self.full_run_bytes()
        state = {"used": 0}
        orig = C.Store._write

        def counting_write(path, data):
            orig(path, data)
            state["used"] += len(data)
        C.Store._write = staticmethod(counting_write)
        start_free = C.DISK_RESERVE + full // 2
        C.free_bytes = lambda path: start_free - state["used"]
        rc, _ = collect(self.root, self.day)
        self.assertEqual(rc, 2)
        end = self.run_end()
        self.assertEqual(end["disk_guard"]["stopped"], "DISK_RESERVE")
        self.assertGreaterEqual(start_free - state["used"], C.DISK_RESERVE)            # final records included
        used_before_final = state["used"] - os.path.getsize(os.path.join(self.root, self.day, "run_end.json"))
        stop_size = os.path.getsize(os.path.join(self.root, self.day, "disk_guard_stop.json"))
        self.assertGreaterEqual(start_free - (used_before_final - stop_size), C.DISK_RESERVE + C.FINAL_ALLOWANCE)
        self.assertFalse(self.day_report()["day_pass"])

    def test_simultaneous_writers(self):
        C.RUN_BYTE_BUDGET = 200_000 + C.FINAL_ALLOWANCE
        store = C.Store(self.root, self.day)
        order, olock = [], threading.Lock()
        orig = C.Store._write

        def logged_write(path, data):
            orig(path, data)
            with olock:
                order.append(os.path.basename(path))
        C.Store._write = staticmethod(logged_write)
        outcomes = []

        def writer(i):
            k = 0
            while True:
                try:
                    store._create(os.path.join(store.dir, C.PRODUCTS[i % 4], "w%02d_%05d" % (i, k)), b"x" * 997)
                except C.DiskGuardStop as e:
                    outcomes.append(str(e))
                    return
                k += 1
        threads = [threading.Thread(target=writer, args=(i,)) for i in range(16)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(outcomes), 16)                          # every writer stopped
        self.assertEqual(set(outcomes), {"RUN_BYTE_BUDGET"})
        self.assertEqual(order.count("disk_guard_stop.json"), 1)
        self.assertEqual(order[-1], "disk_guard_stop.json")           # nothing written after the stop record
        self.assertEqual(tree_bytes(self.root), store.written)
        self.assertLessEqual(store.written, C.RUN_BYTE_BUDGET)
        self.assertLessEqual(store.written - os.path.getsize(os.path.join(store.dir, "disk_guard_stop.json")),
                             C.RUN_BYTE_BUDGET - C.FINAL_ALLOWANCE)
        with self.assertRaises(C.DiskGuardStop):
            store._create(os.path.join(store.dir, "late"), b"y")
        self.assertFalse(os.path.exists(os.path.join(store.dir, "late")))

    def count_writes(self):
        other, orig, state = tempfile.mkdtemp(), C.Store._write, {"n": 0}

        def counting(path, data):
            state["n"] += 1
            orig(path, data)
        C.Store._write = staticmethod(counting)
        try:
            collect(other, self.day)
        finally:
            C.Store._write = staticmethod(orig)
            shutil.rmtree(other)
        return state["n"]

    def test_write_failure_mid_run_fails_the_day(self):
        total = self.count_writes()
        orig = C.Store._write
        state = {"n": 0, "injected": 0}

        def failing_write(path, data):   # three failed writes from a quarter of the way in; later writes succeed
            state["n"] += 1
            if state["n"] >= total // 4 and state["injected"] < 3:
                state["injected"] += 1
                raise OSError(errno.ENOSPC, "No space left on device (injected)")
            orig(path, data)
        C.Store._write = staticmethod(failing_write)
        rc, _ = collect(self.root, self.day)
        self.assertEqual(state["injected"], 3)
        self.assertEqual(rc, 2)
        end = self.run_end()
        self.assertTrue(any("No space left" in json.dumps(e) for e in end["thread_errors"]), end["thread_errors"])
        self.assertFalse(self.day_report()["day_pass"])

    def test_write_failure_including_run_end_fails_the_day(self):
        total = self.count_writes()
        orig = C.Store._write
        state = {"n": 0}

        def failing_write(path, data):
            state["n"] += 1
            if state["n"] >= total // 4:
                raise OSError(errno.ENOSPC, "No space left on device (injected)")
            orig(path, data)
        C.Store._write = staticmethod(failing_write)
        rc, _ = collect(self.root, self.day)
        self.assertEqual(rc, 3)
        self.assertFalse(os.path.exists(os.path.join(self.root, self.day, "run_end.json")))
        rep = self.day_report()
        self.assertFalse(rep["run_end_present"])
        self.assertFalse(rep["day_pass"])

    def test_trip_before_start_writes_nothing_and_fails_the_day(self):
        C.free_bytes = lambda path: 0
        rc, venue = collect(self.root, self.day)
        self.assertEqual(rc, 3)                     # even run_end.json is refused with no space
        self.assertEqual(tree_bytes(self.root), 0)
        self.assertEqual(venue.log, [])               # no request was sent
        rep = self.day_report()
        self.assertFalse(rep["run_end_present"])
        self.assertFalse(rep["day_pass"])

    def test_trip_before_start_records_stop_when_final_allowance_fits(self):
        C.free_bytes = lambda path: C.DISK_RESERVE + C.FINAL_ALLOWANCE - 1   # ordinary writes refused, final ones fit
        rc, _ = collect(self.root, self.day)
        self.assertEqual(rc, 2)
        self.assertFalse(os.path.exists(os.path.join(self.root, self.day, "run.json")))
        end = self.run_end()
        self.assertEqual(end["disk_guard"]["stopped"], "DISK_RESERVE")
        for p in C.PRODUCTS:
            self.assertEqual(os.listdir(os.path.join(self.root, self.day, p)), [])   # no thread wrote anything
        self.assertFalse(self.day_report()["day_pass"])

    # ---- v5 amendment 2 revision 1 (independent review FAIL 2026-12-05T10:56Z)
    def test_failed_final_save_never_publishes_run_end(self):
        """Fail the run_end save at each step: open, part-way through the write, after the full write (the fsync
        case), and at the rename. In every case no run_end.json may exist and the day must fail."""
        orig_write, orig_rename = C.Store._write, os.rename

        def make_write(step):
            def w(path, data):
                if os.path.basename(path) != "run_end.json.partial":
                    return orig_write(path, data)
                if step == "open":
                    raise OSError(errno.ENOSPC, "injected at open")
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "wb") as fh:
                    fh.write(data if step == "fsync" else data[:len(data) // 2])
                    fh.flush()
                    raise OSError(errno.EIO if step == "fsync" else errno.ENOSPC, "injected at " + step)
            return w

        def bad_rename(src, dst):
            if os.path.basename(dst) == "run_end.json":
                raise OSError(errno.EIO, "injected at rename")
            return orig_rename(src, dst)
        for step in ("open", "write", "fsync", "rename"):
            with self.subTest(step=step):
                root = tempfile.mkdtemp()
                try:
                    if step == "rename":
                        os.rename = bad_rename
                    else:
                        C.Store._write = staticmethod(make_write(step))
                    rc, _ = collect(root, self.day)
                finally:
                    os.rename = orig_rename
                    C.Store._write = staticmethod(orig_write)
                self.assertEqual(rc, 3)
                self.assertFalse(os.path.exists(os.path.join(root, self.day, "run_end.json")))
                rep = E.validate(root, [self.day])["days"][0]
                self.assertFalse(rep["run_end_present"])
                self.assertFalse(rep["day_pass"])
                shutil.rmtree(root)

    def test_successful_final_save_leaves_no_partial_file(self):
        collect(self.root, self.day)
        self.assertTrue(os.path.exists(os.path.join(self.root, self.day, "run_end.json")))
        self.assertFalse(os.path.exists(os.path.join(self.root, self.day, "run_end.json.partial")))

    def test_partial_stop_record_is_charged(self):
        """Reviewer fixture: a 2,048-byte ordinary budget and a stop record that fails after 64 bytes."""
        C.RUN_BYTE_BUDGET = 2048 + C.FINAL_ALLOWANCE
        store = C.Store(self.root, self.day)
        orig = C.Store._write

        def w(path, data):
            if os.path.basename(path) == "disk_guard_stop.json":
                fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "wb") as fh:
                    fh.write(data[:64])
                    fh.flush()
                raise OSError(errno.ENOSPC, "injected after 64 bytes")
            return orig(path, data)
        C.Store._write = staticmethod(w)
        with self.assertRaises(C.DiskGuardStop):
            for k in range(10):
                store._create(os.path.join(store.dir, "f%d" % k), b"z" * 1024)
        self.assertEqual(os.path.getsize(os.path.join(store.dir, "disk_guard_stop.json")), 64)
        self.assertGreaterEqual(store.written, tree_bytes(self.root))   # count never below bytes on disk
        self.assertLessEqual(store.written, C.RUN_BYTE_BUDGET)

    def test_final_records_never_below_reserve(self):
        store = C.Store(self.root, self.day)
        n = len((json.dumps({"x": 1}, sort_keys=True, indent=1) + "\n").encode())
        for free, ok in ((C.DISK_RESERVE - 1, False), (C.DISK_RESERVE + n - 1, False), (C.DISK_RESERVE + n, True)):
            with self.subTest(free=free):
                C.free_bytes = lambda path, f=free: f
                end = os.path.join(store.dir, "run_end.json")
                if ok:
                    store.run_end({"x": 1})
                    self.assertTrue(os.path.exists(end))
                    os.remove(end)
                else:
                    with self.assertRaises(C.DiskGuardStop):
                        store.run_end({"x": 1})   # would leave free space below DISK_RESERVE
                    self.assertFalse(os.path.exists(end))
        C.free_bytes = lambda path: C.DISK_RESERVE + C.FINAL_ALLOWANCE + 500
        with self.assertRaises(C.DiskGuardStop):
            store._create(os.path.join(store.dir, "big"), b"q" * 501)   # ordinary write keeps the allowance free
        self.assertEqual(store.stopped, "DISK_RESERVE")

    def test_no_new_request_after_trip(self):
        full = self.full_run_bytes()
        for frac in (10, 2):   # trip soon after T0 (around the arrival book) and mid-run
            with self.subTest(trip_at="1/%d of a normal run" % frac):
                root = tempfile.mkdtemp()
                C.RUN_BYTE_BUDGET = full // frac + C.FINAL_ALLOWANCE
                venue = FakeVenue(self.day)
                clock = VirtualClock(C.day_start_ns(self.day))
                orig, trip = C.Store._write, {}

                def w(path, data):
                    if os.path.basename(path) == "disk_guard_stop.json":
                        trip["ns"] = clock.now()
                    return orig(path, data)
                C.Store._write = staticmethod(w)
                try:
                    rc = C.run(self.day, root, clock=clock, transport=venue, kernel=synced, secondary=secondary)
                finally:
                    C.Store._write = staticmethod(orig)
                self.assertEqual(rc, 2)
                self.assertIn("ns", trip)
                late = [r for r, _ in venue.log if r > trip["ns"]]
                self.assertEqual(late, [], "requests sent after the trip at %d" % trip["ns"])
                self.assertFalse(E.validate(root, [self.day])["days"][0]["day_pass"])
                shutil.rmtree(root)

    # ---- v5 amendment 2 revision 2 (independent review FAIL 2026-12-05T11:42Z: check-to-dispatch race)
    def _admission_fixture(self):
        C.RUN_BYTE_BUDGET = C.FINAL_ALLOWANCE + 100
        store = C.Store(self.root, self.day)
        events = []
        elock = threading.Lock()

        def note(x):
            with elock:
                events.append(x)
        return store, events, note

    def _trip(self, store, note):
        try:
            store._create(os.path.join(store.dir, "big"), b"z" * 200)
        except C.DiskGuardStop:
            note("tripped")

    def test_trip_waits_for_request_between_check_and_start(self):
        """Reviewer's order: the worker passes the stop check and pauses before the request starts; another thread
        trips. The trip must wait until the request has started, so no request starts after the trip."""
        store, events, note = self._admission_fixture()
        paused, go = threading.Event(), threading.Event()

        class PausingClock(C.RealClock):
            def now(self):
                if threading.current_thread().name == "worker" and not paused.is_set():
                    paused.set()
                    go.wait(5)
                return super().now()

        class Tr:
            def get(self, url, clock, on_start=None):
                ns = clock.now()
                on_start(ns)
                note(("request_started", store.stopped))
                return ns, ns, 200, {}, b"[]", None
        d = C.Day(self.day, store, PausingClock(), Tr(), synced, secondary)
        w = threading.Thread(target=lambda: d._get("https://x/"), name="worker")
        w.start()
        self.assertTrue(paused.wait(5))              # worker is past the stop check, before the request starts
        tripper = threading.Thread(target=self._trip, args=(store, note))
        tripper.start()
        tripper.join(0.3)
        self.assertTrue(tripper.is_alive())          # the trip waits for admission
        self.assertIsNone(store.stopped)
        go.set()
        w.join(5)
        tripper.join(5)
        self.assertFalse(w.is_alive() or tripper.is_alive())
        self.assertEqual(events, [("request_started", None), "tripped"])
        self.assertEqual(store.stopped, "RUN_BYTE_BUDGET")

    def test_request_after_trip_is_refused_without_transport_call(self):
        store, events, note = self._admission_fixture()
        self._trip(store, note)

        class Tr:
            def get(self, url, clock, on_start=None):
                note("transport_called")
                return 0, 0, 200, {}, b"[]", None
        d = C.Day(self.day, store, C.RealClock(), Tr(), synced, secondary)
        with self.assertRaises(C.DiskGuardStop):
            d._get("https://x/")
        self.assertEqual(events, ["tripped"])

    def test_admission_released_when_transport_fails_before_start(self):
        store, events, note = self._admission_fixture()

        class Tr:
            def get(self, url, clock, on_start=None):
                raise ValueError("bad url, before on_start")
        d = C.Day(self.day, store, C.RealClock(), Tr(), synced, secondary)
        res = d._get("https://x/")
        self.assertIn("ValueError", res[5])
        self.assertTrue(store.admit.acquire(timeout=1))   # not left held
        store.admit.release()
        self._trip(store, note)
        self.assertEqual(events, ["tripped"])

    def test_admission_not_held_during_response_or_caller_on_start(self):
        """The lock covers only the step up to the start time: a slow response and the caller's on_start run
        without it, so other requests and a trip are never delayed by network waits."""
        store, events, note = self._admission_fixture()
        in_response, finish = threading.Event(), threading.Event()
        seen = {}

        class Tr:
            def get(self, url, clock, on_start=None):
                ns = clock.now()
                on_start(ns)
                in_response.set()
                finish.wait(5)                          # simulated slow response
                return ns, ns, 200, {}, b"[]", None

        def caller_on_start(ns):
            seen["free_in_on_start"] = store.admit.acquire(blocking=False)
            if seen["free_in_on_start"]:
                store.admit.release()
        d = C.Day(self.day, store, C.RealClock(), Tr(), synced, secondary)
        w = threading.Thread(target=lambda: d._get("https://x/", caller_on_start))
        w.start()
        self.assertTrue(in_response.wait(5))
        self._trip(store, note)                         # completes while the response is outstanding
        self.assertEqual(events, ["tripped"])
        finish.set()
        w.join(5)
        self.assertTrue(seen["free_in_on_start"])

    def test_free_bytes_is_statvfs(self):
        st = os.statvfs(self.root)
        got = REAL_FREE_BYTES(self.root)
        self.assertGreater(got, 0)
        self.assertLessEqual(got, st.f_blocks * st.f_frsize)
        self.assertLess(abs(got - st.f_bavail * st.f_frsize), 64 * 1024 ** 2)


if __name__ == "__main__":
    unittest.main()
