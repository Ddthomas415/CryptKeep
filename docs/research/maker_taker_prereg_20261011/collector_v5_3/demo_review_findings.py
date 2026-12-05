"""Replays the four scenarios of the independent review (work log 2026-12-05T10:56:08Z) against the collector in the
current directory. Run from a folder holding e1_collector.py, e1_eval.py and test_e1_collector.py. Synthetic transport,
no network, no host."""
import errno, json, os, shutil, sys, tempfile
sys.path.insert(0, os.getcwd())
import test_e1_collector as T
import e1_eval as E
C = T.C
DAY = "2026-12-10"
FINAL_NAMES = ("run_end.json", "run_end.json.partial")
out = {"collector_version": C.VERSION}
orig_write = C.Store._write


def tree_bytes(root):
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(root) for f in fs)


def final_record(store, obj):
    return store.run_end(obj) if hasattr(store, "run_end") else store.json("run_end.json", obj, final=True)


# 1. fsync failure after the final record is fully written
def fsync_fail(path, data):
    if os.path.basename(path) in FINAL_NAMES:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(data); fh.flush()
            raise OSError(errno.EIO, "injected fsync failure")
    return orig_write(path, data)
C.Store._write = staticmethod(fsync_fail)
root = tempfile.mkdtemp(); rc = T.collect(root, DAY)[0]; C.Store._write = staticmethod(orig_write)
d = E.validate(root, [DAY])["days"][0]
out["1_final_fsync_failure"] = {"rc": rc, "run_end_present": d["run_end_present"], "day_pass": d["day_pass"]}
shutil.rmtree(root)

# 2. stop record fails after 64 bytes, 2,048-byte ordinary budget
C.RUN_BYTE_BUDGET = 2048 + C.FINAL_ALLOWANCE
def partial_stop(path, data):
    if os.path.basename(path) == "disk_guard_stop.json":
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as fh:
            fh.write(data[:64]); fh.flush()
        raise OSError(errno.ENOSPC, "injected after 64 bytes")
    return orig_write(path, data)
C.Store._write = staticmethod(partial_stop)
root = tempfile.mkdtemp(); store = C.Store(root, DAY)
try:
    for k in range(10):
        store._create(os.path.join(store.dir, "f%d" % k), b"z" * 1024)
except Exception as e:
    stopped_by = type(e).__name__
C.Store._write = staticmethod(orig_write)
out["2_partial_stop_record"] = {"stopped_by": stopped_by, "counted_bytes": store.written, "bytes_on_disk": tree_bytes(root),
                                "count_below_disk": store.written < tree_bytes(root)}
shutil.rmtree(root)
C.RUN_BYTE_BUDGET = 2 * 1024 ** 3

# 3. a final record when free space is already 1 byte below DISK_RESERVE
C.free_bytes = lambda path: C.DISK_RESERVE - 1
root = tempfile.mkdtemp(); store = C.Store(root, DAY)
try:
    final_record(store, {"end_ns": 0, "thread_errors": []}); res = "written"
except C.DiskGuardStop:
    res = "refused"
out["3_final_record_below_reserve"] = {"result": res, "bytes_on_disk": tree_bytes(root)}
shutil.rmtree(root)
C.free_bytes = lambda path: 1 << 60

# 4. requests sent after a trip soon after T0
full_root = tempfile.mkdtemp(); T.collect(full_root, DAY); full = tree_bytes(full_root); shutil.rmtree(full_root)
C.RUN_BYTE_BUDGET = full // 10 + C.FINAL_ALLOWANCE
venue = T.FakeVenue(DAY); clock = T.VirtualClock(C.day_start_ns(DAY)); trip = {}
def mark(path, data):
    if os.path.basename(path) == "disk_guard_stop.json":
        trip["ns"] = clock.now()
    return orig_write(path, data)
C.Store._write = staticmethod(mark)
root = tempfile.mkdtemp()
rc = C.run(DAY, root, clock=clock, transport=venue, kernel=T.synced, secondary=T.secondary)
C.Store._write = staticmethod(orig_write)
late = [r for r, _ in venue.log if r > trip["ns"]]
out["4_requests_after_trip"] = {"rc": rc, "requests_after_trip": len(late),
                                "last_after_trip_s": round((max(late) - trip["ns"]) / 1e9, 2) if late else 0}
shutil.rmtree(root)
print(json.dumps(out, sort_keys=True))
