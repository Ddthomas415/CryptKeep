import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import r2_guard as guard


HERE = Path(__file__).resolve().parent
BASE = HERE.with_name("drill_sm261129d01_r3_arm64")
MAN = "drill_unit_manifest_sm261129d01.json"


class IsolatedPaths(unittest.TestCase):
    def test_only_four_service_bodies_change_and_stop_manifest_is_unchanged(self):
        old, new = (json.loads((p / MAN).read_text()) for p in (BASE, HERE))
        before, after = old.pop("files"), new.pop("files")
        self.assertEqual(old, new)
        self.assertEqual(len(before), 14)
        count = 0
        for source, dest in zip(before, after, strict=True):
            body = source["utf8"].replace("/srv/cryptkeep/", "/srv/cryptkeep-smoke/")
            if source["path"].endswith("-publisher.service"):
                body = body.removesuffix("\n") + ' "--smoke-btc"\n'
            self.assertEqual(dest, {**source, "utf8": body,
                                    "sha256": hashlib.sha256(body.encode()).hexdigest()})
            count += body != source["utf8"]
        self.assertEqual(count, 4)

    def test_fresh_root_passes_but_preexisting_root_and_dangling_link_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "smoke"
            payload = '''set -e
. "$1"
SMOKE_ROOT=$2; R=$2/releases/$REL; S=$2/state/$REL
LEDGER=$2-ledger; RECEIPT=$2-receipt; RULE_DEST=$2-policy
safe_existing_dir(){ [[ $1 != /srv/cryptkeep ]] || die "shared root touched"; }
guard(){ printf 'inventory reached\n'; }
preflight_collisions stage1
'''
            def run():
                return subprocess.run(["/bin/bash", "-c", payload, "_", str(HERE / "drill_lib.sh"),
                                       str(root)], capture_output=True, text=True, timeout=5)
            first = run()
            self.assertEqual((first.returncode, first.stdout), (0, "inventory reached\n"))
            root.mkdir()
            second = run()
            self.assertEqual((second.returncode, second.stdout), (3, ""))
            self.assertIn("existing " + str(root), second.stderr)
            root.rmdir()
            root.symlink_to(Path(tmp) / "absent")
            third = run()
            self.assertEqual((third.returncode, third.stdout), (3, ""))
            self.assertIn("existing " + str(root), third.stderr)
            self.assertEqual(list(Path(tmp).iterdir()), [root])

    def test_ancestor_guard_refuses_nonroot_or_group_writable(self):
        payload = '''. "$1"
stat(){ case $2 in %u) printf '%s\\n' "$test_uid";; %a) printf '%s\\n' "$test_mode";; esac; }
test_uid=$3; test_mode=$4
safe_existing_dir "$2"
'''
        with tempfile.TemporaryDirectory() as base:
            for uid, mode, expected in [(0, 755, 0), (1000, 750, 3), (0, 775, 3), (0, 757, 3)]:
                with self.subTest(uid=uid, mode=mode):
                    p = subprocess.run(["/bin/bash", "-c", payload, "_", str(HERE / "drill_lib.sh"),
                                        base, str(uid), str(mode)], capture_output=True, timeout=5)
                    self.assertEqual(p.returncode, expected)

    def test_rollback_rejects_a_shared_parent_ledger_intent(self):
        for name in ("/srv/cryptkeep", "/srv/cryptkeep/releases", "/srv/cryptkeep/state"):
            data = ([(0, "intent", name, "mkdir")], {("path", name): "mkdir"}, {})
            with self.subTest(name=name), patch.object(guard, "ids", return_value=[]), \
                    patch.object(guard, "paired", return_value=data):
                with self.assertRaisesRegex(ValueError, "out-of-scope"):
                    guard.rollback("unused", "/srv/cryptkeep-smoke/releases/sm261129d01",
                                   "/srv/cryptkeep-smoke/state/sm261129d01", "policy", HERE / MAN)

    def test_critical_other_artifacts_are_byte_identical(self):
        for name in ("49-cbp-smoke-sm261129d01-stop.rules", "arm_residual.sh",
                     "breakout-default-btc.yaml", "check_rules_cache.py", "check_target_compatibility.py",
                     "release_layout.py",   # r5: cutoff_proof.py, stage3_prearm.sh, rollback_all.sh and
                     "requirements-hashed-cp312-linux_aarch64.txt",  # seed_flat_position.py read the run record (test_r5_record_port)
                     "WHEELHOUSE_SHA256SUMS", "TARGET_COMPATIBILITY.json"):
            with self.subTest(name=name):
                self.assertEqual((BASE / name).read_bytes(), (HERE / name).read_bytes())
