from contextlib import ExitStack, closing
import hashlib
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import r2_guard as guard
import retained_stage1 as r


class RetainedStage1(unittest.TestCase):
    def setUp(self):
        self.temp = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(self.temp) / "root"
        self.old = Path(self.temp) / "old"
        self.receipt = Path(self.temp) / "receipt"
        self.state = self.root / "state" / r.REL
        self.seed = self.state / "breakout-default-btc/data/position_state.sqlite"
        self.seed.parent.mkdir(parents=True)
        self.positions(0, "flat")
        self.observed = [
            ("passwd", [n, "x", str(990 + i), str(970 + i), "", "/nonexistent", "/usr/sbin/nologin"])
            for i, n in enumerate(guard.NAMES[:2])
        ] + [("group", [n, "x", str(970 + i), ""]) for i, n in enumerate(guard.NAMES)]
        rows = [("ledger", self.old, "R3")]
        for db, fields in self.observed:
            k = "user" if db == "passwd" else "group"
            rows.extend([("intent", fields[0], k), (k, fields[0], ":".join(fields))])
        for path in (self.root, self.state.parent, self.state, self.seed.parent.parent, self.seed.parent, self.seed):
            op, kind = ("seed", "preserve") if path == self.seed else ("mkdir", "dir")
            rows.extend([("intent", path, op), (kind, path, guard.fingerprint(path))])
        rows.append(("note", "STAGE1_DONE", "-"))
        self.prefix = "".join(f"utc\t{k}\t{n}\t{p}\n" for k, n, p in rows).encode()
        self.digest = hashlib.sha256(self.prefix).hexdigest()
        self.old_bytes = self.prefix + b"utc\treload\tdaemon-reload\t-\n"
        self.receipt_bytes = f"utc STAGE1 COMPLETE; ledger {self.old} sha256 {self.digest} (test)\n".encode()
        self.enterContext(patch.multiple(r, ROOT=self.root, OLD_LEDGER=self.old, OLD_RECEIPT=self.receipt,
                                         STAGE1_HASH=self.digest))
        self.enterContext(patch.object(r, "private_bytes", side_effect=self.private))
        self.enterContext(patch.object(guard, "ids", return_value=self.observed))
        self.enterContext(patch.object(guard, "safe_parent"))
        self.idle = self.enterContext(patch.object(guard, "idle"))
        self.commands = self.enterContext(patch.object(guard, "command", side_effect=self.command))

    def private(self, path, _guard):
        return self.old_bytes if path == self.old else self.receipt_bytes

    def command(self, exe, flag, name):
        if exe == "/usr/bin/passwd" and flag == "-S":
            return name + " L 2026-11-28 0 -1 7 -1\n"
        if exe == "/usr/bin/id" and flag == "-G":
            return next(row[2] for db, row in self.observed if db == "group" and row[0] == name)
        raise AssertionError("unexpected command")

    def positions(self, quantity, status):
        with closing(sqlite3.connect(self.seed)) as con:
            con.execute("CREATE TABLE IF NOT EXISTS position_state(venue,symbol,base,quote,qty,status)")
            con.execute("DELETE FROM position_state")
            con.execute("INSERT INTO position_state VALUES ('coinbase','BTC/USD','BTC','USD',?,?)",
                        (quantity, status))
            con.commit()

    def test_original_records_authenticate_read_only_reuse_and_only_retained_keys(self):
        before = self.seed.read_bytes()
        intents, receipts = r.retained(guard)
        self.assertEqual(set(intents), set(receipts))
        self.assertIn(("path", str(self.seed)), receipts)
        self.assertNotIn(("path", str(self.root / "releases")), receipts)
        self.assertEqual(self.seed.read_bytes(), before)
        self.idle.assert_called_once_with(self.old, contents=self.prefix)
        with self.assertRaisesRegex(ValueError, "unexpected objects"):
            (self.root / "releases" / r.REL).mkdir(parents=True)
            r.retained(guard)
        self.assertEqual((intents, receipts), r.retained(guard, restored_release=True))

    def test_missing_changed_or_armed_original_evidence_stops(self):
        valid = self.old_bytes
        for bad, match in ((valid.replace(b"utc", b"bad", 1), "prefix digest"),
                           (valid + b"utc\tnote\tARMED\t-\n", "unexpected original"),
                           (valid[:-1], "unexpected original")):
            with self.subTest(match=match), self.assertRaisesRegex(ValueError, match):
                self.old_bytes = bad
                r.retained(guard)
        self.old_bytes = valid
        self.receipt_bytes = b"no proof"
        with self.assertRaisesRegex(ValueError, "original Stage 1 receipt missing"):
            r.retained(guard)

    def test_changed_identity_unlock_and_process_stop(self):
        with patch.object(guard, "ids", return_value=self.observed[:-1]), \
                self.assertRaisesRegex(ValueError, "identity mismatch"):
            r.retained(guard)
        self.commands.side_effect = lambda *args: self.command(*args).replace(" L ", " P ")
        with self.assertRaisesRegex(ValueError, "lock or group"):
            r.retained(guard)
        self.commands.side_effect = self.command
        self.idle.side_effect = ValueError("process still present")
        with self.assertRaisesRegex(ValueError, "process still present"):
            r.retained(guard)

    def test_changed_state_extra_objects_and_nonflat_sqlite_stop(self):
        extra = self.seed.with_suffix(".sqlite-wal")
        extra.touch()
        with self.assertRaisesRegex(ValueError, "layout differs"):
            r.retained(guard)
        extra.unlink()
        self.positions(0.12, "open")
        with self.assertRaisesRegex(ValueError, "retained path changed"):
            r.retained(guard)
        with self.assertRaisesRegex(ValueError, "not the one flat"):
            r.check_flat(self.seed, guard)
