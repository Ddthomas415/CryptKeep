import hashlib
from pathlib import Path
import tempfile
import unittest

from r2_guard import copy_release
from release_layout import verify


class LayoutTests(unittest.TestCase):
    expected = hashlib.sha256(b"040000 bin\0" b"100755 bin/tool\0" b"100644 data\0").hexdigest()

    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "src"
        (self.root / "bin").mkdir(parents=True)
        (self.root / "bin/tool").touch()
        (self.root / "data").touch()
        for name, mode in ((".", 0o755), ("bin", 0o755), ("bin/tool", 0o755), ("data", 0o644)):
            (self.root / name).chmod(mode)
        verify(self.root, self.expected, staged=True)

    def test_added_empty_directory(self):
        (self.root / "extra").mkdir()
        for staged in (False, True):
            with self.assertRaises(ValueError):
                verify(self.root, self.expected, staged=staged)

    def test_execute_drift(self):
        for name, mode in (("data", 0o755), ("bin/tool", 0o644), ("bin/tool", 0o744)):
            with self.subTest(name=name, mode=mode):
                p = self.root / name
                old = p.stat().st_mode
                p.chmod(mode)
                for staged in (False, True):
                    with self.assertRaises(ValueError):
                        verify(self.root, self.expected, staged=staged)
                p.chmod(old)

    def test_copied_private_file_rejected(self):
        (self.root / "data").chmod(0o600)
        verify(self.root, self.expected)
        dst = self.root.parent / "staged"
        dst.mkdir()
        dst.chmod(0o755)
        copy_release(self.root, dst, self.root.parent / "ledger")
        with self.assertRaisesRegex(ValueError, "noncanonical staged permissions: b'data'"):
            verify(dst, self.expected, staged=True)

    def test_noncanonical_directory_and_executable(self):
        for name in (".", "bin", "bin/tool"):
            p = self.root / name
            p.chmod(0o775)
            with self.assertRaisesRegex(ValueError, "noncanonical staged"):
                verify(self.root, self.expected, staged=True)
            p.chmod(0o755)

    def test_symlink_substitution(self):
        (self.root / "data").unlink()
        (self.root / "data").symlink_to("bin/tool")
        with self.assertRaisesRegex(ValueError, "unexpected type"):
            verify(self.root, self.expected)
