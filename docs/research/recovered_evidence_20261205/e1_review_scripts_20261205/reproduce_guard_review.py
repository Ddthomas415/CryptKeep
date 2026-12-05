import errno
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, sys.argv[1])
import e1_collector as C
import e1_eval as E
import test_e1_collector as T

day = "2026-12-10"
original_write = C.Store._write


def fsync_fails_at_end(path, data):
    if Path(path).name == "run_end.json":
        with patch.object(C.os, "fsync", side_effect=OSError(errno.EIO, "final fsync failed")):
            return original_write(path, data)
    return original_write(path, data)


with TemporaryDirectory() as root, patch.object(C.Store, "_write", staticmethod(fsync_fails_at_end)):
    rc, _ = T.collect(root, day)
    end = Path(root, day, "run_end.json")
    report = E.validate(root, [day])["days"][0]
    print("final-fsync:", rc, "end_exists:", end.exists(), "errors:", json.loads(end.read_bytes())["thread_errors"],
          "day_pass:", report["day_pass"], flush=True)
    assert rc == 3 and report["day_pass"]


def partial_stop_record(path, data):
    if Path(path).name == "disk_guard_stop.json":
        original_write(path, data[:64])
        raise OSError(errno.ENOSPC, "stop record failed after partial write")
    return original_write(path, data)


with TemporaryDirectory() as root, patch.object(C, "RUN_BYTE_BUDGET", 2048), patch.object(C, "FINAL_ALLOWANCE", 512):
    store = C.Store(root, day)
    d = Path(store.dir)
    store._create(d / "payload", b"x" * 1536)
    with patch.object(C.Store, "_write", staticmethod(partial_stop_record)):
        try:
            store._create(d / "over_budget", b"+")
        except OSError as exc:
            assert exc.errno == errno.ENOSPC
        else:
            raise AssertionError("expected partial stop record failure")
        store._create(d / "final_record", b"z" * 512, final=True)
    physical = sum(p.stat().st_size for p in d.iterdir() if p.is_file())
    print("partial-stop:", "budget:", C.RUN_BYTE_BUDGET, "counted:", store.written, "on_disk:", physical, flush=True)
    assert store.written == C.RUN_BYTE_BUDGET and physical > C.RUN_BYTE_BUDGET


with TemporaryDirectory() as root, patch.object(C, "RUN_BYTE_BUDGET", 2048), patch.object(C, "FINAL_ALLOWANCE", 512):
    store = C.Store(root, day)
    sim_day = C.Day(day, store, T.VirtualClock(C.day_start_ns(day)), T.FakeVenue(day), T.synced, T.secondary)
    try:
        store._create(Path(store.dir, "over_budget"), b"x" * 1537)
    except C.DiskGuardStop:
        pass
    else:
        raise AssertionError("expected stop")
    pre = len(sim_day.transport.log)
    sim_day._get(C.BOOK_URL.format(p="BTC-EUR"))
    requests_after_trip = len(sim_day.transport.log) - pre
    print("dispatch-after-stop:", "stop:", store.stopped, "new_requests:", requests_after_trip, flush=True)
    assert requests_after_trip == 1
