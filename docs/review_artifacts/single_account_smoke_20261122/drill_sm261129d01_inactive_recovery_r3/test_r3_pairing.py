"""Offline R3 ledger contracts; mutable fixtures stay beside this test."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import r2_guard as g
import stage2_verify as v

HERE = Path(__file__).resolve().parent
MAN = HERE / "drill_unit_manifest_sm261129d01.json"
M = json.loads(MAN.read_bytes())


class Pairing(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(dir=HERE)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.log = self.root / "ledger"
        self.rows = [("ledger", self.log, "R3")]

    def write(self, rows):
        self.log.write_text("".join(f"utc\t{k}\t{p}\t{v}\n" for k, p, v in rows))

    def test_rollback_validates_whole_stream_first(self):
        release = self.root / "release"
        release.mkdir()
        p = release / "copy"
        p.touch()
        i = ("intent", p, "copy-file")
        r = ("file", p, g.fingerprint(p))
        other = ("file", release / "other", r[2])
        for rows in ([r], [r, i], [i, r, other], [i, i, r], [i, r, r],
                     [("intent", p, "copy-dir"), r], [i, r, ("ledger", self.log, "R3")]):
            self.write(self.rows + rows)
            with patch.object(g, "ids", return_value=[]), patch.object(g, "undo_object") as undo:
                with self.assertRaises(ValueError):
                    g.rollback(str(self.log), release, self.root / "state", "policy", MAN)
                undo.assert_not_called()
            self.assertTrue(p.exists())

    def test_rollback_preserves_partial_and_removes_paired(self):
        release = self.root / "release"
        release.mkdir()
        p, partial = release / "copy", release / "partial"
        p.touch()
        partial.touch()
        self.write(self.rows + [("intent", p, "copy-file"), ("file", p, g.fingerprint(p)),
                                ("intent", partial, "copy-file")])
        orig = Path.read_text
        def read(path):
            return "" if str(path) == "/proc/self/mountinfo" else orig(path)
        with patch.object(g, "ids", return_value=[]), patch.object(g, "safe_parent"), patch.object(Path, "read_text", read):
            self.assertTrue(g.rollback(str(self.log), release, self.root / "state", "policy", MAN))
        self.assertTrue(partial.exists())
        self.assertFalse(p.exists())

    def test_sparse(self):
        self.write(self.rows + [(k, n, "x") for k in ("user", "group") for n in g.NAMES[:2]] +
                   [("note", "STAGE1_DONE", "-")])
        with self.assertRaises(ValueError):
            v.ledger(self.log, M)

    def test_partial_policy_with_receipt_retained(self):
        policy = self.root / "policy"
        policy.write_bytes(b"partial")
        self.write(self.rows + [("intent", policy, "file"), ("file", policy, g.fingerprint(policy))])
        with patch.object(g, "ids", return_value=[]), patch.object(g, "safe_parent"), \
             patch.object(Path, "read_text", return_value=""):
            self.assertTrue(g.rollback(str(self.log), self.root / "r", self.root / "s", str(policy), MAN))
        self.assertEqual(policy.read_bytes(), b"partial")

    def test_real_handoff_and_omissions(self):
        observed = []
        for k, names in (("group", g.NAMES), ("user", g.NAMES[:2])):
            for ix, name in enumerate(names, 100):
                row = f"{name}:x:{ix}:" + ("" if k == "group" else f"{ix}::/nonexistent:/bin/false")
                self.rows.extend([("intent", name, k), (k, name, row)])
                observed.append(("group" if k == "group" else "passwd", row.split(":")))
        smoke = self.root / "smoke"
        r, s = (smoke / d / M["release"] for d in ("releases", "state"))
        a = s / "breakout-default-btc"
        rt = a / "runtime"
        pub = s / "support/publisher/runtime"
        def obj(p, op, payload=b""):
            if op in ("mkdir", "venv"):
                p.mkdir(parents=True)
                if op == "venv":
                    (p / "bin").mkdir()
                    (p / "bin/python").touch()
                    (p / "pyvenv.cfg").touch()
            else:
                p.write_bytes(payload)
            fp = g.tree(p) if op == "venv" else g.fingerprint(p)
            self.rows.extend([("intent", p, op), (g.OPS[op], p, fp)])
        for p in (smoke, r.parent, s.parent, r, s, a, rt, rt / "config", a / "data", pub.parent.parent, pub.parent,
                  pub, pub / "locks", pub / "snapshots",
                  *(rt / d for d in ("locks", "logs", "flags", "snapshots", "status", "health"))):
            obj(p, "mkdir")
        obj(r / ".venv", "venv")
        obj(r / "code", "copy-file")
        profile = rt / "config/user.yaml"
        obj(profile, "file", (HERE / "breakout-default-btc.yaml").read_bytes())
        obj(a / "data/position_state.sqlite", "seed", b"SQLite format 3\0")
        obj(s / "support/rules_refresh.flock", "file")
        self.rows.append(("note", "STAGE1_DONE", "-"))
        digest = hashlib.sha256((hashlib.sha256(b"").hexdigest() + "  ./code\n").encode()).hexdigest()
        with patch.object(v, "ROOT", smoke), patch.object(v, "RELEASE_HASH", digest), \
             patch.object(v, "LAYOUT_HASH", hashlib.sha256(b"100644 code\0").hexdigest()), \
             patch.object(v.guard, "ids", return_value=observed), patch.object(v.guard, "safe_parent"):
            self.write(self.rows)
            v.ledger(self.log, M)
            _, all_ops, all_receipts = v.guard.paired(self.log)
            kept = {key for key in all_ops if key[0] != "path"
                    or Path(key[1]) in (smoke, s.parent, s) or s in Path(key[1]).parents}
            recovery_rows = [self.rows[0], *[row for row in self.rows[1:-1]
                                            if ("path", str(row[1])) in all_ops.keys() - kept],
                             self.rows[-1]]
            with patch.object(v.recovery, "RECOVERY_LEDGER", self.log), \
                 patch.object(v.recovery, "retained", return_value=(
                     {k: all_ops[k] for k in kept}, {k: all_receipts[k] for k in kept})):
                self.write(recovery_rows)
                v.ledger(self.log, M)
                self.assertNotIn(str(profile), self.log.read_text())
                self.write(recovery_rows[:-1] + [
                    ("intent", s, "mkdir"), ("dir", s, g.fingerprint(s)), recovery_rows[-1]])
                with self.assertRaisesRegex(ValueError, "claims non-release"):
                    v.ledger(self.log, M)
            extra = r / "extra"
            extra.mkdir()
            self.write(self.rows[:-1] + [("intent", extra, "copy-dir"), ("dir", extra, g.fingerprint(extra)),
                                         self.rows[-1]])
            with self.assertRaisesRegex(ValueError, "pinned release layout"):
                v.ledger(self.log, M)
            extra.rmdir()
            for ix in range(1, len(self.rows) - 1, 2):
                self.write(self.rows[:ix] + self.rows[ix+2:])
                with self.subTest(missing=self.rows[ix]), self.assertRaises(ValueError):
                    v.ledger(self.log, M)
            self.write(self.rows)
            profile.rename(profile.with_suffix(".old"))
            profile.write_bytes((HERE / "breakout-default-btc.yaml").read_bytes())
            with self.assertRaisesRegex(ValueError, "user.yaml"):
                v.ledger(self.log, M)
