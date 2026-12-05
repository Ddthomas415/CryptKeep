import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

import r2_guard as g


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_file_metadata_and_replacement(self):
        p = self.root / "x"
        p.write_text("bytes")
        old = g.fingerprint(p)
        p.chmod(0o400)
        with self.assertRaises(ValueError):
            g.undo_object("file", p, old)
        p.rename(self.root / "original")
        p.write_text("bytes")
        with self.assertRaises(ValueError):
            g.undo_object("file", p, old)
        p.unlink()
        p.symlink_to("missing")
        with self.assertRaises(ValueError):
            g.undo_object("file", p, old)
        self.assertTrue(p.is_symlink())

    def test_unchanged_receipt(self):
        p = self.root / "data"
        p.write_text("ok")
        g.undo_object("file", p, g.fingerprint(p))
        self.assertFalse(p.exists())

    def test_tree_changes(self):
        p = self.root / "link"
        p.symlink_to("one")
        old = g.tree(self.root)
        p.unlink()
        p.symlink_to("two")
        self.assertNotEqual(old, g.tree(self.root))
        old = g.tree(self.root)
        (self.root / "empty").mkdir()
        self.assertNotEqual(old, g.tree(self.root))

    def test_empty_directory_swap(self):
        p = self.root / "d"
        p.mkdir()
        old = g.fingerprint(p)
        p.rename(self.root / "old")
        p.mkdir()
        with self.assertRaises(ValueError):
            g.undo_object("dir", p, old)
        self.assertTrue(p.is_dir())

    def test_alias_chain_target(self):
        alias = self.root / "different.service"
        alias.symlink_to("second.service")
        (self.root / "second.service").symlink_to(g.PREFIX[1] + "-gone.service")
        self.assertIn(str(alias), g.scan_units([self.root]))

    def test_bad_nss(self):
        for conf in ("passwd: files sss\ngroup: files", "passwd: files", "passwd: files\ngroup: compat"):
            with self.assertRaises(ValueError):
                g.local_nss(conf)
        g.local_nss("passwd: files\ngroup: files # local only")

    def test_failed_and_empty_manager(self):
        for side in (["", ""], [ValueError("query failed")], ["pending job"]):
            with mock.patch.object(g, "command", side_effect=side), self.assertRaises(ValueError):
                g.manager("stage1")

    def test_manager_only_alias(self):
        with mock.patch.object(g, "command", side_effect=[
                "", "other.service loaded inactive dead Example",
                '{"type":"a{sv}","data":[{"Id":{"type":"s","data":"other.service"},'
                f'"Names":{{"type":"as","data":["other.service","{g.PREFIX[0]}.service"]}},'
                '"ActiveState":{"type":"s","data":"inactive"}}]}']):
            with self.assertRaisesRegex(ValueError, "manager collision"):
                g.manager("stage1")

    def test_partial_copy(self):
        src, dst, ledger = [self.root / n for n in ("src", "dst", "log")]
        src.mkdir()
        dst.mkdir()
        for name in ("a", "b"):
            (src / name).write_text(name)
        orig = g.fingerprint
        def fail_second(p):
            if p.name == "b":
                raise OSError("interruption")
            return orig(p)
        with mock.patch.object(g, "fingerprint", side_effect=fail_second), self.assertRaises(OSError):
            g.copy_release(src, dst, ledger)
        rows = [x.split("\t") for x in ledger.read_text().splitlines()]
        self.assertEqual([x[1] for x in rows], ["intent", "file", "intent"])
        _, kind, name, fp = rows[1]
        g.undo_object(kind, Path(name), fp)
        self.assertEqual((dst / "b").read_text(), "b")


if __name__ == "__main__":
    unittest.main()
