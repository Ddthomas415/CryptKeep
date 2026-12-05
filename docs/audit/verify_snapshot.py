"""Re-verify a sealed snapshot: report files changed, missing or added since the seal. Stdlib only.
Usage: python3 -B docs/audit/verify_snapshot.py docs/audit/snapshot_<UTC>   (reads manifest.csv; never opens secret-named files)"""
import csv, hashlib, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; S = Path(sys.argv[1]); S = S if S.is_absolute() else ROOT / S
rows = list(csv.DictReader(open(S / "manifest.csv")))
changed = missing = 0
for r in rows:
    p = ROOT / r["path"]
    if r["git_status"].endswith("_symlink"): continue  # symlinks are recorded, not followed
    if r["sha256"] in ("NOT_OPENED", ""):
        if not p.exists(): missing += 1; print("MISSING", r["path"])
        continue
    if not p.is_file(): missing += 1; print("MISSING", r["path"]); continue
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""): h.update(c)
    if h.hexdigest() != r["sha256"]: changed += 1; print("CHANGED", r["path"])
print(f"{len(rows)} files in seal; {changed} changed; {missing} missing (new files are listed by the next snapshot)")
