"""Gate regressions use synthetic metadata and a nonexecuting Git stand-in."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import check_target_compatibility as gate

HERE = Path(__file__).resolve().parent


class CompatibilityTests(unittest.TestCase):
    def setUp(self):
        self.receipt = json.loads((HERE / "TARGET_COMPATIBILITY.json").read_text())

    def test_receipt_uses_observed_host(self):
        gate.check_receipt(json.dumps(self.receipt))

    def test_bad_receipts_rejected(self):
        for key, value in (
            ("architecture", "x86_64"), ("architecture", ""), ("host", "other-host"),
            ("release", "different-release"), ("python_version", "3.11.9"),
            ("libc", "glibc 2.33"), ("libc", "musl"), ("observed_utc", "unknown"),
        ):
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                gate.check_receipt(json.dumps({**self.receipt, key: value}))

    def test_live_identity_and_abi(self):
        for hostname, arch, version, libc, allowed in (
            (gate.HOST, "aarch64", "3.12.3", "glibc 2.39", True),
            (gate.HOST, "x86_64", "3.12.3", "glibc 2.39", False),
            ("different-host", "aarch64", "3.12.3", "glibc 2.39", False),
            (gate.HOST, "aarch64", "3.12.2", "glibc 2.39", False),
            (gate.HOST, "aarch64", "3.12.3", "glibc 2.33", False),
        ):
            with self.subTest(hostname=hostname, arch=arch, version=version, libc=libc), \
                    patch.multiple(gate.platform, system=lambda: "Linux", python_implementation=lambda: "CPython",
                                   node=lambda: hostname, machine=lambda: arch, python_version=lambda: version), \
                    patch.object(gate.os, "confstr", return_value=libc):
                if allowed:
                    gate.check_live()
                else:
                    with self.assertRaises(ValueError):
                        gate.check_live()

    def test_build_refuses_no_receipt_before_output_creation(self):
        with tempfile.TemporaryDirectory() as dirname:
            out = Path(dirname) / "release"
            cp = subprocess.run(["/bin/bash", str(HERE/"build_release.sh"), dirname, str(out)],
                                capture_output=True, text=True, timeout=10)
            self.assertEqual(cp.returncode, 3)
            self.assertIn("TARGET_RECEIPT", cp.stderr)
            self.assertFalse(out.exists())

    def build_attempt(self, architecture, broken_sha=False):
        with tempfile.TemporaryDirectory() as dirname:
            root = Path(dirname)
            stub = root / "bin"
            stub.mkdir()
            spy = stub / "git"
            spy.write_text('#!/bin/bash\nprintf called > "$BUILD_SPY"\nexit 90\n')
            spy.chmod(0o700)
            sha_spy = stub / "sha256sum"
            sha_spy.write_text("#!/bin/bash\nexit 126\n" if broken_sha else "#!/bin/bash\nexec shasum -a 256 \"$@\"\n")
            sha_spy.chmod(0o700)
            patch_dir = root / "docs/review_artifacts/single_account_smoke_20261122"
            patch_dir.mkdir(parents=True)
            for name in ("smoke.patch", "cutoff.patch"):
                shutil.copyfile(HERE.parent / name, patch_dir / name)
            receipt = root / "target.json"
            receipt.write_text(json.dumps({**self.receipt, "architecture": architecture}))
            out = root / "release"
            marker = root / "called"
            cp = subprocess.run(["/bin/bash", str(HERE/"build_release.sh"), dirname, str(out), str(receipt)],
                                capture_output=True, text=True, timeout=10,
                                env={**os.environ, "PATH": f"{stub}:{os.environ['PATH']}", "BUILD_SPY": str(marker)})
            return cp, out.exists(), marker.exists()

    def test_wrong_receipt_cannot_create_output_or_invoke_git(self):
        cp, exists, called = self.build_attempt("x86_64")
        self.assertFalse(exists or called, "wrong-target build reached output creation or Git")
        self.assertEqual(cp.returncode, 3, cp.stderr)
        self.assertIn("target architecture", cp.stderr)

    def test_valid_receipt_and_unusable_sha256sum_reach_existing_git_step(self):
        cp, exists, called = self.build_attempt("aarch64", broken_sha=True)
        self.assertTrue(exists and called, cp.stderr)
        self.assertEqual(cp.returncode, 90)
        self.assertIn("Target receipt compatible", cp.stdout)
