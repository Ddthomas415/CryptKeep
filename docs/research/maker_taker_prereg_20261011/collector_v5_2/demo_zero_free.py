"""Fail-before / pass-after: the filesystem reports 0 bytes free. The collector under test is in the current directory."""
import json, os, sys, tempfile
sys.path.insert(0, os.getcwd())
import e1_collector as C
C.free_bytes = lambda path: 0          # before importing the test helpers, which would otherwise install a large figure
import test_e1_collector as T
C.free_bytes = lambda path: 0
root = tempfile.mkdtemp(); day = "2026-12-10"
rc = T.collect(root, day)[0]
total = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(root) for f in fs)
nfiles = sum(len(fs) for _, _, fs in os.walk(root))
end = os.path.join(root, day, "run_end.json")
print(json.dumps({"collector_version": C.VERSION, "free_bytes_reported": 0, "rc": rc, "files_written": nfiles,
                  "bytes_written": total, "disk_guard_stop_json": os.path.exists(os.path.join(root, day, "disk_guard_stop.json")),
                  "run_end_present": os.path.exists(end)}, sort_keys=True))
