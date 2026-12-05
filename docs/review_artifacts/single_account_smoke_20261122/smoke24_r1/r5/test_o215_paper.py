"""R4 regressions: O-215 atomic rule publication and owner option A (paper-subject challenge).
Offline only; never touches /etc/polkit-1, systemd or pkcheck."""
import contextlib
import io
import os
import re
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import publish_rule as pr
import r2_guard as guard
import stage2_verify as v

HERE = Path(__file__).resolve().parent
SIX = __import__("json").loads((HERE / "drill_unit_manifest_sm261129d01.json").read_bytes())["stop_operands"]
RULE = HERE / "49-cbp-smoke-sm261129d01-stop.rules"
ME = (os.getuid(), os.getgid())


class Matrix(unittest.TestCase):
    def test_only_six_paper_stops_relaxed_and_36_stop_rows_unchanged(self):
        rows = list(v.matrix(SIX))
        self.assertEqual(len(rows), 42)
        paper = [r for r in rows if r[0] == "paper"]
        self.assertEqual(paper, [("paper", u, "stop", "nonauthorized") for u in SIX])
        stop = [r for r in rows if r[0] == "stop"]
        expected = []
        for u in SIX:
            expected.append(("stop", u, "stop", "allow"))
            expected += [("stop", u, verb, "deny") for verb in ("start", "restart", None, "unknown")]
        expected += [("stop", u, "stop", "deny") for u in (v.CUT + ".timer", v.CUT + ".service", "ssh.service", None, "unknown")]
        expected.append(("stop", None, None, "deny"))
        self.assertEqual(stop, expected)  # exact r3 stop rows, order included
        self.assertFalse([r for r in stop if r[3] == "nonauthorized"])

    def probe(self, want, rc):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            v.probe("1,2,996", SIX[0], "stop", want, lambda *a: subprocess.CompletedProcess(a, rc))
        return out.getvalue()

    def test_paper_challenge_and_deny_pass_and_are_reported_distinctly(self):
        self.assertIn("rc=2 challenge (noninteractive nonauthorization)", self.probe("nonauthorized", 2))
        self.assertIn("rc=1 deny (noninteractive nonauthorization)", self.probe("nonauthorized", 1))

    def test_paper_allow_or_indeterminate_fails(self):
        for rc in (0, 3, 4, 126, 127, -9):
            with self.subTest(rc=rc), self.assertRaises(ValueError):
                self.probe("nonauthorized", rc)

    def test_stop_rows_stay_strict(self):
        for want, bad in (("deny", (0, 2, 3, 127)), ("allow", (1, 2, 3, 127))):
            for rc in bad:
                with self.subTest(want=want, rc=rc), self.assertRaises(ValueError):
                    self.probe(want, rc)

    def test_r3_strict_matrix_fails_the_observed_host_answer(self):
        # Failing-before: r3 expected "deny" for paper rows; the host returned rc 2 on 2026-11-29.
        with self.assertRaises(ValueError):
            self.probe("deny", 2)


class Publication(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(dir=HERE))
        self.addCleanup(lambda: [p.unlink() for p in self.tmp.iterdir()] and None or self.tmp.rmdir())
        self.dest = self.tmp / RULE.name
        self.data = RULE.read_bytes()

    def leftovers(self):
        return sorted(p.name for p in self.tmp.iterdir() if p.name.startswith(pr.TEMP_PREFIX))

    def test_old_file_new_exposed_watched_name_at_0600(self):
        # Failing-before for O-215: drill_lib.sh file_new creates the watched name before chmod 0644.
        lib = (HERE / "drill_lib.sh").read_text()
        body = re.search(r"^file_new\(\)\{.*?^\s*local fp;.*?\}\n", lib, re.S | re.M).group(0)
        log = self.tmp / "modes.log"
        script = (body + 'led(){ :; }; guard(){ echo r2:x; }; die(){ exit 3; }\n'
                  f'chmod(){{ stat -c %a "$2" >> "{log}"; command chmod "$@"; }}\n'
                  f'chown(){{ :; }}\nfile_new "{RULE}" "{self.dest}" x x 0644\n')
        subprocess.run(["/bin/bash", "-c", script], check=True)
        self.assertEqual(log.read_text().split(), ["600"])
        log.unlink()

    def test_name_first_visible_complete_0644_and_single_link(self):
        seen = []
        real = os.link
        def observe(src, dst, **kw):
            self.assertFalse(os.path.lexists(dst))
            s = os.lstat(src)
            seen.append((stat.S_IMODE(s.st_mode), Path(src).read_bytes() == self.data, Path(src).name.endswith(".rules")))
            return real(src, dst, **kw)
        with patch.object(pr.os, "link", side_effect=observe), contextlib.redirect_stdout(io.StringIO()):
            pr.publish(RULE, self.dest, ME)
        self.assertEqual(seen, [(0o644, True, False)])
        s = self.dest.lstat()
        self.assertEqual((stat.S_IMODE(s.st_mode), s.st_nlink, self.dest.read_bytes()), (0o644, 1, self.data))
        self.assertEqual(self.leftovers(), [])

    def test_wrong_bytes_or_existing_name_refused_without_writes(self):
        bad = self.tmp / "bad.rules"
        bad.write_bytes(b"polkit.addRule(function(){return polkit.Result.YES;});\n")
        with self.assertRaises(pr.Stop):
            pr.publish(bad, self.dest, ME)
        bad.unlink()
        os.symlink("/nonexistent", self.dest)
        with self.assertRaises(pr.Stop):
            pr.publish(RULE, self.dest, ME)
        self.assertTrue(self.dest.is_symlink())
        self.dest.unlink()
        self.assertEqual(sorted(p.name for p in self.tmp.iterdir()), [])

    def test_racing_name_is_not_replaced_and_temp_removed(self):
        real = os.link
        def race(src, dst, **kw):
            Path(dst).write_bytes(b"foreign\n")
            return real(src, dst, **kw)
        with patch.object(pr.os, "link", side_effect=race), self.assertRaises(FileExistsError):
            pr.publish(RULE, self.dest, ME)
        self.assertEqual(self.dest.read_bytes(), b"foreign\n")
        self.assertEqual(self.leftovers(), [])

    def test_failure_before_link_leaves_nothing(self):
        with patch.object(pr.os, "fchmod", side_effect=PermissionError(1, "x")), self.assertRaises(PermissionError):
            pr.publish(RULE, self.dest, ME)
        self.assertFalse(os.path.lexists(self.dest))
        self.assertEqual(self.leftovers(), [])

    def test_post_link_drift_is_preserved_not_deleted(self):
        real = os.link
        def drift(src, dst, **kw):
            real(src, dst, **kw)
            os.chmod(dst, 0o600)
        with patch.object(pr.os, "link", side_effect=drift), self.assertRaises(pr.Stop):
            pr.publish(RULE, self.dest, ME)
        self.assertTrue(self.dest.exists())  # left for ledger rollback, never removed here
        self.assertEqual(self.leftovers(), [])

    def test_cli_refuses_other_destinations(self):
        r = subprocess.run(["/usr/bin/env", "python3", "-IB", str(HERE / "publish_rule.py"), str(RULE), str(self.dest)],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 3)
        self.assertFalse(os.path.lexists(self.dest))


class Integration(unittest.TestCase):
    def test_stage2_uses_atomic_publisher_with_unchanged_ledger_pairing(self):
        s = (HERE / "stage2_units_policy.sh").read_text()
        self.assertNotIn('file_new "$RULE" "$RULE_DEST"', s)
        self.assertEqual(s.count('publish_rule_new "$RULE" "$RULE_DEST"\n'), 1)
        fn = re.search(r"^publish_rule_new\(\)\{.*?\}\n", s, re.S | re.M).group(0)
        order = [fn.index(x) for x in ('|| die "refusing to overwrite', 'led intent "$2" file',
                                       'publish_rule.py', 'guard fp "$2"', 'led file "$2"')]
        self.assertEqual(order, sorted(order))
        self.assertLess(s.index('publish_rule_new "$RULE"'), s.index('verify disk "$MAN" "$RULE_DEST"'))
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            led = Path(tmp) / "l.tsv"
            led.write_text(f"t\tledger\t{led}\tR3\nt\tintent\t{pr.DEST}\tfile\nt\tfile\t{pr.DEST}\tr2:{'a'*64}\n")
            _, intents, receipts = guard.paired(led)
            self.assertEqual(intents[("path", str(pr.DEST))], "file")
            self.assertIn(("path", str(pr.DEST)), receipts)

    def test_only_rule_step_changed_and_destination_matches_lib(self):
        lib = (HERE / "drill_lib.sh").read_text()
        self.assertIn("REL=$RR_REL\n", lib)   # r5: from the pinned run record (test_r5_record_port)
        self.assertIn("RULE_DEST=/etc/polkit-1/rules.d/49-cbp-smoke-$REL-stop.rules\n", lib)
        self.assertEqual(pr.DEST.name, RULE.name)
        self.assertEqual(pr.RULE_HASH, __import__("hashlib").sha256(RULE.read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()
