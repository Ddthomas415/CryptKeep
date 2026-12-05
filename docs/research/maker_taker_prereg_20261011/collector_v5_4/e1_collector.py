#!/usr/bin/env python3
"""E1 v5 public collector (maker versus taker, frozen registration PREREGISTRATION_v5_EUR_20261201.md).

One run collects one UTC day for BTC-EUR, ETH-EUR, BTC-USD and ETH-USD. Public, unauthenticated GET requests only:
no credentials, no account, no orders. Every response body is stored exactly as received, beside a receipt with the
collector-clock request (initiation) and receipt times. This script decides nothing about qualification; e1_eval.py
applies the v5 rules to the stored files.

Per product (v5 sections 2, 4, 4a and 5):
  T0 book requested at 00:00:30.5 UTC (or at once if started later); actual T0 = r0 - 0.5 s.
  Arrival book requested at actual T0 + 2.5 s (A + 0.5 s). T1 book at actual T0 + 3600.5 s (T1 + 0.5 s).
  Exchange product metadata at actual T0 + 0.5 s and T1 + 0.5 s, in a separate thread.
  Kernel clock-sync reading (adjtimex, read-only; owner default D1) right after each book response, plus a
  timedatectl reading recorded as secondary evidence.
  Trade fetch from T1 + 60 s: newest page, then older pages with the `after` cursor until a trade before actual T0
  is held; newest page re-requested at most every 60 s until a trade after T1 is held; 3 attempts x 5 s per page;
  nothing after T1 + 30 min.
Standard library only. Run with: python3 -I -B e1_collector.py --output-root DIR
"""
import argparse
import calendar
import ctypes
import datetime as dt
import hashlib
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

VERSION = "e1-collector-v5-5"
REGISTRATION = "PREREGISTRATION_v5_EUR_20261201.md"
REGISTRATION_SHA256 = "1c26104e4fe508e4a97be908b68e432c86c3d149788933ad982d8c6d207e1c9b"
PRODUCTS = ("BTC-EUR", "ETH-EUR", "BTC-USD", "ETH-USD")

NS = 1_000_000_000
T0_TARGET = 30 * NS            # 00:00:30 UTC (v3)
T0_TOLERANCE = 120 * NS        # v3
REQUEST_DELAY = NS // 2        # every book request 0.5 s after its anchor (v5 changes 3 and 4)
A_OFFSET = 2 * NS              # A = actual T0 + 2 s
T1_OFFSET = 3600 * NS          # T1 = actual T0 + 60 min
RESPONSE_LIMIT = 5 * NS        # response within 5 s of initiation (v5 section 4)
TRADES_START = 60 * NS         # v5 change 1
POLL_INTERVAL = 60 * NS
TRADES_DEADLINE = 1800 * NS
PAGE_ATTEMPTS = 3
# Implementation parameters that v5 leaves open (listed in README):
BOOK_LEVELS = 50               # owner default D5
TRADES_PER_PAGE = 1000         # Exchange maximum
META_ATTEMPTS = 3
RETRY_PAUSE = NS               # pause between failed attempts
EXCHANGE_MIN_GAP = 150_000_000 # at most ~6.7 requests/s to the Exchange host, all threads together
PAGE_CAP = 2000                # older-page requests per product-day; reaching it stops the fetch (fail-closed).
                               # v5 amendment 1 (2026-12-05): 300 stopped BTC-USD on 2026-12-05 before T0 (about 444 needed)
# v5 amendment 2 (2026-12-05): one disk guard on the single write path, shared by every E1 thread.
DISK_RESERVE = 10 * 1024 ** 3    # E1 stops before any write that would leave less than this free on its filesystem
RUN_BYTE_BUDGET = 2 * 1024 ** 3  # total bytes one run may write (all products, all attempts, failed ones included)
FINAL_ALLOWANCE = 64 * 1024      # held back from both limits so the stop record and run_end.json can still be written
# v5 amendment 2 revision 1 (2026-12-05, after independent review FAIL at 10:56Z): ordinary writes stop at
# DISK_RESERVE + FINAL_ALLOWANCE, so final records never take free space below DISK_RESERVE; every write, the stop
# record included, is charged through one path even if it fails part-way; run_end.json appears only after a fully
# successful save; no new request is sent once the guard has tripped.
# Revision 2 (2026-12-05, after independent review FAIL at 11:42Z): request admission and the trip are serialized by
# Store.admit, so no request can pass the stop check before the trip and start after it.
MAX_BODY = 8 << 20             # larger bodies are recorded as failures

BOOK_URL = "https://api.coinbase.com/api/v3/brokerage/market/product_book?product_id={p}&limit=" + str(BOOK_LEVELS)
META_URL = "https://api.exchange.coinbase.com/products/{p}"
TRADES_URL = "https://api.exchange.coinbase.com/products/{p}/trades?limit=" + str(TRADES_PER_PAGE)
KEEP_HEADERS = ("date", "content-type", "cb-after", "cb-before", "age", "cache-control")
CA_FILE = "/etc/ssl/certs/ca-certificates.crt"
STA_UNSYNC = 0x0040
TIME_ERROR = 5
TIME_RE = re.compile(r"^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(?:\.(\d{1,9}))?Z$")


def parse_time_ns(value):
    """RFC 3339 UTC time with 'Z' and up to 9 fractional digits -> integer ns. Anything else -> None."""
    if not isinstance(value, str):
        return None
    m = TIME_RE.match(value)
    if not m:
        return None
    y, mo, d, h, mi, s, frac = m.groups()
    try:
        secs = calendar.timegm((int(y), int(mo), int(d), int(h), int(mi), int(s), 0, 0, 0))
        dt.datetime(int(y), int(mo), int(d), int(h), int(mi), int(s))
    except (ValueError, OverflowError):
        return None
    return secs * NS + int((frac or "").ljust(9, "0"))


def day_start_ns(day):
    return calendar.timegm(dt.date.fromisoformat(day).timetuple()) * NS


# ---------------------------------------------------------------- clock (real; tests substitute a virtual clock)
class RealClock:
    def now(self):
        return time.time_ns()

    def sleep_until(self, target_ns):
        while True:
            left = target_ns - time.time_ns()
            if left <= 0:
                return
            time.sleep(left / NS - 0.002 if left > 5_000_000 else 0.0005)

    def make_event(self):
        return threading.Event()

    def enter(self):
        pass

    def leave(self):
        pass


# ---------------------------------------------------------------- transport
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None      # a redirect is recorded as its 3xx status, never followed


class Transport:
    def __init__(self):
        self.ctx = ssl.create_default_context(cafile=CA_FILE if os.path.exists(CA_FILE) else None)
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect(),
                                                  urllib.request.HTTPSHandler(context=self.ctx))

    def get(self, url, clock, on_start=None):
        """One GET. Returns (request_ns, receipt_ns, status, headers, body, error) and never raises: every failure,
        including a truncated body or a malformed status line, is recorded as an error. on_start(request_ns) is
        called with the initiation time just before the request is sent. No proxy, no redirect."""
        req = urllib.request.Request(url, headers={"User-Agent": VERSION, "Accept": "application/json"})
        status, headers, body, error = None, {}, b"", None
        request_ns = clock.now()
        if on_start is not None:
            on_start(request_ns)
        try:
            with self.opener.open(req, timeout=RESPONSE_LIMIT / NS) as resp:
                status = resp.status
                headers = {k.lower(): v for k, v in resp.headers.items()}
                body = resp.read(MAX_BODY + 1)
                if len(body) <= MAX_BODY and getattr(resp, "length", None):
                    error = "incomplete_body"     # fewer bytes than Content-Length declared (short read, no raise)
        except urllib.error.HTTPError as exc:
            status = exc.code
            headers = {k.lower(): v for k, v in exc.headers.items()} if exc.headers else {}
            try:
                body = exc.read(MAX_BODY + 1)
            except Exception as inner:  # noqa: BLE001 - recorded, never raised
                error = "body:" + type(inner).__name__
        except (urllib.error.URLError, socket.timeout, TimeoutError, OSError, ValueError) as exc:
            error = type(exc).__name__ + ":" + str(getattr(exc, "reason", exc))[:200]
        except Exception as exc:  # noqa: BLE001 - e.g. http.client.IncompleteRead, BadStatusLine: recorded
            error = type(exc).__name__ + ":" + str(exc)[:200]
        receipt_ns = clock.now()
        if error is None and len(body) > MAX_BODY:
            error, body = "body_over_cap", body[:MAX_BODY]
        if error is None and receipt_ns - request_ns > RESPONSE_LIMIT:
            error = "over_5s"
        return request_ns, receipt_ns, status, headers, body, error


# ---------------------------------------------------------------- write-once store
class DiskGuardStop(Exception):
    """Raised by the write path once the disk reserve or the run byte budget would be crossed; stops every E1 writer."""


def free_bytes(path):
    """Bytes available to this unprivileged process on the filesystem that holds path."""
    st = os.statvfs(path)
    return st.f_bavail * st.f_frsize


class Store:
    def __init__(self, root, day):
        self.dir = os.path.join(root, day)
        os.mkdir(self.dir, 0o700)          # refuses a second run for the same day
        self.lock = threading.Lock()
        self.seq = {}
        self.wlock = threading.Lock()   # serializes the guard check and the write across all threads
        self.written = 0                # bytes written by this run, every file counted
        self.stopped = None             # guard reason once tripped; later writes are refused
        self.admit = threading.Lock()   # serializes request admission with the trip (taken after wlock, never before)
        for p in PRODUCTS:
            os.mkdir(os.path.join(self.dir, p), 0o700)

    def _create(self, path, data, final=False, publish_as=None):
        """The single write path (v5 amendment 2, revision 1). Check and write happen under one lock for every thread,
        so no two writers act on the same free-space reading. Ordinary writes are refused if they would cross
        RUN_BYTE_BUDGET - FINAL_ALLOWANCE or leave less than DISK_RESERVE + FINAL_ALLOWANCE free; the first refusal
        trips the guard and every later ordinary write is refused. Final writes (the stop record and run_end.json) may
        use FINAL_ALLOWANCE but never cross RUN_BYTE_BUDGET or go below DISK_RESERVE. With publish_as, the data is
        written to path and renamed to publish_as only after the whole save (write, flush, fsync) succeeded. The guard
        cannot stop other programs from filling the disk; it limits what E1 writes and when E1 stops."""
        with self.wlock:
            if self.stopped is not None and not final:
                raise DiskGuardStop(self.stopped)
            n = len(data)
            budget = RUN_BYTE_BUDGET if final else RUN_BYTE_BUDGET - FINAL_ALLOWANCE
            reserve = DISK_RESERVE if final else DISK_RESERVE + FINAL_ALLOWANCE
            free = free_bytes(self.dir)
            reason = "RUN_BYTE_BUDGET" if self.written + n > budget else ("DISK_RESERVE" if free - n < reserve else None)
            if reason is not None:
                if not final:
                    with self.admit:   # waits for any request between its stop check and its start time
                        self.stopped = reason
                    rec = (json.dumps({"stop": reason, "path": os.path.relpath(path, self.dir), "bytes_requested": n,
                                       "bytes_written_before": self.written, "free_bytes": free,
                                       "disk_reserve": DISK_RESERVE, "run_byte_budget": RUN_BYTE_BUDGET},
                                      sort_keys=True, indent=1) + "\n").encode()
                    if self.written + len(rec) <= RUN_BYTE_BUDGET and free - len(rec) >= DISK_RESERVE:
                        try:
                            self._charged_write(os.path.join(self.dir, "disk_guard_stop.json"), rec)
                        except OSError:
                            pass   # the stop stands even if its record cannot be saved; the run fails either way
                raise DiskGuardStop(reason)
            self._charged_write(path, data)
            if publish_as is not None:
                os.rename(path, publish_as)   # the published name exists only after a complete, fsynced save

    def _charged_write(self, path, data):
        """Every write goes through here: its full size is charged even if it fails part-way (partial bytes may be on
        disk), so the count never falls below what E1 put on the disk."""
        try:
            self._write(path, data)
        finally:
            self.written += len(data)

    @staticmethod
    def _write(path, data):
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())

    def json(self, rel, obj, final=False):
        self._create(os.path.join(self.dir, rel), (json.dumps(obj, sort_keys=True, indent=1) + "\n").encode(), final)

    def run_end(self, obj):
        """run_end.json marks a run as complete for validation, so it is written as run_end.json.partial and renamed
        only after a fully successful save. A failure at any step leaves no run_end.json (validation then fails)."""
        tmp = os.path.join(self.dir, "run_end.json.partial")
        self._create(tmp, (json.dumps(obj, sort_keys=True, indent=1) + "\n").encode(), True,
                     publish_as=os.path.join(self.dir, "run_end.json"))

    def response(self, product, label, url, result, extra=None):
        request_ns, receipt_ns, status, headers, body, error = result
        with self.lock:
            n = self.seq.get(product, 0) + 1
            self.seq[product] = n
        name = "%04d_%s" % (n, label)
        self._create(os.path.join(self.dir, product, name + ".body"), body)
        receipt = {"label": label, "url": url, "method": "GET", "request_ns": request_ns, "receipt_ns": receipt_ns,
                   "http_status": status, "error": error, "bytes": len(body),
                   "sha256": hashlib.sha256(body).hexdigest(), "body_file": name + ".body",
                   "headers": {k: headers[k] for k in KEEP_HEADERS if k in headers}}
        if extra:
            receipt.update(extra)
        self.json(os.path.join(product, name + ".json"), receipt)
        return name


# ---------------------------------------------------------------- clock-sync evidence (owner default D1)
class Timex(ctypes.Structure):
    _fields_ = [("modes", ctypes.c_uint), ("offset", ctypes.c_long), ("freq", ctypes.c_long),
                ("maxerror", ctypes.c_long), ("esterror", ctypes.c_long), ("status", ctypes.c_int),
                ("constant", ctypes.c_long), ("precision", ctypes.c_long), ("tolerance", ctypes.c_long),
                ("time_sec", ctypes.c_long), ("time_usec", ctypes.c_long), ("tick", ctypes.c_long),
                ("ppsfreq", ctypes.c_long), ("jitter", ctypes.c_long), ("shift", ctypes.c_int),
                ("stabil", ctypes.c_long), ("jitcnt", ctypes.c_long), ("calcnt", ctypes.c_long),
                ("errcnt", ctypes.c_long), ("stbcnt", ctypes.c_long), ("tai", ctypes.c_int),
                ("_reserved", ctypes.c_int * 11)]


def kernel_clock_state():
    """Read-only adjtimex (modes = 0): the kernel's synchronisation state (owner default D1). synchronized is True only
    for a successful call, state != TIME_ERROR and STA_UNSYNC clear; a failed call is 'UNKNOWN', which the v5 rules
    treat as not synchronized. This may differ from timedatectl's NTPSynchronized (recorded separately as secondary
    evidence); the Step 2 precheck compares the two on the server."""
    rec = {"method": "adjtimex(modes=0)", "struct_size": ctypes.sizeof(Timex)}
    try:
        libc = ctypes.CDLL(None, use_errno=True)
        tx = Timex()
        ret = libc.adjtimex(ctypes.byref(tx))
        rec.update({"return": ret, "errno": ctypes.get_errno() if ret == -1 else 0})
        if ret == -1:
            rec["synchronized"] = "UNKNOWN"
            return rec
        rec.update({"status": tx.status, "maxerror_us": tx.maxerror, "esterror_us": tx.esterror,
                    "offset": tx.offset, "sta_unsync": bool(tx.status & STA_UNSYNC)})
        rec["synchronized"] = bool(ret != TIME_ERROR and not tx.status & STA_UNSYNC)
    except Exception as exc:  # noqa: BLE001 - recorded, never raised
        rec.update({"error": type(exc).__name__ + ":" + str(exc)[:200], "synchronized": "UNKNOWN"})
    return rec


def timedatectl_state():
    rec = {"method": "timedatectl show -p NTPSynchronized --value",
           "timesyncd_flag_present": os.path.exists("/run/systemd/timesync/synchronized")}
    try:
        done = subprocess.run(["/usr/bin/timedatectl", "show", "-p", "NTPSynchronized", "--value"],
                              capture_output=True, text=True, timeout=3, env={"PATH": "/usr/bin:/bin"})
        rec.update({"returncode": done.returncode, "value": done.stdout.strip()[:20]})
    except Exception as exc:  # noqa: BLE001
        rec["error"] = type(exc).__name__
    return rec


# ---------------------------------------------------------------- collection
class Exchange:
    """Shared pacing for the Exchange host (metadata and trades, all products)."""
    def __init__(self, clock):
        self.clock, self.lock, self.last = clock, threading.Lock(), None

    def slot(self):
        with self.lock:
            now = self.clock.now()
            start = now if self.last is None else max(now, self.last + EXCHANGE_MIN_GAP)
            self.last = start
        self.clock.sleep_until(start)


class Day:
    def __init__(self, day, store, clock, transport, kernel=kernel_clock_state, secondary=timedatectl_state):
        self.day, self.store, self.clock, self.transport = day, store, clock, transport
        self.kernel, self.secondary = kernel, secondary
        self.start = day_start_ns(day)
        self.t0 = {p: None for p in PRODUCTS}
        self.ready = {p: clock.make_event() for p in PRODUCTS}
        self.exchange = Exchange(clock)
        self.errors = []
        self.helpers = []

    def _get(self, url, on_start=None):
        """Transport call that can never end a thread: any exception becomes a recorded failed attempt. Exception:
        once the disk guard has tripped, no new request is sent; DiskGuardStop ends the thread (v5 amendment 2).
        Admission (revision 2): Store.admit is held from the stop check until the transport has read the request's
        start time (its on_start call, made before any network I/O), so the trip, which sets the stop flag under the
        same lock, falls either before the check (request refused) or after the start time is read (the request
        counts as in flight). The lock is never held during network or disk I/O, and is released before the caller's
        on_start runs."""
        lock = self.store.admit
        lock.acquire()
        held = [True]

        def release():
            if held[0]:
                held[0] = False
                lock.release()

        def started(ns):
            release()
            if on_start is not None:
                on_start(ns)
        try:
            if self.store.stopped is not None:
                raise DiskGuardStop(self.store.stopped)
            t = self.clock.now()
            try:
                return self.transport.get(url, self.clock, started)
            except Exception as exc:  # noqa: BLE001
                return t, self.clock.now(), None, {}, b"", "exception:" + type(exc).__name__ + ":" + str(exc)[:200]
        finally:
            release()   # transport failed or returned without calling on_start

    # books: one thread per product
    def books(self, p):
        try:
            r0 = max(self.start + T0_TARGET + REQUEST_DELAY, self.clock.now())
            if r0 - REQUEST_DELAY > self.start + T0_TARGET + T0_TOLERANCE:
                self.store.json(os.path.join(p, "SKIPPED_T0_LATE.json"), {"now_ns": self.clock.now()})
                return
            self.clock.sleep_until(r0)
            # The T0 request runs in its own thread so that a slow T0 response cannot delay the arrival request:
            # actual T0 is known the moment the T0 request is initiated.
            box, started = {}, self.clock.make_event()

            def on_start(ns):
                box["r0"] = ns
                started.set()
            spawn(self, lambda: self._book(p, "book_T0", on_start), "book_T0:" + p, started)
            started.wait()
            if "r0" not in box:
                return
            self.t0[p] = box["r0"] - REQUEST_DELAY       # actual T0 = r0 - 0.5 s (v5 section 2)
            self.store.json(os.path.join(p, "actual_t0.json"), {"r0_ns": box["r0"], "actual_t0_ns": self.t0[p]})
        finally:
            self.ready[p].set()
        t0 = self.t0[p]
        self.clock.sleep_until(t0 + A_OFFSET + REQUEST_DELAY)
        self._book(p, "book_A")
        self.clock.sleep_until(t0 + T1_OFFSET + REQUEST_DELAY)
        self._book(p, "book_T1")

    def _book(self, p, label, on_start=None):
        url = BOOK_URL.format(p=p)
        res = self._get(url, on_start)
        self.store.response(p, label, url, res)
        self.store.json(os.path.join(p, "clock_%s.json" % label[5:]), {"kernel": self.kernel(), "read_ns": self.clock.now()})
        return res

    # product metadata and secondary clock evidence: one thread per product
    def metadata(self, p):
        self.ready[p].wait()
        t0 = self.t0[p]
        if t0 is None:
            return
        for anchor_name, anchor in (("T0", t0), ("T1", t0 + T1_OFFSET)):
            self.clock.sleep_until(anchor + REQUEST_DELAY)
            url = META_URL.format(p=p)
            for attempt in range(1, META_ATTEMPTS + 1):
                self.exchange.slot()
                res = self._get(url)
                self.store.response(p, "meta_%s_a%d" % (anchor_name, attempt), url, res, {"attempt": attempt})
                if res[2] == 200 and res[5] is None and _json_dict(res[4]):
                    break
                if attempt < META_ATTEMPTS:
                    self.clock.sleep_until(self.clock.now() + RETRY_PAUSE)
            self.store.json(os.path.join(p, "clock_secondary_%s.json" % anchor_name),
                            {"timedatectl": self.secondary(), "read_ns": self.clock.now()})

    # trades: one thread per product (v5 change 1)
    def trades(self, p):
        self.ready[p].wait()
        t0 = self.t0[p]
        if t0 is None:
            return
        t1 = t0 + T1_OFFSET
        deadline = t1 + TRADES_DEADLINE
        state = {"requests": 0, "attempts": 0, "older_pages": 0, "min_time": None, "max_time": None}
        self.clock.sleep_until(t1 + TRADES_START)

        def page(cursor, kind):
            url = TRADES_URL.format(p=p) + ("" if cursor is None else "&after=" + str(cursor))
            state["requests"] += 1
            for attempt in range(1, PAGE_ATTEMPTS + 1):
                self.exchange.slot()
                if self.clock.now() >= deadline:
                    return "DEADLINE", None, None
                res = self._get(url)
                state["attempts"] += 1
                trades = _trade_list(res)
                self.store.response(p, "trades_r%04d_a%d" % (state["requests"], attempt), url, res,
                                    {"attempt": attempt, "request_no": state["requests"], "cursor": cursor,
                                     "kind": kind, "parsed_ok": trades is not None})
                if trades is not None:
                    for t in trades:
                        tt = t["_ns"]
                        state["min_time"] = tt if state["min_time"] is None else min(state["min_time"], tt)
                        state["max_time"] = tt if state["max_time"] is None else max(state["max_time"], tt)
                    return "OK", trades, res
                if attempt < PAGE_ATTEMPTS:
                    self.clock.sleep_until(self.clock.now() + RETRY_PAUSE)
            return "FAILED", None, None

        def finish(reason):
            self.store.json(os.path.join(p, "trades_summary.json"),
                            dict(state, stop=reason, actual_t0_ns=t0, t1_ns=t1, deadline_ns=deadline))

        status, trades, res = page(None, "newest")
        if status != "OK":
            return finish("NEWEST_" + status)
        last_newest = res[0]
        cursor = res[3].get("cb-after")
        while state["min_time"] is None or state["min_time"] >= t0:
            if not trades or cursor is None:
                return finish("NO_OLDER_CURSOR")
            if state["older_pages"] >= PAGE_CAP:
                return finish("PAGE_CAP")
            state["older_pages"] += 1
            status, trades, res = page(cursor, "older")
            if status != "OK":
                return finish("OLDER_" + status)
            cursor = res[3].get("cb-after")
        while state["max_time"] is None or state["max_time"] <= t1:
            nxt = last_newest + POLL_INTERVAL
            if nxt >= deadline:
                return finish("DEADLINE")
            self.clock.sleep_until(nxt)
            status, trades, res = page(None, "newest")
            if status != "OK":
                return finish("NEWEST_" + status)
            last_newest = res[0]
        return finish("BOUNDARIES_HELD")


def _json_dict(body):
    try:
        return isinstance(json.loads(body), dict)
    except (ValueError, UnicodeDecodeError):
        return False


def _trade_list(res):
    """A page counts as received only for HTTP 200, no transport error, and a JSON list of well-formed trades."""
    if res[2] != 200 or res[5] is not None:
        return None
    try:
        data = json.loads(res[4])
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(data, list):
        return None
    out = []
    for t in data:
        if not isinstance(t, dict) or type(t.get("trade_id")) is not int:
            return None
        ns = parse_time_ns(t.get("time"))
        if ns is None or t.get("side") not in ("buy", "sell") or not isinstance(t.get("price"), str) \
                or not isinstance(t.get("size"), str):
            return None
        out.append(dict(t, _ns=ns))
    return out


def run(day, root, clock=None, transport=None, kernel=kernel_clock_state, secondary=timedatectl_state):
    clock = clock or RealClock()
    transport = transport or Transport()
    store = Store(root, day)
    with open(os.path.abspath(__file__), "rb") as fh:
        own = hashlib.sha256(fh.read()).hexdigest()
    try:
        _write_run_json(store, clock, own, day)
    except DiskGuardStop as e:   # guard tripped before any thread started: start nothing, record the stop if possible
        try:
            store.run_end({"end_ns": clock.now(), "thread_errors": ["run.json: DiskGuardStop: %s" % e],
                           "disk_guard": {"stopped": store.stopped, "bytes_written": store.written}})
        except (DiskGuardStop, OSError):
            return 3
        return 2
    d = Day(day, store, clock, transport, kernel, secondary)
    threads = []
    for p in PRODUCTS:
        for fn in (d.books, d.metadata, d.trades):
            threads.append(threading.Thread(target=_guard, args=(d, fn, p, clock), name=fn.__name__ + ":" + p))
    for t in threads:
        clock.enter()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    for t in d.helpers:
        t.join()
    try:
        store.run_end({"end_ns": clock.now(), "thread_errors": d.errors,
                       "disk_guard": {"stopped": store.stopped, "bytes_written": store.written}})
    except (DiskGuardStop, OSError):
        return 3   # run_end.json could not be written; validation then fails (no end record)
    return 2 if d.errors else 0


def _write_run_json(store, clock, own, day):
    store.json("run.json", {"version": VERSION, "script_sha256": own, "registration": REGISTRATION,
                            "registration_sha256": REGISTRATION_SHA256, "day": day, "products": list(PRODUCTS),
                            "start_ns": clock.now(), "python": sys.version.split()[0], "pid": os.getpid(),
                            "parameters": {"book_levels": BOOK_LEVELS, "trades_per_page": TRADES_PER_PAGE,
                                           "meta_attempts": META_ATTEMPTS, "page_attempts": PAGE_ATTEMPTS,
                                           "retry_pause_ns": RETRY_PAUSE, "exchange_min_gap_ns": EXCHANGE_MIN_GAP,
                                           "page_cap": PAGE_CAP, "max_body": MAX_BODY, "disk_reserve": DISK_RESERVE,
                                           "run_byte_budget": RUN_BYTE_BUDGET, "final_allowance": FINAL_ALLOWANCE}})


def spawn(d, fn, name, started):
    """Run fn in a registered helper thread; errors are recorded like other thread errors."""
    d.clock.enter()

    def body():
        try:
            fn()
        except Exception as exc:  # noqa: BLE001
            d.errors.append({"thread": name, "error": type(exc).__name__ + ":" + str(exc)[:300]})
        finally:
            started.set()
            d.clock.leave()
    t = threading.Thread(target=body, name=name)
    d.helpers.append(t)
    t.start()


def _guard(d, fn, p, clock):
    try:
        fn(p)
    except Exception as exc:  # noqa: BLE001 - recorded in run_end.json; the run continues for other threads
        d.errors.append({"thread": fn.__name__ + ":" + p, "error": type(exc).__name__ + ":" + str(exc)[:300]})
        d.ready[p].set()
    finally:
        clock.leave()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--output-root", required=True)
    ap.add_argument("--day", help="UTC date YYYY-MM-DD (default: the current UTC date)")
    args = ap.parse_args(argv)
    os.umask(0o077)
    day = args.day or dt.datetime.now(dt.timezone.utc).date().isoformat()
    dt.date.fromisoformat(day)
    return run(day, args.output_root)


if __name__ == "__main__":
    sys.exit(main())
