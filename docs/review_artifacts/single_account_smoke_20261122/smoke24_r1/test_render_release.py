"""Tests for render_release.py (24 h assignment item 5: deployment artifacts rendered from the run record).
1. The drill record renders the accepted R4 manifest and rule byte for byte.
2. A smoke24 record renders a complete, internally consistent set with no drill literal left, and differs from the
   drill set only in release-specific values.
3. Bad names, bad provenance, unpinned or mismatched packages, and existing output files are refused.
Run (umask 022): python3 -B test_render_release.py [R4_PACKET_DIR]"""
import hashlib, importlib.util, json, os, re, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
R4 = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parent / "drill_sm261129d01_inactive_recovery_r4"
TOOL = HERE / "render_release.py"
spec = importlib.util.spec_from_file_location("render_release", TOOL)
rr = importlib.util.module_from_spec(spec); spec.loader.exec_module(rr)
run_record = rr.run_record
REC = HERE / "run_record_sm261129d01.json"; SHA = hashlib.sha256(REC.read_bytes()).hexdigest()
PROV = HERE / "provenance_sm261129d01.json"
MAN, RULE = "drill_unit_manifest_sm261129d01.json", "49-cbp-smoke-sm261129d01-stop.rules"
results = []


def check(name, ok, detail=""):
    results.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


def cli(*args):
    return subprocess.run([sys.executable, "-I", "-B", str(TOOL), *map(str, args)], capture_output=True, text=True)


def pinned(obj, td, name="r.json"):
    raw = (json.dumps(obj, indent=1, sort_keys=True) + "\n").encode()
    p = Path(td) / name; p.write_bytes(raw)
    return p, hashlib.sha256(raw).hexdigest()


# 1. Drill: byte reproduction of the accepted R4 artifacts
r = cli("check", REC, SHA, PROV, R4)
check("drill record: check against the R4 packet passes (exit 0)", r.returncode == 0, r.stderr)
drill = rr.render(run_record.load(REC, SHA), rr.load_provenance(PROV))
check("drill manifest bytes = R4 manifest (4a729e0c...)", drill[MAN] == (R4 / MAN).read_bytes()
      and hashlib.sha256(drill[MAN]).hexdigest().startswith("4a729e0c"))
check("drill rule bytes = R4 rule (8bcfbbee...)", drill[RULE] == (R4 / RULE).read_bytes()
      and hashlib.sha256(drill[RULE]).hexdigest().startswith("8bcfbbee"))
with tempfile.TemporaryDirectory() as td:
    r = cli("render", REC, SHA, PROV, td)
    check("render writes exactly the two files, mode 0644, = R4 bytes", r.returncode == 0
          and sorted(os.listdir(td)) == sorted([MAN, RULE])
          and all((Path(td) / n).read_bytes() == (R4 / n).read_bytes() for n in (MAN, RULE))
          and all(os.stat(Path(td) / n).st_mode & 0o777 == 0o644 for n in (MAN, RULE)),
          r.stdout + r.stderr)
    before = {n: (Path(td) / n).read_bytes() for n in (MAN, RULE)}
    r = cli("render", REC, SHA, PROV, td)
    check("render refuses to overwrite an existing file (exit 3), bytes unchanged",
          r.returncode == 3 and all((Path(td) / n).read_bytes() == before[n] for n in (MAN, RULE)))
check("rendering is deterministic", rr.render(run_record.load(REC, SHA), rr.load_provenance(PROV)) == drill)


# 2. smoke24: a complete set for the new release, nothing left of the drill
def smoke24(o, a=1797000000, rel="sm261207s01"):
    o.update(kind="smoke24", release=rel)
    o["times"] = {"staging_cutoff": a - 7200, "prearm_check_from": a - 1800, "arm_from": a - 900, "arm_until": a - 60,
                  "anchor": a, "cutoff": a + 86280}
    o["artifacts"] = {"manifest": {"file": f"smoke24_unit_manifest_{rel}.json", "sha256": "0" * 64},
                      "rule": {"file": f"49-cbp-smoke-{rel}-stop.rules", "sha256": "0" * 64}}
    o["journal"] = {"ledger": f"/root/cbp-smoke24-{rel}-ledger.tsv", "receipt": f"/root/cbp-smoke24-{rel}-receipt.log"}


with tempfile.TemporaryDirectory() as td:
    o = json.loads(REC.read_text()); smoke24(o)
    p, s = pinned(o, td)
    rec24 = run_record.load(p, s); out = rr.render(rec24, rr.load_provenance(PROV)); d = rec24["derived"]
    M24, R24 = "smoke24_unit_manifest_sm261207s01.json", "49-cbp-smoke-sm261207s01-stop.rules"
    check("smoke24 renders the two artifacts under the record's names", sorted(out) == sorted([M24, R24]))
    allbytes = b"".join(out.values())
    check("no drill literal left (release, cutoff time, drill status, 'drill')", all(x not in allbytes for x in
          (b"sm261129d01", b"2026-11-30", b"2026-11-29", b"DRILL", b"drill")))
    check("no unfilled template marker", b"@" not in allbytes)
    m = json.loads(out[M24])
    check("manifest: 14 files, each sha256 = its text, sorted, root:root 0644",
          len(m["files"]) == 14 and all(hashlib.sha256(f["utf8"].encode()).hexdigest() == f["sha256"] for f in m["files"])
          and [f["path"] for f in m["files"]] == sorted(f["path"] for f in m["files"])
          and all((f["owner"], f["mode"]) == ("root:root", "0644") for f in m["files"]))
    check("manifest metadata = record (release, users, times, operands, drop-in dirs, status)",
          m["release"] == "sm261207s01" and m["service_user"] == "cbp-ga-paper" and m["stop_user"] == "cbp-smoke-stop"
          and m["anchor_utc"] == d["anchor_utc"] and m["cutoff_utc"] == d["cutoff_utc"]
          and m["outer_limit_utc"] == d["outer_limit_utc"] and m["stop_operands"] == d["six"]
          and m["dropin_directories"] == [f"/etc/systemd/system/{u}.d" for u in d["six"]]
          and m["status"] == "OFFLINE_SMOKE24_CANDIDATE_NOT_AUTHORIZED_FOR_INSTALL_OR_START")
    texts = {f["path"].rsplit("/", 1)[1] if not f["path"].endswith(".conf") else f["path"]: f["utf8"] for f in m["files"]}
    check("cutoff timer OnCalendar = record cutoff (anchor + 23 h 58 min)",
          f"OnCalendar={d['cutoff_calendar']}\n" in texts[d["cutoff_timer"]] and d["cutoff_calendar"] == run_record.utc(1797000000 + 86280))
    check("cutoff service stops exactly the six, as the stop account",
          texts[d["cutoff_service"]].count("ExecStart=") == 1 and
          re.search(r"stop -- (.+)\n", texts[d["cutoff_service"]]).group(1).split() == d["six"]
          and "User=cbp-smoke-stop\n" in texts[d["cutoff_service"]])
    units_in_rule = re.findall(r'^        "([^"]+)"', out[R24].decode(), re.M)
    check("rule allows exactly the six, stop verb only, stop account only",
          units_in_rule == d["six"] and 'subject.user !== "cbp-smoke-stop"' in out[R24].decode()
          and 'action.lookup("verb") === "stop"' in out[R24].decode())
    # structural identity: mapping the smoke24 values back to the drill's gives the drill's bytes, except the fields
    # that are meant to differ (status, kind word, times)
    dd = run_record.load(REC, SHA)["derived"]

    def back(b):
        t = b.decode()
        for new, old in ((d["cutoff_calendar"], dd["cutoff_calendar"]), (d["anchor_utc"], dd["anchor_utc"]),
                         (d["cutoff_utc"], dd["cutoff_utc"]), (d["outer_limit_utc"], dd["outer_limit_utc"]),
                         ("OFFLINE_SMOKE24_", "OFFLINE_DRILL_"), ("CryptKeep 24 h smoke ", "CryptKeep drill "),
                         ("sm261207s01", "sm261129d01")):
            t = t.replace(new, old)
        return t
    mb = json.loads(back(out[M24]))
    for f in mb["files"]:            # file hashes follow their texts
        f["sha256"] = hashlib.sha256(f["utf8"].encode()).hexdigest()
    check("smoke24 set differs from the drill set only in release-specific values",
          (json.dumps(mb, indent=2) + "\n").encode() == (R4 / MAN).read_bytes() and back(out[R24]).encode() == (R4 / RULE).read_bytes())
    r = cli("check", p, s, PROV, td)
    check("placeholder-pinned smoke24 record: check refuses (exit 3) until the real hashes are pinned", r.returncode == 3)
    r = cli("render", p, s, PROV, td)
    check("render reports the hashes as NOT the record pin", r.returncode == 0 and r.stdout.count("NOT the record pin") == 2)
    o["artifacts"]["manifest"]["sha256"] = hashlib.sha256(out[M24]).hexdigest()
    o["artifacts"]["rule"]["sha256"] = hashlib.sha256(out[R24]).hexdigest()
    p2, s2 = pinned(o, td, "final.json")
    r = cli("check", p2, s2, PROV, td)
    check("after pinning the rendered hashes, check passes against the rendered package", r.returncode == 0, r.stderr)
    (Path(td) / R24).write_bytes(out[R24] + b"\n")
    r = cli("check", p2, s2, PROV, td)
    check("check refuses a package file that differs from the render", r.returncode == 3 and "package bytes" in r.stderr)
    os.unlink(Path(td) / R24)
    r = cli("check", p2, s2, PROV, td)
    check("check refuses a missing package file", r.returncode == 3 and "missing" in r.stderr)


# 3. Refusals
def refused_record(name, mutate):
    with tempfile.TemporaryDirectory() as td:
        o = json.loads(REC.read_text()); mutate(o); p, s = pinned(o, td)
        try:
            rr.render(run_record.load(p, s), rr.load_provenance(PROV)); check(name, False, "accepted")
        except (rr.RenderError, run_record.RecordError):
            check(name, True)


refused_record("rule file name not derived from the release", lambda o: o["artifacts"]["rule"].update(file="49-other-stop.rules"))
refused_record("manifest file name not '<kind>_unit_manifest_<release>.json'",
               lambda o: o["artifacts"]["manifest"].update(file="smoke24_unit_manifest_sm261129d01.json"))
refused_record("smoke24 record keeping the drill's artifact names",
               lambda o: (smoke24(o), o["artifacts"].update(manifest={"file": MAN, "sha256": "0" * 64})))


def refused_prov(name, mutate):
    with tempfile.TemporaryDirectory() as td:
        if isinstance(mutate, bytes):
            raw = mutate
        else:
            o = json.loads(PROV.read_text()); mutate(o); raw = json.dumps(o).encode()
        p = Path(td) / "prov.json"; p.write_bytes(raw)
        try:
            rr.load_provenance(p); check(name, False, "accepted")
        except rr.RenderError:
            check(name, True)


refused_prov("provenance: extra key", lambda o: o.update(extra=1))
refused_prov("provenance: missing key", lambda o: o.pop("identity_delta"))
refused_prov("provenance: short base commit", lambda o: o.update(base_commit="109177b0"))
refused_prov("provenance: no patches", lambda o: o.update(patches={}))
refused_prov("provenance: patch name not *.patch", lambda o: o["patches"].update({"x.sh": "0" * 64}))
refused_prov("provenance: patch hash not sha256", lambda o: o["patches"].update({"smoke.patch": "abc"}))
refused_prov("provenance: duplicate key", b'{"base_commit": "a", "base_commit": "b"}')
refused_prov("provenance: control character in identity_delta", lambda o: o.update(identity_delta="x\ny"))
r = cli("check", REC, "1" * 64, PROV, R4)
check("mismatched record hash: exit 3, nothing printed", r.returncode == 3 and r.stdout == "")
try:
    rr.fill("x @NOPE@", {}); check("a template marker left unfilled is refused", False)
except rr.RenderError:
    check("a template marker left unfilled is refused", True)
print(f"{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)
