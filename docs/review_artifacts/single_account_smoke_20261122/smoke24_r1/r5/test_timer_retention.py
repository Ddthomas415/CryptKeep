"""Offline fast-cutoff and unit-GC regressions, no system bus or host calls."""
from contextlib import contextmanager
import ctypes
import errno
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

import cutoff_proof as p
from test_cutoff_proof import B, I, T, END, fixture


class RetentionTests(unittest.TestCase):
    def watch(self, *, timer_unloads=False, units_unload=False, changed_invocation=False):
        record = fixture()
        held = ended = False
        releases = []

        @contextmanager
        def hold(_deadline):
            nonlocal held
            held = True
            try:
                yield
            finally:
                held = False
                releases.append(1)

        def show(unit, fields, _deadline):
            nonlocal ended
            if unit == p.CUT:
                ended = True  # service has already exited at the first poll
                return record["cutoff"].copy()
            self.assertEqual(unit, p.TIMER)
            if ended and timer_unloads and not held:
                raise ValueError("elapsed timer unloaded")
            row = {**record["timer"], "ActiveState": "active", "SubState": "waiting"}
            if ended and changed_invocation:
                row["InvocationID"] = I
            return {key: row[key] for key in fields.split()}

        def sample(_deadline):
            snap = record["after"] if ended else record["samples"][-1]
            result = {**snap, "units": {u: x.copy() for u, x in snap["units"].items()}}
            if ended and units_unload and not held:
                for row in result["units"].values():
                    row["InactiveEnterTimestampMonotonic"] = "0"
            return result

        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory)
            (out / "record.json").write_text(json.dumps({"phase": "baseline", "baseline": record["baseline"]}))
            with patch.object(p, "hold_unit_evidence", side_effect=hold, create=True), \
                    patch.object(p, "show", side_effect=show), patch.object(p, "sample", side_effect=sample), \
                    patch.object(p, "run", return_value='{"type":"t","data":2000000000}'), \
                    patch.object(p, "journal", return_value=[]), patch.object(p.time, "sleep"), \
                    patch.object(p.time, "time", return_value=p.FIRE_REALTIME-120), \
                    patch.object(p.os, "kill", side_effect=ProcessLookupError):
                result = p.collect("watch", out)
                self.assertEqual(json.loads((out / "record.json").read_text()), result)
        return result, releases

    def test_fast_exit_retains_elapsed_timer_evidence(self):
        result, releases = self.watch(timer_unloads=True)
        self.assertEqual(result["phase"], "complete", result.get("error"))
        self.assertEqual(result["timer_armed"]["InvocationID"], T)
        self.assertEqual(result["timer"]["InvocationID"], T)
        self.assertEqual(result["timer"]["LastTriggerUSecMonotonic"], "2000000000")
        self.assertEqual(releases, [1])

    def test_inactive_roster_keeps_native_timestamps_through_final_sample(self):
        result, releases = self.watch(units_unload=True)
        self.assertEqual(result["phase"], "complete", result.get("error"))
        for snap in [result["after"], *result["quiescence"]]:
            for unit in p.SIX:
                self.assertEqual(snap["units"][unit]["InactiveEnterTimestampMonotonic"], str(END))
        self.assertEqual(releases, [1])

    def test_changed_timer_identity_stops_collection_and_releases_references(self):
        result, releases = self.watch(changed_invocation=True)
        self.assertEqual(result["phase"], "partial")
        self.assertEqual(result["timer_armed"]["InvocationID"], T)
        self.assertNotIn("timer", result)
        self.assertEqual(releases, [1])
        self.assertEqual(p.evaluate(result)[0], "FAIL")


class BusTests(unittest.TestCase):
    def library(self):
        lib = Mock()
        for name in (
            "sd_bus_open_system", "sd_bus_set_method_call_timeout",
            "sd_bus_set_allow_interactive_authorization", "sd_bus_call_method",
        ):
            getattr(lib, name).return_value = 0

        def open_bus(ref):
            ctypes.cast(ref, ctypes.POINTER(ctypes.c_void_p))[0] = 42
            return 0

        lib.sd_bus_open_system.side_effect = open_bus
        return lib

    def test_exact_reference_roster_on_one_connection(self):
        lib = self.library()
        with patch.object(ctypes, "CDLL", return_value=lib), patch.dict(p.os.environ, {}, clear=True), \
                patch.object(p.time, "monotonic", return_value=500):
            with p.hold_unit_evidence(501):
                lib.sd_bus_close_unref.assert_not_called()
            lib.sd_bus_close_unref.assert_called_once()
        calls = lib.sd_bus_call_method.call_args_list
        self.assertEqual([c.args[-1].value.decode("ascii") for c in calls], [p.TIMER, p.CUT, *p.SIX])
        for call in calls:
            self.assertEqual(call.args[0].value, 42)
            self.assertEqual(call.args[1:-1], (
                b"org.freedesktop.systemd1", b"/org/freedesktop/systemd1",
                b"org.freedesktop.systemd1.Manager", b"RefUnit", None, None, b"s",
            ))
        self.assertTrue(all(0 < c.args[1] <= 1_000_000 for c in lib.sd_bus_set_method_call_timeout.call_args_list))

    def test_denial_after_first_reference_closes_without_entering_collection(self):
        lib = self.library()
        lib.sd_bus_call_method.side_effect = [0, -errno.EACCES]
        with patch.object(ctypes, "CDLL", return_value=lib), patch.dict(p.os.environ, {}, clear=True), \
                patch.object(p.time, "monotonic", return_value=500):
            with self.assertRaises(PermissionError):
                with p.hold_unit_evidence(501):
                    self.fail("collector must not enter with incomplete references")
            lib.sd_bus_close_unref.assert_called_once()
        self.assertEqual(lib.sd_bus_call_method.call_count, 2)

    def test_expired_reference_deadline_skips_bus(self):
        with patch.object(ctypes, "CDLL") as load, patch.object(p.time, "monotonic", return_value=500):
            with self.assertRaises(TimeoutError):
                with p.hold_unit_evidence(499):
                    self.fail("collector must not enter after the deadline")
            load.assert_not_called()

    def test_budget_expiry_after_first_reference_closes_bus(self):
        lib = self.library()
        with patch.object(ctypes, "CDLL", return_value=lib), patch.dict(p.os.environ, {}, clear=True), \
                patch.object(p.time, "monotonic", side_effect=[500, 500, 500, 501]):
            with self.assertRaises(TimeoutError):
                with p.hold_unit_evidence(501):
                    self.fail("collector must not enter with incomplete references")
            lib.sd_bus_close_unref.assert_called_once()
        self.assertEqual(lib.sd_bus_call_method.call_count, 1)
