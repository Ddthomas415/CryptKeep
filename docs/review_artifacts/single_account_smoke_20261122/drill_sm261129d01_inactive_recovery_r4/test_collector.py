"""Systemd v255 output-shape regressions; no host commands are executed."""
from contextlib import nullcontext
from functools import partial
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import cutoff_proof as p
from test_cutoff_proof import B, START, fixture, snap


NO_CGROUP_PROPERTY = (p.P + ".target", p.P + "-rules-refresh.timer")
TRIGGER = "LastTriggerUSecMonotonic"
BUS_READ = [
    "/usr/bin/busctl", "--system", "--json=short", "get-property",
    "org.freedesktop.systemd1",
    "/org/freedesktop/systemd1/unit/cbp_2dsmoke_2dsm261129d01_2dcutoff_2etimer",
    "org.freedesktop.systemd1.Timer", TRIGGER,
]


class CollectorTests(unittest.TestCase):
    def test_samples_target_and_refresh_timer_without_control_group(self):
        rows = {u: {"Id": u, "LoadState": "loaded", "ControlGroup": ""} for u in p.SIX}
        for unit in NO_CGROUP_PROPERTY:
            del rows[unit]["ControlGroup"]

        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "cgroup.controllers").touch()
            slice_dir = root / "system.slice"
            slice_dir.mkdir()
            # Even with the property absent, inspect the known path rather than assuming it is empty.
            timer_group = slice_dir / NO_CGROUP_PROPERTY[1] / "child"
            timer_group.mkdir(parents=True)
            (timer_group.parent / "cgroup.procs").touch()
            (timer_group / "cgroup.procs").write_text("73\n")
            scan = partial(p.cgroup_procs, root=root)
            with patch.object(p, "boot", return_value=B), \
                    patch.object(p, "show", side_effect=lambda u, *_: rows[u].copy()), \
                    patch.object(p, "run", return_value=""), patch.object(p, "cgroup_procs", side_effect=scan):
                result = p.sample(123)
                self.assertEqual(set(result["units"]), set(p.SIX))
                self.assertNotIn("ControlGroup", result["units"][NO_CGROUP_PROPERTY[0]])
                self.assertEqual(result["units"][NO_CGROUP_PROPERTY[0]]["procs"], [])
                self.assertEqual(result["units"][NO_CGROUP_PROPERTY[1]]["procs"], [73])

                (timer_group / "cgroup.procs").unlink()
                with self.assertRaises(OSError):
                    p.sample(123)
                (timer_group / "cgroup.procs").touch()
                del rows[p.LONG[0]]["ControlGroup"]
                with self.assertRaises(KeyError):
                    p.sample(123)

    def watch_fixture(self, reply):
        evidence = fixture()
        tick = START + 37

        def show(unit, fields, deadline):
            if unit == p.CUT:
                return evidence["cutoff"]
            self.assertEqual(unit, p.TIMER)
            display = {**evidence["timer"], TRIGGER: "33min 20s 37us",
                       "ActiveState": "active", "SubState": "waiting"}
            return {k: display[k] for k in fields.split()}

        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            (out / "record.json").write_text(json.dumps(dict(phase="baseline", baseline=evidence["baseline"])))
            with patch.object(p, "hold_unit_evidence", return_value=nullcontext()), \
                    patch.object(p, "show", side_effect=show), patch.object(p, "sample", return_value=snap(0)), \
                    patch.object(p, "journal", return_value=[]), patch.object(p.time, "time", return_value=p.FIRE_REALTIME-120), \
                    patch.object(p.time, "monotonic", return_value=500), patch.object(p.time, "sleep"), \
                    patch.object(p.os, "kill", side_effect=ProcessLookupError), patch.object(p, "run") as run:
                if isinstance(reply, Exception):
                    run.side_effect = reply
                else:
                    run.return_value = reply
                result = p.collect("watch", out)
                self.assertEqual(json.loads((out / "record.json").read_text()), result)
                return tick, result, run

    def test_watch_saves_lossless_trigger_not_display_timespan(self):
        tick, result, run = self.watch_fixture(json.dumps({"type": "t", "data": START+37}))
        self.assertEqual(result["phase"], "complete")
        self.assertEqual(result["timer"][TRIGGER], str(tick))
        run.assert_called_once_with(BUS_READ, 740)
        evidence = fixture()
        evidence["timer"] = result["timer"]
        # The exact microseconds reach the unchanged evaluator.
        evidence["cutoff"]["ExecMainStartTimestampMonotonic"] = str(tick)
        self.assertEqual(p.evaluate(evidence)[0], "PASS")

    def test_unknown_or_malformed_trigger_leaves_partial_record(self):
        for reply in (
            TimeoutError("mock query timeout"), "not JSON", "[]", '{"type":"u","data":123}',
            '{"type":"t","data":true}', '{"type":"t","data":"123"}',
            '{"type":"t","data":123.0}', '{"type":"t","data":-1}', '{"type":"t","data":18446744073709551616}',
        ):
            with self.subTest(reply=reply):
                _, result, run = self.watch_fixture(reply)
                self.assertEqual(result["phase"], "partial")
                self.assertIn("cutoff", result)
                self.assertNotIn("timer", result)
                self.assertEqual(p.evaluate(result)[0], "FAIL")
                run.assert_called_once_with(BUS_READ, 740)

    def test_untriggered_zero_is_preserved_but_cannot_pass(self):
        _, result, _ = self.watch_fixture('{"type":"t","data":0}')
        self.assertEqual(result["timer"][TRIGGER], "0")
        evidence = fixture()
        evidence["timer"] = result["timer"]
        self.assertEqual(p.evaluate(evidence)[0], "FAIL")
        self.assertIn("scheduled timer trigger", p.evaluate(evidence)[1])
