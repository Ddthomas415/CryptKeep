"""Fail-before / pass-after: a run byte budget of half a normal run (plus the final allowance)."""
import json, os, shutil, sys, tempfile
sys.path.insert(0, os.getcwd())
import e1_collector as C
if not hasattr(C, "free_bytes"):
    C.free_bytes = None   # v5_1 has no guard; the test module only reads this name
import test_e1_collector as T
day = "2026-12-10"
def run():
    root = tempfile.mkdtemp(); rc = T.collect(root, day)[0]
    total = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(root) for f in fs)
    stop = os.path.exists(os.path.join(root, day, "disk_guard_stop.json")); shutil.rmtree(root); return rc, total, stop
full = run()[1]
limit = full // 2 + 64 * 1024
C.RUN_BYTE_BUDGET = limit
rc, total, stop = run()
print(json.dumps({"collector_version": C.VERSION, "normal_run_bytes": full, "byte_limit": limit, "rc": rc,
                  "bytes_written": total, "within_limit": total <= limit, "disk_guard_stop_json": stop}, sort_keys=True))
