import json
import subprocess
import unittest
from unittest.mock import patch

import r2_guard as guard


DEVICE = r"dev-disk-by\x2ddiskseq-10.device"
CAPTURED = f'Id={DEVICE}\nNames="{DEVICE.replace(chr(92), chr(92) * 2)}"\nActiveState=active'


def properties(unit, names, state):
    return {field: {"type": kind, "data": value} for field, kind, value in
            zip(("Id", "Names", "ActiveState"), ("s", "as", "s"), (unit, names, state), strict=True)}


def property_records(unit, names, state):
    return json.dumps({"type": "a{sv}", "data": [properties(unit, names, state)]})


class TypedInventory(unittest.TestCase):
    def manager(self, raw, *, mode="stage1", unit=DEVICE, stale=None):
        def command(*args, **kwargs):
            if "list-jobs" in args:
                return ""
            if "list-units" in args:
                return f"{unit} loaded active plugged Device"
            if "list-unit-files" in args:
                return "unrelated.service static"
            if "show" in args:
                return CAPTURED
            self.assertEqual(args[0], "/usr/bin/busctl")
            if "get-property" in args and stale is not None:
                return "\n".join(map(json.dumps, stale.values()))
            self.assertEqual(args[-4:], ("org.freedesktop.DBus.Properties", "GetAll", "s",
                                         "org.freedesktop.systemd1.Unit"))
            self.assertGreater(kwargs["timeout"], 0)
            if unit == DEVICE:
                self.assertIn("/org/freedesktop/systemd1/unit/dev_2ddisk_2dby_5cx2ddiskseq_2d10_2edevice", args)
            if isinstance(raw, Exception):
                raise raw
            return raw

        with patch.object(guard, "command", side_effect=command):
            guard.manager(mode)

    def test_captured_active_device_preserves_literal_escape(self):
        self.manager(property_records(DEVICE, [DEVICE], "active"))

    def test_live_alias_must_share_reply_with_active_state(self):
        stale = properties(DEVICE, [DEVICE], "active")
        current = property_records(DEVICE, [DEVICE, f"{guard.PREFIX[0]}.service"], "active")
        for mode in ("stage1", "rollback"):
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, "manager collision"):
                self.manager(current, mode=mode, stale=stale)

    def test_alias_collision_in_either_namespace_still_blocks(self):
        for prefix in guard.PREFIX:
            raw = property_records(DEVICE, [DEVICE, f"{prefix}.service"], "active")
            for mode in ("stage1", "stage2", "rollback", "final"):
                with self.subTest(prefix=prefix, mode=mode), self.assertRaisesRegex(ValueError, "manager collision"):
                    self.manager(raw, mode=mode)
        raw = property_records(DEVICE, [DEVICE, f"{guard.PREFIX[0]}.service"], "inactive")
        self.manager(raw, mode="rollback")

    def test_missing_or_wrong_identity_and_state_fail_closed(self):
        for raw in (property_records(DEVICE, [], "active"),
                    property_records("another.device", ["another.device"], "active"),
                    property_records(DEVICE, [DEVICE], ""),
                    property_records(DEVICE, DEVICE, "active"),
                    property_records(DEVICE, [DEVICE, None], "active")):
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, "incomplete manager names"):
                self.manager(raw)

    def test_malformed_missing_extra_or_wrong_typed_records_fail_closed(self):
        raw = property_records(DEVICE, [DEVICE], "active")
        missing = json.dumps({"type": "a{sv}", "data": [{"Id": {"type": "s", "data": DEVICE}}]})
        duplicate = raw.replace('"Names":', '"Names": {}, "Names":')
        extra_body = json.dumps({"type": "a{sv}", "data": [properties(DEVICE, [DEVICE], "active"), {}]})
        for bad in ("", missing, duplicate, extra_body, raw + "\n{}", raw.replace('"as"', '"s"'), "{invalid}"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.manager(bad)

    def test_other_unit_properties_are_not_used(self):
        row = properties(DEVICE, [DEVICE], "active")
        row["Description"] = {"type": "s", "data": "not used"}
        self.manager(json.dumps({"type": "a{sv}", "data": [row]}))

    def test_query_failure_and_deadline_stop_without_fallback(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            self.manager(subprocess.TimeoutExpired("busctl", 1))
        with patch.object(guard.time, "monotonic", side_effect=[10, 56]):
            with self.assertRaisesRegex(ValueError, "manager property deadline"):
                self.manager(property_records(DEVICE, [DEVICE], "active"))
