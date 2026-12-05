"""Traceability checker for docs/audit findings (stdlib + git only). Usage: python3 -B docs/audit/validate_findings.py FILE.jsonl
Checks: required fields and allowed values (finding.schema.json, subset of JSON Schema used there); each location's file exists
at the stated commit with the stated SHA-256 and has the stated lines; evidence files match docs/audit/evidence/<id>/SHA256SUMS.
It checks traceability, not correctness."""
import hashlib, json, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((Path(__file__).parent / "finding.schema.json").read_text())

def schema_errors(obj, sch, where="record"):
    errs = []
    if "enum" in sch and obj not in sch["enum"]: errs.append(f"{where}: {obj!r} not in {sch['enum']}")
    t = sch.get("type")
    if t == "object":
        if not isinstance(obj, dict): return [f"{where}: not an object"]
        for k in sch.get("required", []):
            if k not in obj: errs.append(f"{where}: missing {k}")
        for k, v in obj.items():
            if k in sch.get("properties", {}): errs += schema_errors(v, sch["properties"][k], f"{where}.{k}")
    elif t == "array":
        if not isinstance(obj, list): return [f"{where}: not an array"]
        if len(obj) < sch.get("minItems", 0): errs.append(f"{where}: fewer than {sch['minItems']} items")
        for i, v in enumerate(obj): errs += schema_errors(v, sch.get("items", {}), f"{where}[{i}]")
    elif t == "string":
        if not isinstance(obj, str): errs.append(f"{where}: not a string")
        elif "pattern" in sch and not re.fullmatch(sch["pattern"], obj): errs.append(f"{where}: {obj!r} does not match {sch['pattern']}")
    elif t == "boolean" and not isinstance(obj, bool): errs.append(f"{where}: not a boolean")
    return errs

def blob(commit, path):
    r = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{path}"], capture_output=True)
    return r.stdout if r.returncode == 0 else None

def check(rec):
    errs = schema_errors(rec, SCHEMA)
    if errs: return errs
    for loc in rec["locations"]:
        data = blob(rec["commit"], loc["path"])
        if data is None: errs.append(f"{loc['path']}: not found at commit {rec['commit'][:12]}"); continue
        if hashlib.sha256(data).hexdigest() != loc["sha256"]: errs.append(f"{loc['path']}: SHA-256 differs at that commit")
        a, b = map(int, loc["lines"].split("-")); n = data.count(b"\n") + (0 if data.endswith(b"\n") else 1)
        if not (1 <= a <= b <= n): errs.append(f"{loc['path']}: lines {a}-{b} outside 1-{n}")
    ev = rec["reproduce"].get("evidence_files", [])
    if ev:
        d = ROOT / "docs/audit/evidence" / rec["id"]; sums = {}
        if (d / "SHA256SUMS").exists():
            for line in (d / "SHA256SUMS").read_text().splitlines():
                h, f = line.split(maxsplit=1); sums[f.strip().lstrip("*")] = h
        for f in ev:
            p = d / f
            if not p.exists(): errs.append(f"evidence {f}: missing")
            elif sums.get(f) != hashlib.sha256(p.read_bytes()).hexdigest(): errs.append(f"evidence {f}: not in SHA256SUMS or hash differs")
    return errs

def main(path):
    bad = 0; ids = set(); n = 0
    for i, line in enumerate(Path(path).read_text().splitlines(), 1):
        if not line.strip(): continue
        n += 1
        try: rec = json.loads(line)
        except json.JSONDecodeError as e: print(f"line {i}: invalid JSON: {e}"); bad += 1; continue
        errs = check(rec)
        if rec.get("id") in ids: errs.append("duplicate id")
        ids.add(rec.get("id"))
        for e in errs: print(f"line {i} {rec.get('id')}: {e}")
        bad += bool(errs)
    print(f"{n} records, {n - bad} pass, {bad} fail")
    return 1 if bad else 0

if __name__ == "__main__": sys.exit(main(sys.argv[1]))
