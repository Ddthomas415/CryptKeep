"""Offline synthetic observations only. Never invoke a host manager or polkit."""
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import stage2_verify as v

HERE = Path(__file__).resolve().parent
MAN = HERE / "drill_unit_manifest_sm261129d01.json"
M = json.loads(MAN.read_bytes())
SIX = M["stop_operands"]


def body(unit):
    return next(f["utf8"] for f in M["files"] if f["path"] == str(v.BASE / unit))


class Policy(unittest.TestCase):
    def test_status_and_missing_details(self):
        for role, unit, verb, want in v.matrix(SIX):
            token = "123,98765,1001"
            def runner(*args):
                expected = ["/usr/bin/pkcheck", "--action-id", "org.freedesktop.systemd1.manage-units",
                            "--process", token]
                if unit is not None:
                    expected.extend(["--detail", "unit", unit])
                if verb is not None:
                    expected.extend(["--detail", "verb", verb])
                self.assertEqual(list(args), expected)
                return subprocess.CompletedProcess(args, rc)
            for rc in (0, 1, 2, 3, 126, 127, -9):
                passes = ((rc == 0 and want == "allow") or (rc == 1 and want == "deny")
                          or (rc in (1, 2) and want == "nonauthorized"))
                with self.subTest(role=role, unit=unit, verb=verb, rc=rc), contextlib.redirect_stdout(io.StringIO()):
                    with contextlib.nullcontext() if passes else self.assertRaises(ValueError):
                        v.probe(token, unit, verb, want, runner)
        matrix = set(v.matrix(SIX))
        for u, verb in [(None, "stop"), ("unknown", "stop"), (None, None),
                        (SIX[0], None), (SIX[0], "unknown")]:
            self.assertIn(("stop", u, verb, "deny"), matrix)

    def test_subject(self):
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            root = Path(tmp)
            p = root / "123"
            p.mkdir()
            (p / "stat").write_text("123 (sleep ) xyz) S " + "0 " * 18 + "2345")
            (p / "status").write_text("Uid: 456 456 456 456\n")
            self.assertEqual(v.subject(123, 456, root), "123,2345,456")
            with self.assertRaises(ValueError):
                v.subject(123, 999, root)
            with patch.object(Path, "read_text", side_effect=[
                (p / "stat").read_text(), (p / "status").read_text(), (p / "stat").read_text() + "6"
            ]), self.assertRaises(ValueError):
                v.subject(123, 456, root)


class Effective(unittest.TestCase):
    def assert_contract(self, unit, extra):
        props = dict(Id=unit, LoadState="loaded", ActiveState="inactive", SubState="dead",
                     FragmentPath=str(v.BASE / unit), DropInPaths=[], NeedDaemonReload=False,
                     UnitFileState="static", **extra)
        def verify(values):
            v.verify_unit(unit, body(unit), SIX, lambda u, iface, k: values[k])
        verify(props)
        for key in props:
            with self.subTest(key=key), self.assertRaises((ValueError, KeyError, TypeError)):
                verify({k: val for k, val in props.items() if k != key})
            with self.subTest(corrupt=key), self.assertRaises((ValueError, TypeError, IndexError)):
                verify(dict(props, **{key: ["unexpected"]}))
        return props, verify

    def test_timer(self):
        props, verify = self.assert_contract(v.CUT + ".timer", dict(
            Description="Frozen single-account paper cutoff", Unit=v.CUT + ".service",
            Triggers=[v.CUT + ".service"], AccuracyUSec=1000000, RandomizedDelayUSec=0,
            Persistent=True, RemainAfterElapse=False, WakeSystem=False, OnClockChange=False,
            OnTimezoneChange=False, TimersMonotonic=[],
            TimersCalendar=[["OnCalendar", "2026-11-30 11:58:00 UTC", 0]]))
        with self.assertRaises(ValueError):
            verify(dict(props, TimersCalendar=props["TimersCalendar"] * 2))

    def test_service(self):
        argv = ["/usr/bin/systemctl", "--system", "--no-ask-password", "stop", "--", *SIX]
        props, verify = self.assert_contract(v.CUT + ".service", dict(
            Description="Stop only this paper smoke release", TriggeredBy=[v.CUT + ".timer"],
            RefuseManualStart=True, Type="oneshot", User="cbp-smoke-stop", Restart="no",
            NoNewPrivileges=True, ProtectSystem="strict", ProtectHome="yes", PrivateTmp=True,
            CapabilityBoundingSet=0, TimeoutStartUSec=75000000, RemainAfterExit=False,
            StandardOutput="journal", StandardError="journal", ExecCondition=[], ExecStartPre=[],
            ExecStartPost=[], ExecReload=[], ExecStop=[], ExecStopPost=[], ExecStartEx=[[argv[0], argv, []]]))
        for altered in ([[argv[0], argv, ["ignore-failure"]]], [[argv[0], argv[:-1], []]],
                        props["ExecStartEx"] * 2):
            with self.assertRaises(ValueError):
                verify(dict(props, ExecStartEx=altered))

    def test_manager_failures(self):
        def control(*cmd):
            return "basic.target static -\n" if "--all" in cmd else ""
        v.manager(M, before=True, query=control)
        for verb in ("list-unit-files", "list-units", "list-jobs", "list-timers"):
            def broken(*cmd):
                if verb in cmd:
                    raise ValueError("unavailable")
                return control(*cmd)
            with self.assertRaises(ValueError):
                v.manager(M, before=True, query=broken)
        with self.assertRaises(ValueError):
            v.manager(M, before=True, query=lambda *cmd: "")
        for bad in (subprocess.CompletedProcess([], 1, "", ""),
                    subprocess.CompletedProcess([], 0, "", "warning")):
            with patch.object(v, "run", return_value=bad), self.assertRaises(ValueError):
                v.checked("offline")

    def test_cold_cutoff_relationship_requires_retained_timer_reference(self):
        unit_files = [Path(f["path"]).name for f in M["files"] if Path(f["path"]).parent == v.BASE]
        referenced = False
        checked_units = []

        @contextlib.contextmanager
        def hold(_deadline):
            nonlocal referenced
            referenced = True
            try:
                yield
            finally:
                referenced = False

        def query(*args):
            self.assertFalse(set(args) & {"start", "enable", "reload"})
            if "list-unit-files" in args:
                return "\n".join(f"{u} static" for u in unit_files)
            if "list-units" in args:
                return "basic.target loaded active active"
            if "show" in args:
                return args[-1]
            return ""

        def verify(unit, _body, _operands, _get):
            if unit in (v.CUT + ".service", v.CUT + ".timer"):
                self.assertTrue(referenced, "cold verifier observed relationship before holding timer")
            checked_units.append(unit)

        with patch.object(v, "hold_unit_evidence", hold, create=True), patch.object(v, "verify_unit", verify):
            v.manager(M, query=query)
        self.assertEqual(checked_units, unit_files)
        self.assertFalse(referenced)

        def bad_verify(*_):
            raise ValueError("trigger proof missing")

        with patch.object(v, "hold_unit_evidence", hold, create=True), patch.object(v, "verify_unit", bad_verify):
            with self.assertRaisesRegex(ValueError, "trigger proof missing"):
                v.manager(M, query=query)
        self.assertFalse(referenced)

    def test_install_payload(self):
        args = [sys.executable, "-IB", str(HERE / "stage2_verify.py")]
        for line in subprocess.check_output([*args, "files", MAN], text=True).splitlines():
            i, dest = line.split()
            raw = subprocess.check_output([*args, "bytes", MAN, i])
            f = M["files"][int(i)]
            self.assertEqual((dest, hashlib.sha256(raw).hexdigest()), (f["path"], f["sha256"]))

    def test_host_entry_rejects_overrides_before_side_effects(self):
        for key in ("SYSTEMCTL", "PKCHECK", "LEDGER", "RECEIPT", "NO_SYSTEMD", "DBUS_SYSTEM_BUS_ADDRESS",
                    "SYSTEMD_BUS_ADDRESS"):
            p = subprocess.run(["/bin/bash", HERE / "stage2_units_policy.sh"],
                               env={key: "test"}, capture_output=True)
            self.assertEqual(p.returncode, 3)
            self.assertIn(b"overrides", p.stderr)


if __name__ == "__main__":
    unittest.main()
