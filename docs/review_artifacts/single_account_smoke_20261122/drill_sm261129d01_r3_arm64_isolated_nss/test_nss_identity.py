import json
from pathlib import Path
import struct
import subprocess
import tempfile
import time
import unittest
from unittest.mock import MagicMock, patch

import r2_guard as guard


OBSERVED = "passwd: files systemd\ngroup: files systemd\n"
NO_RECORD = b'{"error":"io.systemd.UserDatabase.NoRecordFound"}\0'


class IdentitySources(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root = Path(t.name)
        self.write("nsswitch.conf", OBSERVED)
        self.write("passwd", "root:x:0:0:root:/root:/bin/bash\n")
        self.write("group", "root:x:0:\n")
        scope = patch.object(guard, "ACCOUNT_DB", self.root, create=True)
        scope.start()
        self.addCleanup(scope.stop)

    def write(self, name, text):
        (self.root / name).write_text(text)

    def test_observed_profile_supported_and_unknown_sources_refused(self):
        self.assertEqual(guard.local_nss(OBSERVED), ("files", "systemd"))
        for conf in (OBSERVED.replace("systemd", "sss"),
                     OBSERVED.replace("files systemd", "systemd files"),
                     OBSERVED.replace("files systemd", "files [NOTFOUND=return] systemd"),
                     OBSERVED + "passwd: files\n",
                     OBSERVED.replace("group: files systemd", "group: files")):
            with self.subTest(conf=conf), self.assertRaises(ValueError):
                guard.local_nss(conf)

    def test_absence_uses_all_exact_names_and_source_failures_stop(self):
        with patch.object(guard, "dynamic_provider", return_value=(5, 10)), \
                patch.object(guard, "no_static_record") as static, \
                patch.object(guard, "no_dynamic_record") as direct, \
                patch.object(guard, "assert_effective") as effective:
            self.assertEqual(list(guard.ids()), [])
            keys = [("passwd", n) for n in guard.NAMES[:2]] + [("group", n) for n in guard.NAMES]
            self.assertEqual([c.args[:2] for c in direct.call_args_list], keys)
            self.assertEqual([c.args[:2] for c in effective.call_args_list], keys)
            self.assertEqual([c.args for c in static.call_args_list], keys * 2)
            effective.reset_mock()
            direct.side_effect = ConnectionRefusedError
            with self.assertRaises(ConnectionRefusedError):
                list(guard.ids())
            effective.assert_not_called()

    def test_numeric_identity_checked_even_when_local_names_match(self):
        name = guard.NAMES[0]
        account = f"{name}:x:940:941::/nonexistent:/usr/sbin/nologin"
        self.write("passwd", f"root:x:0:0:root:/root:/bin/bash\n{account}\n")
        self.write("group", f"root:x:0:\n{name}:x:941:\n")
        with patch.object(guard, "dynamic_provider", return_value=(5, 10)), \
                patch.object(guard, "no_static_record"), patch.object(guard, "assert_effective"), \
                patch.object(guard, "no_dynamic_record") as direct:
            self.assertEqual(len(list(guard.ids())), 2)
            keys = [c.args[:2] for c in direct.call_args_list]
            self.assertIn(("passwd", 940), keys)
            self.assertIn(("group", 941), keys)
            def collide(db, key, deadline):
                if key == 940:
                    raise ValueError("dynamic UID already used")
            direct.side_effect = collide
            with self.assertRaisesRegex(ValueError, "already used"):
                list(guard.ids())
            self.write("passwd", f"root:x:0:0:root:/root:/bin/bash\n{account}\nlocal:x:940:942::/tmp:/bin/false\n")
            with self.assertRaisesRegex(ValueError, "shared passwd numeric"):
                list(guard.ids())

    def test_local_and_provider_drift_stop(self):
        with patch.object(guard, "no_static_record"), patch.object(guard, "no_dynamic_record"), \
                patch.object(guard, "assert_effective") as effective:
            with patch.object(guard, "dynamic_provider", side_effect=[(5, 10), (5, 11)]), \
                    self.assertRaisesRegex(ValueError, "provider changed"):
                list(guard.ids())
            with patch.object(guard, "dynamic_provider", return_value=(5, 10)):
                effective.side_effect = lambda db, *_: self.write("group", "root:x:0:\nother:x:800:\n") if db == "group" else None
                with self.assertRaisesRegex(ValueError, "local identities changed"):
                    list(guard.ids())

    def test_unknown_provider_and_static_symlink_stop(self):
        endpoint = self.root / guard.DYNAMIC
        endpoint.touch()
        (self.root / "unexpected").touch()
        with patch.object(guard, "USERDB", self.root), patch.object(guard, "safe_parent"):
            with self.assertRaisesRegex(ValueError, "unexpected or missing"):
                guard.dynamic_provider()
        target = self.root / (guard.NAMES[0] + ".user")
        target.symlink_to(self.root / "missing")
        (self.root / "941.group").touch()
        with patch.object(guard, "DROPINS", (self.root,)), patch.object(guard, "safe_parent"):
            with self.assertRaisesRegex(ValueError, "drop-in"):
                guard.no_static_record("passwd", guard.NAMES[0])
            with self.assertRaisesRegex(ValueError, "drop-in"):
                guard.no_static_record("group", 941)
        self.assertIn(Path("/usr/local/lib/userdb"), guard.DROPINS)

    def test_effective_not_found_and_unavailable_are_not_interchangeable(self):
        with patch.object(guard.subprocess, "run", return_value=subprocess.CompletedProcess([], 2, "", "")):
            guard.assert_effective("passwd", guard.NAMES[0], None, time.monotonic() + 5)
        with patch.object(guard.subprocess, "run", return_value=subprocess.CompletedProcess([], 2, "", "read failed")):
            with self.assertRaisesRegex(ValueError, "effective NSS disagreement"):
                guard.assert_effective("passwd", guard.NAMES[0], None, time.monotonic() + 5)

    def test_created_ids_bind_to_all_receipts_and_primary_gid(self):
        observed = [
            ("passwd", [n, "x", str(900 + i), str(910 + i), "", "/nonexistent", "/usr/sbin/nologin"])
            for i, n in enumerate(guard.NAMES[:2])
        ] + [("group", [n, "x", str(910 + i), ""]) for i, n in enumerate(guard.NAMES)]
        receipts = {("user" if db == "passwd" else "group", row[0]): ":".join(row)
                    for db, row in observed}
        with patch.object(guard, "paired", return_value=([], {}, receipts)), \
                patch.object(guard, "ids", return_value=observed):
            guard.verify_created_identities(self.root / "ledger")
            receipt_key = ("user", guard.NAMES[0])
            original = receipts[receipt_key]
            receipts[receipt_key] = original.replace(":900:", ":902:")
            with self.assertRaisesRegex(ValueError, "receipt mismatch"):
                guard.verify_created_identities(self.root / "ledger")
            observed[0][1][3] = "919"
            receipts[receipt_key] = ":".join(observed[0][1])
            with self.assertRaisesRegex(ValueError, "primary GID mismatch"):
                guard.verify_created_identities(self.root / "ledger")
            del receipts[receipt_key]
            with self.assertRaisesRegex(ValueError, "missing staged identity receipts"):
                guard.verify_created_identities(self.root / "ledger")


class DynamicUser(unittest.TestCase):
    def probe(self, chunks, peer=(1, 0, 0), *, db="passwd", key=None, until=5):
        conn = MagicMock()
        conn.getsockopt.return_value = struct.pack("=iII", *peer)
        conn.recv.side_effect = chunks
        with patch.object(guard.socket, "socket", return_value=conn), \
                patch.object(guard.socket, "SO_PEERCRED", 17, create=True):
            conn.__enter__.return_value = conn
            guard.no_dynamic_record(db, guard.NAMES[0] if key is None else key, time.monotonic() + until)
        return json.loads(conn.sendall.call_args.args[0][:-1])

    def test_pid1_definitive_negative_preserves_request_types(self):
        self.assertIn("userName", self.probe([NO_RECORD[:20], NO_RECORD[20:]])["parameters"])
        req = self.probe([NO_RECORD], db="group", key=941)
        self.assertEqual(req, {"method": "io.systemd.UserDatabase.GetGroupRecord",
                               "parameters": {"service": guard.DYNAMIC, "gid": 941}})

    def test_collision_unavailable_malformed_peer_and_deadline_fail_closed(self):
        for payload in (b'{"parameters":{"record":{}}}\0',
                        b'{"error":"io.systemd.UserDatabase.ServiceNotAvailable"}\0',
                        b'{"error":"bad","error":"io.systemd.UserDatabase.NoRecordFound"}\0',
                        NO_RECORD + b"extra", b""):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                self.probe([payload])
        with self.assertRaisesRegex(ValueError, "not root PID 1"):
            self.probe([NO_RECORD], peer=(9, 0, 0))
        with self.assertRaisesRegex(ValueError, "deadline"):
            self.probe([NO_RECORD], until=-1)
