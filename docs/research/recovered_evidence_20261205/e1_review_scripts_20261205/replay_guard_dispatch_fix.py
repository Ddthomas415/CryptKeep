"""Replay the original pause after _get checks the stop flag, with both orderings."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread, current_thread
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import e1_collector as C
import test_e1_collector as T

DAY = "2026-12-10"
URL = C.BOOK_URL.format(p="BTC-EUR")
repaired = sys.argv[2] == "repaired"


def wait(event):
    if not event.wait(5):
        raise AssertionError("fixture timed out")


def stop(store):
    try:
        store._create(Path(store.dir, "oversized"), b"xx")
    except C.DiskGuardStop:
        return
    raise AssertionError("guard did not trip")


class PausedClock(T.VirtualClock):
    def __init__(self, entered, resume):
        super().__init__(C.day_start_ns(DAY))
        self.entered, self.resume = entered, resume

    def now(self):
        if current_thread().name == "request-probe" and not self.entered.is_set():
            self.entered.set()
            wait(self.resume)
        return super().now()


class TraceLock:
    def __init__(self, lock, trying):
        self.lock, self.trying = lock, trying

    def acquire(self):
        if current_thread().name == "trip-probe":
            self.trying.set()
        return self.lock.acquire()

    def release(self):
        self.lock.release()

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, *_):
        self.release()


class Recorder:
    def __init__(self, store):
        self.store = store
        self.starts = []

    def get(self, _url, clock, on_start=None):
        n = clock.now()
        self.starts.append(self.store.stopped)
        if on_start is not None:
            on_start(n)
        return n, n, 200, {}, b"", None


def request_first(root):
    paused, resume, trying, tripped = Event(), Event(), Event(), Event()
    store = C.Store(root, DAY)
    if repaired:
        store.admit = TraceLock(store.admit, trying)
    clock = PausedClock(paused, resume)
    venue = Recorder(store)
    d = C.Day(DAY, store, clock, venue, T.synced, T.secondary)
    result = []

    def dispatch():
        result.append(d._get(URL))

    def trip():
        stop(store)
        tripped.set()

    request = Thread(target=dispatch, name="request-probe")
    stopper = Thread(target=trip, name="trip-probe")
    request.start()
    try:
        wait(paused)
        assert not venue.starts
        stopper.start()
        wait(trying if repaired else tripped)
        assert bool(store.stopped) != repaired
        assert tripped.is_set() != repaired
    finally:
        resume.set()
        request.join(5)
        if stopper.ident is not None:
            stopper.join(5)
    assert not request.is_alive() and not stopper.is_alive() and tripped.is_set()
    assert len(result) == 1 and result[0][2] == 200
    assert venue.starts == ([None] if repaired else ["RUN_BYTE_BUDGET"])
    print("paused worker:", C.VERSION, "stop flag at start:", venue.starts, flush=True)


def trip_first(root):
    store = C.Store(root, DAY)
    clock = T.VirtualClock(C.day_start_ns(DAY))
    venue = Recorder(store)
    d = C.Day(DAY, store, clock, venue, T.synced, T.secondary)
    stop(store)
    try:
        d._get(URL)
    except C.DiskGuardStop:
        assert not venue.starts
        print("trip first:", C.VERSION, "transport calls:", len(venue.starts), flush=True)
        return
    raise AssertionError("trip-first request was not refused")


def actual_transport_boundary(root):
    # Use the real Transport.get but substitute its opener so no connection is made.
    store = C.Store(root, DAY)
    clock = T.VirtualClock(C.day_start_ns(DAY))
    transport = object.__new__(C.Transport)
    observed = []

    class Opener:
        def open(self, _request, timeout):
            observed.append(("opener called", store.stopped))
            raise TimeoutError("offline stand-in; no socket")

    def started(_ns):
        observed.append(("timestamp read", store.stopped))
        stop(store)

    transport.opener = Opener()
    d = C.Day(DAY, store, clock, transport, T.synced, T.secondary)
    response = d._get(URL, started)
    assert response[5].startswith("TimeoutError")
    assert observed == [("timestamp read", None), ("opener called", "RUN_BYTE_BUDGET")]
    print("boundary:", observed, flush=True)


with patch.object(C, "RUN_BYTE_BUDGET", C.FINAL_ALLOWANCE + 1):
    with TemporaryDirectory() as root:
        request_first(root)
    with TemporaryDirectory() as root:
        trip_first(root)
    if repaired:
        with TemporaryDirectory() as root:
            actual_transport_boundary(root)
