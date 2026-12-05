from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import e1_collector as C
import test_e1_collector as T

day = "2026-12-10"
with TemporaryDirectory() as root:
    venue = T.FakeVenue(day)
    clock = T.VirtualClock(C.day_start_ns(day))
    created = C.Store._create
    trip = []

    def create(store, path, data, final=False):
        if Path(path).parts[-2:] == ("ETH-EUR", "clock_A.json"):
            trip.append(clock.now())
            with patch.object(C, "free_bytes", lambda _: C.DISK_RESERVE - 1):
                return created(store, path, data, final)
        return created(store, path, data, final)

    with patch.object(C.Store, "_create", create):
        rc = C.run(day, root, clock=clock, transport=venue, kernel=T.synced, secondary=T.secondary)
    after = [(when-trip[0])/C.NS for when, _ in venue.log if when > trip[0]]
    print("mid-run-trip:", "exit:", rc, "requests_after:", len(after), "last_request_seconds_after:", max(after))
    assert rc == 2 and max(after) > 3500

with TemporaryDirectory() as root, patch.object(C, "free_bytes", lambda _: C.DISK_RESERVE - 1):
    store = C.Store(root, day)
    store.json("run_end.json", {"test": "below reserve"}, final=True)
    saved = Path(store.dir, "run_end.json").stat().st_size
    print("reserve:", "reported_free_below_floor:", 1, "final_bytes_written:", saved)
    assert saved > 0
