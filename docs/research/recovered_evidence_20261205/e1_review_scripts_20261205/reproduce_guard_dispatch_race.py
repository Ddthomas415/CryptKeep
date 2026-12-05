from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from threading import Event, Thread, current_thread
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import e1_collector as C
import test_e1_collector as T

arrived, resume = Event(), Event()
outcome = []
day = "2026-12-10"


class PausedClock(T.VirtualClock):
    def now(self):
        if current_thread().name == "request-probe" and not arrived.is_set():
            arrived.set()
            if not resume.wait(5):
                raise AssertionError("test timeout")
        return super().now()


with TemporaryDirectory() as root, patch.object(C, "RUN_BYTE_BUDGET", C.FINAL_ALLOWANCE + 1):
    store = C.Store(root, day)
    clock = PausedClock(C.day_start_ns(day))
    venue = T.FakeVenue(day)
    collector = C.Day(day, store, clock, venue, T.synced, T.secondary)

    def request():
        try:
            collector._get(C.BOOK_URL.format(p="BTC-EUR"))
            outcome.append("transport_called")
        except C.DiskGuardStop:
            outcome.append("guard_stopped")

    worker = Thread(target=request, name="request-probe")
    worker.start()
    try:
        assert arrived.wait(5), outcome
        assert not venue.log
        try:
            store._create(Path(store.dir, "oversized"), b"xx")
        except C.DiskGuardStop:
            pass
        else:
            raise AssertionError("guard did not refuse oversized write")
        assert store.stopped == "RUN_BYTE_BUDGET"
        assert not venue.log
    finally:
        resume.set()
        worker.join(5)
    assert not worker.is_alive()
    print("guard:", store.stopped, "worker:", outcome, "requests_before_trip: 0",
          "requests_after_trip:", len(venue.log))
    assert outcome == ["transport_called"] and len(venue.log) == 1
