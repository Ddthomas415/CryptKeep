import contextlib
import io
import json
import os
from pathlib import Path
import stat
import subprocess as sp
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import rule_only as r


class Publication(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.TemporaryDirectory()
        self.addCleanup(self.work.cleanup)
        self.folder = Path(self.work.name)
        self.final = self.folder / "only-test.rules"
        self.data = b"exact temporary test contents\n"
        self.owner = (os.getuid(), os.getgid())
        self.output = self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def publish(self, before=lambda: None):
        return r.publish_rule(self.final, self.data, r.digest(self.data), before, self.owner)

    def test_first_visible_bytes_metadata_and_cleanup(self):
        def before():
            self.assertFalse(self.final.exists())
            temp, = self.folder.iterdir()
            self.assertFalse(temp.name.endswith(".rules"))
            found = temp.stat()
            self.assertEqual((found.st_uid, found.st_gid, stat.S_IMODE(found.st_mode)), (*self.owner, 0o644))
            self.assertEqual(temp.read_bytes(), self.data)
        with self.publish(before) as owned:
            self.assertEqual(self.final.read_bytes(), self.data)
            owned()
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_reject_wrong_contents_before_writing(self):
        with self.assertRaisesRegex(r.Stop, "wrong rule bytes"):
            with r.publish_rule(self.final, self.data, "0" * 64, lambda: None, self.owner):
                self.fail("published wrong bytes")
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_reject_starting_dangling_symlink(self):
        self.final.symlink_to("missing")
        with self.assertRaisesRegex(r.Stop, "already exists"):
            with self.publish():
                self.fail("replaced symlink")
        self.assertEqual(os.readlink(self.final), "missing")

    def test_racing_file_is_not_overwritten_or_cleaned(self):
        with self.assertRaises(r.Stop):
            with self.publish(lambda: self.final.write_bytes(b"foreign")):
                self.fail("published over foreign file")
        self.assertEqual(self.final.read_bytes(), b"foreign")
        self.assertEqual(list(self.folder.iterdir()), [self.final])

    def test_exception_or_interruption_removes_owned_rule(self):
        with self.assertRaisesRegex(r.Stop, "interrupted"):
            with self.publish():
                self.assertTrue(self.final.exists())
                with patch.object(r, "INTERRUPTED", True):
                    r.check_time(float("inf"))
        self.assertEqual(list(self.folder.iterdir()), [])
        self.assertTrue(json.loads(self.output.getvalue().splitlines()[-1])["clean"])

    def test_replaced_or_mutated_final_is_preserved(self):
        for original_inode in (True, False):
            with self.subTest(original_inode=original_inode):
                with self.assertRaisesRegex(r.Stop, "cleanup unverified"):
                    with self.publish() as owned:
                        if not original_inode:
                            self.final.unlink()
                        self.final.write_bytes(b"foreign")
                        with self.assertRaises(r.Stop):
                            owned()
                self.assertEqual(self.final.read_bytes(), b"foreign")
                self.assertEqual(list(self.folder.iterdir()), [self.final])
                self.final.unlink()


class Probes(unittest.TestCase):
    TOKEN = "14,39,995"
    ROW = ("stop", "expected.service", "stop", "allow")
    BASE = SimpleNamespace(BUS="org.freedesktop.systemd1", subject=lambda *args: Probes.TOKEN)
    SUBJECTS = {"stop": (SimpleNamespace(pid=14), 995, TOKEN)}

    def test_exact_noninteractive_argv_expected_results_and_output_redaction(self):
        for rc, want, ok in ((0, "allow", True), (1, "deny", True), (2, "deny", False),
                             (2, "allow", False), (127, "deny", False)):
            with self.subTest(rc=rc, want=want):
                reply = {"type":"(bba{ss})", "data":[[rc == 0, rc == 2,
                    {"polkit.dismissed":"false", "private":"do-not-log"}]]}
                proc = sp.CompletedProcess([], 1 if rc == 127 else 0, json.dumps(reply),
                                           "credential-like text\n" if rc == 127 else "")
                with patch.object(r, "command", return_value=proc) as cmd, contextlib.redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(r.probe(self.BASE, self.SUBJECTS, ":1.20", (*self.ROW[:3], want),
                                             6, "matrix"), (rc, ok))
                self.assertEqual(cmd.call_args.args[0], ["/usr/bin/busctl", "--system", "--no-pager",
                    "--auto-start=no", "--allow-interactive-authorization=no", "--json=short", "call",
                    ":1.20", "/org/freedesktop/PolicyKit1/Authority", "org.freedesktop.PolicyKit1.Authority",
                    "CheckAuthorization", "(sa{sv})sa{ss}us", "unix-process", "3", "pid", "u", "14",
                    "start-time", "t", "39", "uid", "i", "995", "org.freedesktop.systemd1.manage-units",
                    "2", "unit", "expected.service", "verb", "stop", "0", ""])
                record = json.loads(out.getvalue())
                if not ok:
                    projected = json.loads(record["stdout"][0])
                    self.assertEqual(projected["data"][0][2], {"polkit.dismissed":"false"})
                    self.assertEqual(projected["redacted_fields"], 1)
                    self.assertEqual(record["stderr"], ["[redacted diagnostic line]"] if rc == 127 else [])
                self.assertNotIn("private", out.getvalue())

    def test_invalid_authority_reply_never_passes(self):
        for body in ("{}", '{"type":"(bba{ss})","data":[[1,false,{}]]}',
                     '{"type":"(bba{ss})","data":[[true,true,{}]]}',
                     '{"type":"(bba{ss})","data":[[false,false,{"polkit.dismissed":"true"}]]}'):
            self.assertEqual(r.result_status(sp.CompletedProcess([], 0, body, "")), 127)

    def test_timeout_preserves_redacted_both_streams(self):
        exc = sp.TimeoutExpired([], 1, output=b"secret\n", stderr=b"Not authorized.\nother")
        with patch.object(r, "command", side_effect=exc), contextlib.redirect_stdout(io.StringIO()) as out:
            with self.assertRaisesRegex(r.Stop, "did not finish"):
                r.probe(self.BASE, self.SUBJECTS, ":1.20", self.ROW, 6, "matrix")
        record = json.loads(out.getvalue())
        self.assertEqual(record["stdout"], ["[redacted diagnostic line]"])
        self.assertEqual(record["stderr"], ["Not authorized.", "[redacted diagnostic line]"])


class Attempt(unittest.TestCase):
    def test_required_matrix_and_cleanup_controls(self):
        for outcome in ("pass", "paper_challenge", "unload_unproven"):
            with self.subTest(outcome=outcome), tempfile.TemporaryDirectory() as tmp, contextlib.ExitStack() as stack:
                root = Path(tmp)
                for part in ("lock", "rules", "shared", "packet"):
                    (root / part).mkdir()
                dest = root / "rules" / r.NAME
                data = b"synthetic fixture\n"
                (root / "packet" / r.NAME).write_bytes(data)
                (root / "packet" / f"drill_unit_manifest_{r.REL}.json").write_text(json.dumps({
                    "stop_operands": ["synthetic.service"], "stop_user": "cbp-smoke-stop",
                    "service_user": "cbp-ga-paper",
                }))
                def patch_attr(name, value):
                    stack.enter_context(patch.object(r, name, value))
                for name, part in (("LOCK","lock"), ("RULES","rules"), ("SHARED","shared"), ("PACKET","packet")):
                    patch_attr(name, root / part)
                patch_attr("RULE_HASH", r.digest(data))
                patch_attr("secure_dir", lambda p: None)
                patch_attr("namespace_clear", lambda t: None)
                patch_attr("authority", lambda *a: "same authority")
                stack.enter_context(patch.object(r.os, "geteuid", return_value=0))
                stack.enter_context(patch.object(r.socket, "gethostname", return_value="ubuntu-4gb-nbg1-3"))
                stack.enter_context(patch.object(r.time, "time", return_value=1796036000))
                stack.enter_context(patch.object(r.time, "sleep"))
                stack.callback(os.chdir, os.getcwd())
                fake_rows = [("stop", "synthetic.service", "stop", "allow")] * 6
                fake_rows += [("paper", "synthetic.service", "stop", "deny")] * 36
                patch_attr("load_r3", lambda deadline: SimpleNamespace(matrix=lambda units: fake_rows, subject=lambda *a: "token"))
                stack.enter_context(patch.object(r.pwd, "getpwnam", side_effect=[
                    SimpleNamespace(pw_uid=995,pw_gid=995), SimpleNamespace(pw_uid=996,pw_gid=996)]))
                stack.enter_context(patch.object(r.os, "getgrouplist", side_effect=lambda name, gid: [gid]))
                proc = contextlib.nullcontext(SimpleNamespace(pid=14, kill=lambda: None))
                stack.enter_context(patch.object(r.sp, "Popen", return_value=proc))
                real_publish = r.publish_rule
                patch_attr("publish_rule", lambda path, data, expected, guard:
                           real_publish(path, data, expected, guard, (os.getuid(), os.getgid())))
                phases = []
                def run_probe(base, subjects, owner, row, deadline, phase, expected=None, cleanup=False):
                    phases.append(phase)
                    self.assertEqual(dest.exists(), phase in ("load", "matrix"))
                    if phase == "after_cleanup":
                        return (0, False) if outcome == "unload_unproven" else (2, True)
                    if phase == "baseline":
                        return 2, True
                    if row[0] == "paper" and outcome == "paper_challenge":
                        return 2, False
                    return (0 if row[3] == "allow" else 1), True
                patch_attr("probe", run_probe)
                output = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
                if outcome == "pass":
                    r.validation()
                else:
                    with self.assertRaises(r.Stop):
                        r.validation()
                self.assertEqual(phases[:2], ["baseline", "load"])
                self.assertEqual(phases.count("matrix"), 42)
                self.assertEqual(phases[-1], "after_cleanup")
                self.assertEqual("RULE_ONLY_PASS" in output.getvalue(), outcome == "pass")
                self.assertFalse(dest.exists())
