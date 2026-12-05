"""r5: the R4 scripts read the pinned run record instead of release literals (24 h assignment item 5).
1. Scope: only the listed files differ from R4 (b207ac4e); every R4 line removed held a drill literal or is one of the
   listed moves or item 6 changes; no added line holds one; no release literal is left in the record-driven scripts.
2. One record: run_record.py is a byte copy of the canonical ../a1/run_record.py; the packet's record is the drill
   record; with it every value equals the R4 literal it replaced.
3. Flow: in a copy whose record is a smoke24 record (artifacts rendered by ../render_release.py), the shell library
   and every Python module take the new values, and nothing of the drill remains in them.
4. Stops: an unpinned, doubly pinned or changed record stops the shell library and the Python modules.
Run: python3 -B test_r5_record_port.py R4_PACKET_DIR   (R4 = the accepted packet, SHA256SUMS b207ac4e...)"""
import difflib, hashlib, json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
R4 = Path(os.environ.get("R4_PACKET_DIR") or HERE.parent.parent / "drill_sm261129d01_inactive_recovery_r4")
CANON = HERE.parent / "a1" / "run_record.py"
DRILL_RECORD = HERE.parent / "run_record_sm261129d01.json"
RENDER = HERE.parent / "render_release.py"
PROV = HERE.parent / "provenance_sm261129d01.json"
CHANGED = {"drill_lib.sh", "stage3_prearm.sh", "stage2_units_policy.sh", "rollback_all.sh", "complete_inactive.sh",
           "recover_release.sh", "r2_guard.py", "publish_rule.py", "stage2_verify.py", "cutoff_proof.py",
           "test_o215_paper.py", "test_isolated_paths.py", "README.md", "SHA256SUMS",
           "retained_stage1.py", "seed_flat_position.py"}                                   # item 6
ADDED = {"run_record.py", "run_record.json", "release_params.py", "test_r5_record_port.py", "test_r5_record_port_output.txt",
         "stage1_reuse.sh", "stage1b_check.py", "test_stage1b.py", "test_stage1b_output.txt"}   # last four: item 6
RECORD_DRIVEN = ["drill_lib.sh", "stage3_prearm.sh", "stage2_units_policy.sh", "rollback_all.sh", "complete_inactive.sh",
                 "recover_release.sh", "r2_guard.py", "publish_rule.py", "stage2_verify.py", "cutoff_proof.py",
                 "seed_flat_position.py"]
LITERALS = ("sm261129d01", "cbp-ga-paper", "cbp-smoke-stop", "cbp-rs-a4653e91113030a802ec", "/srv/cryptkeep-smoke",
            "4a729e0cf581febb542b393e9a88a62f545fc855b4c3ef614ef2eee35dbaca4d",
            "8bcfbbee6458ab6732cde3a705c4ff65611cc6dc3007ce551de74a7b5495c42a",
            "1796039880", "1796036400", "2026-11-30 11:", "11:38-11:40", "recovery-r1")
# R4 lines removed without a literal on them: each is a move or the arm bound that now comes from the record.
MOVED = {
    ("stage2_verify.py", 'CUT = PREFIX + "-cutoff"'),                  # now after the record is loaded
    ("complete_inactive.sh", "    . ./drill_lib.sh"),                 # now before the Stage 2 call that uses $MANIFEST
    ("stage3_prearm.sh", '  [ "$now" -ge "$lower" ] && [ "$now" -lt "$((fire-600))" ]'),  # ARM_UNTIL (drill: = fire-600)
    ("drill_lib.sh", "RULE_DEST=/etc/polkit-1/rules.d/49-cbp-smoke-$REL-stop.rules"),  # unchanged line, re-anchored
    ("r2_guard.py", "    require(hashlib.sha256(raw).hexdigest() =="),   # first half of the wrapped manifest-hash check
}
# Item 6 (owner D4 option B): R4 lines replaced by the kind-dependent identity plan and Stage 1 variant. Each is
# reviewed as logic, not as a literal substitution; with the drill record the behaviour is R4's (R4 suite passes).
ITEM6 = {
    ("drill_lib.sh", '    grep -Fq \'recovery preflight OK; original receipts, identities and flat state are read-only\' "$RECEIPT"'),
    ("complete_inactive.sh", "    /bin/bash ./recover_release.sh"),                         # dispatch on record kind
    ("recover_release.sh", '[[ $# = 0 && $EUID = 0 ]] || die "staging identity"'),          # drill records only
    ("recover_release.sh", 'log "recovery preflight OK; original receipts, identities and flat state are read-only"'),
    ("r2_guard.py", '            require(name in (NAMES if target == "group" else NAMES[:2]), "unknown identity")'),
    ("r2_guard.py", '    expected = {(kind, n) for kind, names in (("user", NAMES[:2]), ("group", NAMES)) for n in names}'),
    ("r2_guard.py", '    require(actual == {key: receipts[key] for key in expected}, "staged identity receipt mismatch")'),
    ("r2_guard.py", "    for n in NAMES[:2]:"),
    ("stage2_verify.py", '    account_keys = {(kind, n) for kind, names in (("user", guard.NAMES[:2]), ("group", guard.NAMES))'),
    ("stage2_verify.py", '          sorted((kind, receipts[kind, n]) for kind, n in account_keys), "current account records")'),
    ("stage2_verify.py", "    for name in guard.NAMES[:2]:"),
    ("stage2_verify.py", "    for p in (ROOT, release.parent, state.parent):"),       # now inside the drill branch
    ("stage2_verify.py", '        check(p, "mkdir")'),
    ("seed_flat_position.py", "import os, sys"),                                     # adds re for the release check
}
NO_LITERAL_ALLOWED = {("publish_rule.py", "Port of the publication step in drill_sm261129d01_atomic_rule_only/rule_only.py (reviewed 2026-11-29),"),
                      ("drill_lib.sh", "RECOVERY_LOCK_DIR=/root/cbp-drill-$REL-arm64-isolated-incoming   # R4 drill recovery path only"),
                      ("recover_release.sh", "WH=$old/drill_${REL}_wheelhouse_arm64")}


def sh(code, cwd, env=None):
    base = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
    return subprocess.run(["/bin/bash", "-c", code], cwd=cwd, capture_output=True, text=True, timeout=30, env={**base, **(env or {})})


def py(code, cwd):
    return subprocess.run([sys.executable, "-I", "-B", "-c", code, str(cwd)], capture_output=True, text=True, timeout=30)


IMPORT = ('import importlib.util, sys, json; from pathlib import Path; d = Path(sys.argv[1])\n'
          'def load(n):\n    s = importlib.util.spec_from_file_location(n, d / (n + ".py")); m = importlib.util.module_from_spec(s); '
          's.loader.exec_module(m); return m\n')
LIB_VARS = "REL PAPER STOPU RS SMOKE_ROOT R S A RULE_DEST LEDGER RECEIPT STAGING_CUTOFF FIRE PREARM_CHECK_FROM ARM_FROM ARM_UNTIL MANIFEST MANIFEST_SHA RULE_FILE RULE_SHA CUTOFF_TIMER PREFIXES"


def lib_values(pkg):
    r = sh('. ./drill_lib.sh && for v in ' + LIB_VARS + '; do printf "%s=%s\\n" "$v" "${!v}"; done', pkg)
    return r, dict(l.split("=", 1) for l in r.stdout.splitlines()) if r.returncode == 0 else {}


PY_VALUES = IMPORT + '''
g = load("r2_guard"); p = load("publish_rule"); c = load("cutoff_proof"); v = load("stage2_verify")
print(json.dumps({"guard_prefix": list(g.PREFIX), "guard_names": list(g.NAMES), "rule_hash": p.RULE_HASH, "dest": str(p.DEST),
  "temp": p.TEMP_PREFIX, "cp_prefix": c.P, "cp_six": c.SIX, "cp_cut": c.CUT, "cp_timer": c.TIMER, "fire": c.FIRE_REALTIME,
  "outer": c.OUTER, "label": f"baseline {c.hm(c.FIRE_REALTIME-1200)}-{c.hm(c.FIRE_REALTIME-1080)} UTC",
  "v_prefix": v.PREFIX, "v_cut": v.CUT, "v_root": str(v.ROOT), "since": v.params.JOURNAL_SINCE, "stop": c.params.STOP}))
'''


def make_copy(td, record_obj=None, render=True):
    pkg = Path(td) / "pkg"; shutil.copytree(HERE, pkg)
    if record_obj is not None:
        raw = (json.dumps(record_obj, indent=1, sort_keys=True) + "\n").encode()
        rec = pkg / "run_record.json"; rec.write_bytes(raw)
        if render:
            for a in ("manifest", "rule"):
                old = pkg / record_obj["artifacts"][a]["file"]
                if old.exists():
                    old.unlink()
            out = subprocess.run([sys.executable, "-I", "-B", str(RENDER), "render", str(rec), hashlib.sha256(raw).hexdigest(), str(PROV), str(pkg)],
                                 capture_output=True, text=True, timeout=30)
            assert out.returncode == 0, out.stderr
    names = sorted(p.name for p in pkg.iterdir() if p.is_file() and p.name != "SHA256SUMS")
    (pkg / "SHA256SUMS").write_text("".join(f"{hashlib.sha256((pkg / n).read_bytes()).hexdigest()}  {n}\n" for n in names))
    return pkg


def smoke24_record():
    o = json.loads(DRILL_RECORD.read_text()); a = 1797000000; rel = "sm261207s01"
    o.update(kind="smoke24", release=rel)
    o["times"] = {"staging_cutoff": a - 7200, "prearm_check_from": a - 1800, "arm_from": a - 900, "arm_until": a - 60,
                  "anchor": a, "cutoff": a + 86280}
    o["artifacts"] = {"manifest": {"file": f"smoke24_unit_manifest_{rel}.json", "sha256": "0" * 64},
                      "rule": {"file": f"49-cbp-smoke-{rel}-stop.rules", "sha256": "0" * 64}}
    o["journal"] = {"ledger": f"/root/cbp-smoke24-{rel}-ledger.tsv", "receipt": f"/root/cbp-smoke24-{rel}-receipt.log"}
    return o


class Scope(unittest.TestCase):
    def test_only_listed_files_differ_from_r4(self):
        r4 = {p.name for p in R4.iterdir() if p.is_file()}
        here = {p.name for p in HERE.iterdir() if p.is_file()}
        self.assertEqual(here - r4, ADDED & here)
        self.assertTrue({"run_record.py", "run_record.json", "release_params.py", "test_r5_record_port.py"} <= here)
        self.assertEqual(r4 - here, set())
        differ = {n for n in r4 if (R4 / n).read_bytes() != (HERE / n).read_bytes()}
        self.assertEqual(differ, CHANGED)

    def test_removed_lines_held_literals_added_lines_hold_none(self):
        for name in RECORD_DRIVEN:
            old, new = (R4 / name).read_text().splitlines(), (HERE / name).read_text().splitlines()
            for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
                for line in old[i1:i2] if tag in ("replace", "delete") else []:
                    with self.subTest(file=name, removed=line):
                        self.assertTrue(any(x in line for x in LITERALS) or (name, line) in MOVED | ITEM6)
                for line in new[j1:j2] if tag in ("replace", "insert") else []:
                    with self.subTest(file=name, added=line):
                        self.assertFalse(any(x in line for x in LITERALS) and (name, line) not in NO_LITERAL_ALLOWED)

    def test_no_release_literal_left_in_record_driven_scripts(self):
        for name in RECORD_DRIVEN:
            for line in (HERE / name).read_text().splitlines():
                with self.subTest(file=name, line=line):
                    self.assertFalse(any(x in line for x in LITERALS) and (name, line) not in NO_LITERAL_ALLOWED)


class OneRecord(unittest.TestCase):
    def test_run_record_is_the_canonical_copy_and_record_is_the_drill_record(self):
        self.assertEqual((HERE / "run_record.py").read_bytes(), CANON.read_bytes())
        self.assertEqual((HERE / "run_record.json").read_bytes(), DRILL_RECORD.read_bytes())

    def test_drill_record_gives_every_replaced_r4_literal(self):
        r, v = lib_values(HERE)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual({k: v[k] for k in ("REL", "PAPER", "STOPU", "RS", "SMOKE_ROOT", "STAGING_CUTOFF", "FIRE", "PREARM_CHECK_FROM",
                                            "ARM_FROM", "ARM_UNTIL", "MANIFEST_SHA", "RULE_SHA", "MANIFEST", "RULE_FILE", "LEDGER", "RECEIPT")},
                         {"REL": "sm261129d01", "PAPER": "cbp-ga-paper", "STOPU": "cbp-smoke-stop", "RS": "cbp-rs-a4653e91113030a802ec",
                          "SMOKE_ROOT": "/srv/cryptkeep-smoke", "STAGING_CUTOFF": "1796036400", "FIRE": "1796039880",
                          "PREARM_CHECK_FROM": "1796037900",                       # 2026-11-30 11:25:00 UTC (R4 stage3_prearm)
                          "ARM_FROM": "1796038380",                                # 2026-11-30 11:33:00 UTC (R4 stage3_prearm)
                          "ARM_UNTIL": str(1796039880 - 600),                     # R4: now < fire-600
                          "MANIFEST_SHA": "4a729e0cf581febb542b393e9a88a62f545fc855b4c3ef614ef2eee35dbaca4d",
                          "RULE_SHA": "8bcfbbee6458ab6732cde3a705c4ff65611cc6dc3007ce551de74a7b5495c42a",
                          "MANIFEST": "drill_unit_manifest_sm261129d01.json", "RULE_FILE": "49-cbp-smoke-sm261129d01-stop.rules",
                          "LEDGER": "/root/cbp-drill-sm261129d01-recovery-r1-ledger.tsv",
                          "RECEIPT": "/root/cbp-drill-sm261129d01-recovery-r1-receipt.log"})
        out = py(PY_VALUES, HERE); self.assertEqual(out.returncode, 0, out.stderr); j = json.loads(out.stdout)
        self.assertEqual((j["guard_prefix"], j["guard_names"]), (["cbp-smoke-sm261129d01", "cbp-group-a-sm261129d01"],
                         ["cbp-ga-paper", "cbp-smoke-stop", "cbp-rs-a4653e91113030a802ec"]))
        self.assertEqual((j["dest"], j["temp"], j["rule_hash"][:8]),
                         ("/etc/polkit-1/rules.d/49-cbp-smoke-sm261129d01-stop.rules", ".cbp-smoke-sm261129d01-", "8bcfbbee"))
        self.assertEqual((j["cp_prefix"], j["fire"], j["outer"], j["label"], j["since"], j["stop"], j["v_prefix"], j["v_root"]),
                         ("cbp-smoke-sm261129d01", 1796039880, 1796040000, "baseline 11:38-11:40 UTC", "2026-11-30 11:25:00 UTC",
                          "cbp-smoke-stop", "cbp-smoke-sm261129d01", "/srv/cryptkeep-smoke"))


class Flow(unittest.TestCase):
    def test_smoke24_record_flows_to_shell_and_python_with_nothing_of_the_drill(self):
        o = smoke24_record()
        with tempfile.TemporaryDirectory() as td:          # render once with placeholder pins to learn the hashes
            pkg = make_copy(td, o)
            for a in ("manifest", "rule"):
                o["artifacts"][a]["sha256"] = hashlib.sha256((pkg / o["artifacts"][a]["file"]).read_bytes()).hexdigest()
        with tempfile.TemporaryDirectory() as td:
            pkg = make_copy(td, o)
            r, v = lib_values(pkg)
            self.assertEqual(r.returncode, 0, r.stderr)
            a = 1797000000
            self.assertEqual((v["REL"], v["R"], v["S"], v["A"], v["RULE_DEST"], v["FIRE"], v["STAGING_CUTOFF"], v["PREARM_CHECK_FROM"],
                              v["ARM_FROM"], v["ARM_UNTIL"], v["MANIFEST"], v["LEDGER"], v["CUTOFF_TIMER"], v["PREFIXES"]),
                             ("sm261207s01", "/srv/cryptkeep-smoke/releases/sm261207s01", "/srv/cryptkeep-smoke/state/sm261207s01",
                              "/srv/cryptkeep-smoke/state/sm261207s01/breakout-default-btc",
                              "/etc/polkit-1/rules.d/49-cbp-smoke-sm261207s01-stop.rules", str(a + 86280), str(a - 7200),
                              str(a - 1800), str(a - 900), str(a - 60), "smoke24_unit_manifest_sm261207s01.json",
                              "/root/cbp-smoke24-sm261207s01-ledger.tsv", "cbp-smoke-sm261207s01-cutoff.timer",
                              "cbp-smoke-sm261207s01 cbp-group-a-sm261207s01"))
            self.assertTrue(int(v["ARM_UNTIL"]) <= a, "smoke24 arming closes before the anchor")
            self.assertNotIn("sm261129d01", r.stdout)
            out = py(PY_VALUES, pkg); self.assertEqual(out.returncode, 0, out.stderr); j = json.loads(out.stdout)
            self.assertNotIn("sm261129d01", out.stdout)
            self.assertEqual((j["dest"], j["cp_cut"], j["fire"], j["v_cut"], j["rule_hash"]),
                             ("/etc/polkit-1/rules.d/49-cbp-smoke-sm261207s01-stop.rules", "cbp-smoke-sm261207s01-cutoff.service",
                              a + 86280, "cbp-smoke-sm261207s01-cutoff", o["artifacts"]["rule"]["sha256"]))
            self.assertEqual(j["guard_names"], ["cbp-ga-paper", "cbp-smoke-stop",       # item 6: plus the health account
                             "cbp-rs-" + hashlib.sha256(b"sm261207s01").hexdigest()[:20], "cbp-smoke-health"])
            self.assertNotEqual(j["guard_names"][2], "cbp-rs-a4653e91113030a802ec")
            # the rendered artifacts and the record agree, so the Stage 2 hash gate would accept them
            chk = subprocess.run([sys.executable, "-I", "-B", str(RENDER), "check", str(pkg / "run_record.json"),
                                  hashlib.sha256((pkg / "run_record.json").read_bytes()).hexdigest(), str(PROV), str(pkg)],
                                 capture_output=True, text=True)
            self.assertEqual(chk.returncode, 0, chk.stderr)


class Stops(unittest.TestCase):
    def check_stops(self, pkg):
        r, _ = lib_values(pkg)
        self.assertEqual((r.returncode, r.stdout), (3, ""))
        self.assertIn("STOP: run record", r.stderr)
        for mod in ("release_params", "r2_guard", "publish_rule", "cutoff_proof", "stage2_verify"):
            with self.subTest(module=mod):
                out = py(IMPORT + f'load("{mod}")', pkg)
                self.assertNotEqual(out.returncode, 0); self.assertIn("RecordError", out.stderr)

    def test_record_changed_after_pinning(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = make_copy(td)
            (pkg / "run_record.json").write_bytes((pkg / "run_record.json").read_bytes().replace(b"1796039880", b"1796039940"))
            self.check_stops(pkg)

    def test_record_not_pinned(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = make_copy(td); s = pkg / "SHA256SUMS"
            s.write_text("".join(l + "\n" for l in s.read_text().splitlines() if not l.endswith("  run_record.json")))
            self.check_stops(pkg)

    def test_record_pinned_twice(self):
        with tempfile.TemporaryDirectory() as td:
            pkg = make_copy(td); s = pkg / "SHA256SUMS"
            s.write_text(s.read_text() + "0" * 64 + "  run_record.json\n")
            self.check_stops(pkg)


if __name__ == "__main__":
    unittest.main(verbosity=2)
