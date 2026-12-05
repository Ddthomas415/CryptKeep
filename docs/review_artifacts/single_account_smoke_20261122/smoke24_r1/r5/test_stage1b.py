"""Item 6 (owner D4 option B): the smoke24 Stage 1 variant's gates, offline.
Reuse gate: the drill's accounts are reused only if each row equals the drill's Stage 1 receipt and the account is
locked, nologin, without home and single-group; otherwise stop (no repair). Layout gate: the drill state must already
be root:root 0700 and the smoke root may hold only the drill's release and state. Identity gate: the new reader group
and health account equal their receipts; the reader group's only member is the health account. A smoke24 ledger
cannot claim the reused accounts as created. Only the drill's pinned rule may name a release identity. The drill
record keeps R4's identity plan. The entry script refuses a drill record and runs only under the staging lock.
Run: python3 -B test_stage1b.py   (beside ../render_release.py and ../provenance_sm261129d01.json)"""
import hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
RENDER, PROV = HERE.parent / "render_release.py", HERE.parent / "provenance_sm261129d01.json"
DRILL_RECORD = HERE.parent / "run_record_sm261129d01.json"
REL = "sm261207s01"
RS = "cbp-rs-" + hashlib.sha256(REL.encode()).hexdigest()[:20]
PAPER_ROW = ["cbp-ga-paper", "x", "990", "970", "", "/nonexistent", "/usr/sbin/nologin"]
STOP_ROW = ["cbp-smoke-stop", "x", "991", "971", "", "/nonexistent", "/usr/sbin/nologin"]
REUSED = [("passwd", PAPER_ROW), ("passwd", STOP_ROW), ("group", ["cbp-ga-paper", "x", "970", ""]),
          ("group", ["cbp-smoke-stop", "x", "971", ""])]
RECEIPTS = {("user", "cbp-ga-paper"): ":".join(PAPER_ROW), ("user", "cbp-smoke-stop"): ":".join(STOP_ROW),
            ("group", "cbp-ga-paper"): "cbp-ga-paper:x:970:", ("group", "cbp-smoke-stop"): "cbp-smoke-stop:x:971:"}


def smoke24_packet(td):
    o = json.loads(DRILL_RECORD.read_text()); a = 1797000000
    o.update(kind="smoke24", release=REL)
    o["times"] = {"staging_cutoff": a - 7200, "prearm_check_from": a - 1800, "arm_from": a - 900, "arm_until": a - 60,
                  "anchor": a, "cutoff": a + 86280}
    o["artifacts"] = {"manifest": {"file": f"smoke24_unit_manifest_{REL}.json", "sha256": "0" * 64},
                      "rule": {"file": f"49-cbp-smoke-{REL}-stop.rules", "sha256": "0" * 64}}
    o["journal"] = {"ledger": f"/root/cbp-smoke24-{REL}-ledger.tsv", "receipt": f"/root/cbp-smoke24-{REL}-receipt.log"}
    pkg = Path(td) / "pkg"; shutil.copytree(HERE, pkg)
    raw = (json.dumps(o, indent=1, sort_keys=True) + "\n").encode(); (pkg / "run_record.json").write_bytes(raw)
    out = subprocess.run([sys.executable, "-I", "-B", str(RENDER), "render", str(pkg / "run_record.json"),
                          hashlib.sha256(raw).hexdigest(), str(PROV), str(pkg)], capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    names = sorted(p.name for p in pkg.iterdir() if p.is_file() and p.name != "SHA256SUMS")
    (pkg / "SHA256SUMS").write_text("".join(f"{hashlib.sha256((pkg / n).read_bytes()).hexdigest()}  {n}\n" for n in names))
    return pkg


def load(pkg, name):
    spec = importlib.util.spec_from_file_location(f"{name}_{abs(hash(pkg))}", pkg / f"{name}.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


class Smoke24Gates(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.td = tempfile.mkdtemp(); cls.pkg = smoke24_packet(cls.td)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.td)

    def setUp(self):
        self.c = load(self.pkg, "stage1b_check")
        self.tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        root = self.tmp / "srv/cryptkeep-smoke"
        (root / "releases" / "sm261129d01").mkdir(parents=True); (root / "state" / "sm261129d01").mkdir(parents=True)
        (root / "state" / "sm261129d01").chmod(0o700)
        self.root = root
        self.rows = list(REUSED); self.status = {"cbp-ga-paper": "L", "cbp-smoke-stop": "L", "cbp-smoke-health": "L"}
        self.groups = {"cbp-ga-paper": "970", "cbp-smoke-stop": "971"}
        self.enterContext(patch.object(self.c.params, "ROOT", root))
        self.enterContext(patch.object(self.c.drill, "ROOT", root))
        self.enterContext(patch.object(self.c.guard, "safe_parent"))
        self.enterContext(patch.object(self.c.guard, "ids", side_effect=lambda: iter(self.rows)))
        self.enterContext(patch.object(self.c.guard, "command", side_effect=self.command))
        self.enterContext(patch.object(self.c.drill, "proven_stage1", return_value=(b"", {}, dict(RECEIPTS))))
        self.enterContext(patch("os.getuid", return_value=0))

    def command(self, exe, flag, name):
        if exe == "/usr/bin/passwd":
            return f"{name} {self.status[name]} 2026-11-28 0 -1 7 -1\n"
        if exe == "/usr/bin/id":
            return self.groups[name] + "\n"
        raise AssertionError(exe)

    def stops(self, fn, *args):
        with self.assertRaises(ValueError):
            fn(*args)

    def own_root(self):
        # the test tree is owned by this (root) test user; drill_tree_protected checks uid/gid 0
        return os.geteuid() == 0

    def test_identity_plan_for_smoke24(self):
        p = self.c.params
        self.assertEqual((p.KIND, p.CREATE_USERS, p.CREATE_GROUPS, p.REUSED_USERS, p.READER_GROUP),
                         ("smoke24", ("cbp-smoke-health",), (RS, "cbp-smoke-health"), ("cbp-ga-paper", "cbp-smoke-stop"), RS))
        self.assertEqual(self.c.guard.NAMES, ("cbp-ga-paper", "cbp-smoke-stop", RS, "cbp-smoke-health"))

    def test_preflight_passes_on_matching_reuse_and_protected_drill_state(self):
        if not self.own_root():
            self.skipTest("needs root for root-owned drill state")
        self.c.preflight()

    def test_reuse_refused_on_any_difference_no_repair(self):
        for label, change in [
            ("uid differs", lambda: self.rows.__setitem__(0, ("passwd", [*PAPER_ROW[:2], "992", *PAPER_ROW[3:]]))),
            ("shell is a login shell", lambda: self.rows.__setitem__(0, ("passwd", [*PAPER_ROW[:6], "/bin/bash"]))),
            ("home exists", lambda: self.rows.__setitem__(1, ("passwd", [*STOP_ROW[:5], "/home/x", STOP_ROW[6]]))),
            ("password not locked", lambda: self.status.__setitem__("cbp-smoke-stop", "P")),
            ("extra supplementary group", lambda: self.groups.__setitem__("cbp-ga-paper", "970 27")),
            ("group row differs", lambda: self.rows.__setitem__(2, ("group", ["cbp-ga-paper", "x", "970", "someone"]))),
            ("account missing", lambda: self.rows.pop(1)),
        ]:
            with self.subTest(label):
                self.setUp()
                change()
                self.stops(self.c.drill.reused_identities, self.c.guard, self.c.params.REUSED_USERS)

    def test_preflight_refuses_unprotected_drill_state(self):
        (self.root / "state" / "sm261129d01").chmod(0o750)
        self.stops(self.c.preflight)

    def test_preflight_refuses_extra_objects_and_existing_release(self):
        if not self.own_root():
            self.skipTest("needs root for root-owned drill state")
        for label, make in [("smoke root extra", lambda: (self.root / "other").mkdir()),
                            ("second release", lambda: (self.root / "releases" / "sm261130x01").mkdir()),
                            ("this release exists", lambda: (self.root / "state" / REL).mkdir())]:
            with self.subTest(label):
                self.setUp(); make(); self.stops(self.c.preflight)

    def test_preflight_refuses_existing_new_names(self):
        if not self.own_root():
            self.skipTest("needs root for root-owned drill state")
        for row in [("group", [RS, "x", "972", ""]), ("passwd", ["cbp-smoke-health", "x", "993", "973", "", "/nonexistent", "/usr/sbin/nologin"])]:
            with self.subTest(row[1][0]):
                self.setUp(); self.rows.append(row); self.stops(self.c.preflight)

    def ledger(self, rows):
        p = self.tmp / "ledger.tsv"
        lines = [f"t\tledger\t{p}\tR3"] + [f"t\t{k}\t{n}\t{v}" for k, n, v in rows]
        p.write_text("\n".join(lines) + "\n"); return p

    def created(self, members=None, health_groups=None):
        hrow = ["cbp-smoke-health", "x", "993", "973", "", "/nonexistent", "/usr/sbin/nologin"]
        rsrow = [RS, "x", "972", "cbp-smoke-health" if members is None else members]
        hg = ["cbp-smoke-health", "x", "973", ""]
        self.rows += [("passwd", hrow), ("group", rsrow), ("group", hg)]
        self.groups["cbp-smoke-health"] = health_groups or "973 972"
        return self.ledger([("intent", RS, "group"), ("intent", "cbp-smoke-health", "group"), ("intent", "cbp-smoke-health", "user"),
                            ("group", RS, ":".join(rsrow)), ("group", "cbp-smoke-health", ":".join(hg)),
                            ("user", "cbp-smoke-health", ":".join(hrow))])

    def test_identity_gate_passes_for_exact_creation(self):
        self.c.identities(self.created())

    def test_identity_gate_refuses_wrong_membership_or_groups(self):
        for label, kw in [("paper also in reader group", {"members": "cbp-smoke-health,cbp-ga-paper"}),
                          ("health missing from reader group", {"members": ""}),
                          ("health in an extra group", {"health_groups": "973 972 27"})]:
            with self.subTest(label):
                self.setUp(); self.stops(self.c.identities, self.created(**kw))

    def test_smoke24_ledger_cannot_claim_reused_accounts_as_created(self):
        p = self.ledger([("intent", "cbp-ga-paper", "user"), ("user", "cbp-ga-paper", ":".join(PAPER_ROW))])
        self.stops(self.c.guard.paired, p)

    def test_only_the_pinned_drill_rule_may_name_an_identity(self):
        g = self.c.guard
        drill = load(self.pkg, "retained_stage1")
        rule = self.tmp / "49-cbp-smoke-sm261129d01-stop.rules"
        good = (HERE / "49-cbp-smoke-sm261129d01-stop.rules").read_bytes()
        with patch.object(g, "_sibling", return_value=drill), patch.object(drill, "DRILL_RULE", str(rule)):
            rule.write_bytes(good)
            self.assertEqual(g.without_pinned_drill_rule([str(rule)]), [])
            self.assertEqual(g.without_pinned_drill_rule([str(rule), "/etc/sudoers"]), ["/etc/sudoers"])
            rule.write_bytes(good + b"// changed\n")
            self.assertEqual(g.without_pinned_drill_rule([str(rule)]), [str(rule)])


class DrillUnchangedAndEntry(unittest.TestCase):
    def test_drill_record_keeps_r4_identity_plan(self):
        p = load(HERE, "release_params")
        self.assertEqual((p.KIND, p.CREATE_USERS, p.CREATE_GROUPS, p.REUSED_USERS, p.IDENTITIES),
                         ("drill", ("cbp-ga-paper", "cbp-smoke-stop"), ("cbp-ga-paper", "cbp-smoke-stop", "cbp-rs-a4653e91113030a802ec"),
                          (), ("cbp-ga-paper", "cbp-smoke-stop", "cbp-rs-a4653e91113030a802ec")))

    def test_stage1b_check_refuses_a_drill_record(self):
        r = subprocess.run([sys.executable, "-I", "-B", str(HERE / "stage1b_check.py"), "preflight"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 3); self.assertIn("smoke24 record", r.stderr)

    def test_entry_refuses_drill_record_and_unlocked_runs_and_writes_nothing(self):
        env = {"PATH": "/usr/bin:/bin"}
        r = subprocess.run(["/bin/bash", str(HERE / "stage1_reuse.sh")], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 3); self.assertIn("staging identity", r.stderr)
        with tempfile.TemporaryDirectory() as td:
            pkg = smoke24_packet(td)
            r = subprocess.run(["/bin/bash", str(pkg / "stage1_reuse.sh")], capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 3)
            self.assertTrue(r.stderr.startswith("STOP:"), r.stderr)
            self.assertFalse(Path(f"/root/cbp-smoke24-{REL}-ledger.tsv").exists())

    def test_coordinator_dispatches_on_record_kind(self):
        text = (HERE / "complete_inactive.sh").read_text()
        self.assertIn('if [[ $RR_KIND == smoke24 ]]; then /bin/bash ./stage1_reuse.sh; else /bin/bash ./recover_release.sh; fi', text)
        self.assertIn('[[ $# = 0 && $EUID = 0 && $RR_KIND = drill ]]', (HERE / "recover_release.sh").read_text())


if __name__ == "__main__":
    unittest.main(verbosity=2)
