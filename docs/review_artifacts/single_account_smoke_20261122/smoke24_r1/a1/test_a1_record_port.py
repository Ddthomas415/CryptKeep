"""Item 4 (A1 ported to the R4 isolated layout) and its use of the item-5 run record.
Uses the drill record and the real cutoff unit bytes from the accepted R4 manifest.
Run: python3 -B test_a1_record_port.py RECORD R4_PACKET_DIR ORIGINAL_A1_DIR"""
import contextlib, hashlib, importlib.util, io, json, re, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RECORD, R4, ORIG = (Path(a).resolve() for a in sys.argv[1:4])
SHA = hashlib.sha256(RECORD.read_bytes()).hexdigest()


def mod(name, path):
    s = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m


h = mod("smoke_health_new", HERE / "smoke_health.py"); rr = mod("run_record_t", HERE / "run_record.py")
rec = rr.load(RECORD, SHA); d = rec["derived"]; rel = rec["inputs"]["release"]
results = []


def check(name, ok, detail=""):
    results.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


P = h.paths(rec)
vals = [str(v) for k, v in P.items() if k not in ("units_dir", "critical_unit", "credential")]
check("every A1 path is under the R4 smoke root", all(v.startswith("/srv/cryptkeep-smoke/") or v == "/srv/cryptkeep-smoke" for v in vals), vals)
check("no legacy /srv/cryptkeep/ path", not any(v.startswith("/srv/cryptkeep/") for v in map(str, P.values())))
check("disk check on the smoke root's filesystem", str(P["disk_path"]) == "/srv/cryptkeep-smoke")
check("credential path from the health service name", str(P["credential"]) == f"/run/credentials/{d['health_units']['service']}/slack-webhook")

man = json.loads((R4 / rec["inputs"]["artifacts"]["manifest"]["file"]).read_text())
with tempfile.TemporaryDirectory() as td:
    units = Path(td)
    for f in man["files"]:
        if f["path"].endswith((d["cutoff_timer"], d["cutoff_service"])):
            (units / Path(f["path"]).name).write_text(f["utf8"])
    cutoff, six, timer, cutsvc, target = h.frozen_plan(rel, units, rec)
    check("frozen_plan on the accepted cutoff unit bytes matches the record", cutoff == rec["inputs"]["times"]["cutoff"] and six == d["six"])
    bad = json.loads(json.dumps(rec)); bad["inputs"]["times"]["cutoff"] += 60
    try:
        h.frozen_plan(rel, units, bad); check("installed units that differ from the record are refused", False)
    except ValueError:
        check("installed units that differ from the record are refused", True)

    new = subprocess.run([sys.executable, "-I", "-B", str(HERE / "render_health_units.py"), str(RECORD), SHA, str(units)],
                         capture_output=True, text=True)
    old = subprocess.run([sys.executable, "-I", "-B", str(ORIG / "render_health_units.py"), rel, str(units)], capture_output=True, text=True)
    check("both renderers run", new.returncode == 0 and old.returncode == 0, new.stderr + old.stderr)
    n, o = json.loads(new.stdout), json.loads(old.stdout)
    check("same four unit files", sorted(n) == sorted(o), (sorted(n), sorted(o)))
    exp = {k: v.replace("/srv/cryptkeep/", "/srv/cryptkeep-smoke/") for k, v in o.items()}
    svc = f"/etc/systemd/system/{d['health_units']['service']}"
    exp[svc] = exp[svc].replace(f"/bin/smoke_health.py check {rel}\n", f"/bin/smoke_health.py check {d['health_base']}/bin/run_record.json {SHA}\n")
    check("rendered bytes = original except the layout root and the pinned record argument", n == exp,
          [k for k in n if n.get(k) != exp.get(k)])
    bad_units = Path(td) / "bad"; bad_units.mkdir()
    for f in [x for x in units.iterdir() if x.is_file()]:
        (bad_units / f.name).write_text(f.read_text().replace(d["six"][0] + " ", ""))
    r = subprocess.run([sys.executable, "-I", "-B", str(HERE / "render_health_units.py"), str(RECORD), SHA, str(bad_units)], capture_output=True, text=True)
    check("renderer refuses a cutoff stop list that differs from the record", r.returncode != 0)

buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = h.main(["smoke_health.py", "check", str(RECORD), "0" * 64])
check("checker refuses a record whose bytes do not match the pinned hash (exit 3)", rc == 3 and "run_record" in buf.getvalue())
with contextlib.redirect_stdout(io.StringIO()):
    check("checker refuses the old RELEASE-only invocation (usage, exit 2)", h.main(["smoke_health.py", "check", rel]) == 2)

scripts = ["smoke_health.py", "render_health_units.py", "health_stage.sh", "health_rollback.sh", "supervision_order.sh", "run_record.py"]
hits = {s: [l for l in (HERE / s).read_text().splitlines() if re.search(r"sm261129d01|/srv/cryptkeep/|cbp-ga-paper|cbp-smoke-stop\b|cbp-smoke-health\b", l)
            and not l.lstrip().startswith("#")] for s in scripts}
check("no release, legacy-path or account literal in any A1 script", not any(hits.values()), {k: v for k, v in hits.items() if v})
print(f"{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)
