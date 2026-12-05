"""Forensic inventory: hash every file in the given set and classify it for the audit checklist. Stdlib + git.
Usage: python3 -B docs/audit/snapshot.py OUT_DIR SET   (SET = git: tracked + untracked-not-ignored; or a directory path)
Secret-named files are listed by name and size only (never opened). Appends to OUT_DIR/manifest.csv; never overwrites."""
import csv, hashlib, os, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; OUT = Path(sys.argv[1]); SET = sys.argv[2]
OUT = OUT if OUT.is_absolute() else (ROOT / OUT)
SECRET = re.compile(r'(^|/)(\.env[^/]*|\.browser-access-token|\.browser-compose-override\.json|user\.yaml|.*\.pem|.*\.key|auth\.json|credentials[^/]*)$')
def classify(p):
    s = p
    if SECRET.search(s): return "secret", "S", "SECRET"
    if s.startswith(("docs/audit/",)): return "audit", "-", "AUDIT"
    if s.startswith(("build/", "dist/", ".venv")) or "/__pycache__/" in s or s.startswith("__pycache__"): return "generated", "T3", "GEN"
    if s.startswith((".cbp_state", ".cbp_state_challengers")): return "runtime_state", "T0", "STATE"
    if s.startswith("attic/"): return "attic", "T2", "ATTIC"
    if re.match(r'services/(execution|risk|reconciliation|security|runtime|markets|market_data)/', s) or re.search(r'(live|order|broker|exchange|arm|kill|halt)', s) and s.startswith(("services/", "scripts/")) and s.endswith(".py"):
        return "code", "T0", "CODE-T0"
    if s.startswith(("services/", "scripts/", "dashboard/", "storage/", "core/", "adapters/", "tools/", "src-tauri/")) and s.endswith((".py", ".rs", ".ts", ".js", ".sh")): return "code", "T1", "CODE"
    if s.startswith("tests/"): return "tests", "T1", "TEST"
    if s.startswith("docs/work_log/") or s in ("AGENTS.md", "docs/PROJECT_STATE.md", "REMAINING_TASKS.md", "runtime_prompt.md", "DECISIONS.md", "CHECKPOINTS.md"): return "records", "T0", "REC-CORE"
    if s.startswith("docs/research/") and s.endswith((".py",)): return "research", "T1", "RES-SCRIPT"
    if s.startswith("docs/research/") or s.startswith("research/") and s.endswith((".md", ".csv")): return "research", "T1", "RES"
    if s.startswith(("research/", "data/", "sample_data/")) or s.endswith((".json", ".jsonl", ".csv", ".parquet", ".sqlite", ".db")): return "data", "T2", "DATA"
    if s.startswith(("config/", "configs/")): return "config", "T0", "CONF"
    if s.startswith((".github/", "docker/", "packaging/")) or s in ("Makefile", "pyproject.toml", "pytest.ini", ".pre-commit-config.yaml", "install.py", "CryptoBotPro.spec") or s.startswith("requirements"): return "build", "T1", "BUILD"
    if s.startswith(("build/", "dist/", ".venv", "__pycache__")) or "/__pycache__/" in s: return "generated", "T3", "GEN"
    if s.startswith((".cbp_state", ".cbp_state_challengers")): return "runtime_state", "T0", "STATE"
    if s.startswith("attic/"): return "attic", "T2", "ATTIC"
    if s.startswith("docs/"): return "docs", "T2", "DOC"
    return "other", "T2", "OTHER"
def gitset():
    t = subprocess.run(["git", "-C", str(ROOT), "ls-files", "-z"], capture_output=True).stdout.split(b"\0")
    m = set(subprocess.run(["git", "-C", str(ROOT), "ls-files", "-m", "-z"], capture_output=True).stdout.split(b"\0"))
    u = subprocess.run(["git", "-C", str(ROOT), "ls-files", "--others", "--exclude-standard", "-z"], capture_output=True).stdout.split(b"\0")
    for p in t:
        if p: yield p.decode(), ("tracked_modified" if p in m else "tracked_clean")
    for p in u:
        if p: yield p.decode(), "untracked"
def dirset(d):
    for dp, dns, fns in os.walk(ROOT / d):
        dns[:] = [x for x in dns if x != ".git"]
        for f in fns: yield str(Path(dp, f).relative_to(ROOT)), "ignored"
OUT.mkdir(parents=True, exist_ok=True); mf = OUT / "manifest.csv"; new = not mf.exists()
seen = set()
if not new:
    with open(mf) as fh: seen = {r["path"] for r in csv.DictReader(fh)}
n = 0
with open(mf, "a", newline="") as fh:
    w = csv.writer(fh)
    if new: w.writerow(["path", "git_status", "bytes", "sha256", "lines", "area", "tier", "checklist", "depth", "examiner", "date", "finding_ids"])
    for p, st in (gitset() if SET == "git" else dirset(SET)):
        if p in seen or p.startswith(str(OUT.relative_to(ROOT))): continue
        fp = ROOT / p
        if not fp.is_file() or fp.is_symlink():
            w.writerow([p, st + ("_symlink" if fp.is_symlink() else "_missing"), "", "", "", *classify(p), "not_examined", "", "", ""]); n += 1; continue
        area, tier, cl = classify(p); size = fp.stat().st_size
        if cl == "SECRET": w.writerow([p, st, size, "NOT_OPENED", "", area, tier, cl, "not_examined", "", "", ""]); n += 1; continue
        h = hashlib.sha256(); lines = 0
        with open(fp, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""): h.update(chunk); lines += chunk.count(b"\n")
        w.writerow([p, st, size, h.hexdigest(), lines, area, tier, cl, "not_examined", "", "", ""]); n += 1
print(f"{SET}: {n} rows appended to {mf}")
