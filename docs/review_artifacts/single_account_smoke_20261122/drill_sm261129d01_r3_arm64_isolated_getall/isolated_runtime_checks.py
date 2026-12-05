"""Exercise the rebuilt entry points with no market, service, or account calls."""
from contextlib import nullcontext, redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from shlex import split
from unittest import TestCase
from unittest.mock import patch
import json
import os
import sys

from scripts import refresh_market_rules as cache
from scripts import run_group_a_quote_publisher as publisher
from scripts import run_group_a_rules_refresh as refresh


RELEASE = "sm261129d01"
MAN = Path(__file__).with_name(f"drill_unit_manifest_{RELEASE}.json")


def service_args(role, entry):
    body, = (row["utf8"] for row in json.loads(MAN.read_bytes())["files"]
             if row["path"].endswith(f"-{role}.service"))
    argv = split(next(line.split("=", 1)[1] for line in body.splitlines()
                      if line.startswith("ExecStart=")))
    i, = (i for i, arg in enumerate(argv) if arg.endswith("/" + entry))
    env = dict(arg.split("=", 1) for arg in argv[2:i] if "=" in arg)
    return argv[i + 1:], env


class RuntimePaths(TestCase):
    def test_publisher_rejects_old_root_for_isolated_unit_and_preserves_default(self):
        args, env = service_args("publisher", "run_group_a_quote_publisher.py")
        actual = env["CBP_STATE_DIR"]
        legacy = actual.replace("/srv/cryptkeep-smoke/", "/srv/cryptkeep/")
        with patch.object(Path, "resolve", lambda self, **_kw: self), \
                patch.object(Path, "is_dir", return_value=True), redirect_stderr(StringIO()), \
                patch.object(publisher, "publisher_lock", side_effect=KeyboardInterrupt) as lock:
            for argv, root, rc in [(args, actual, 0), (args, legacy, 1), ([RELEASE], legacy, 0)]:
                lock.reset_mock()
                with self.subTest(root=root, argv=argv), patch.dict(os.environ, {**env, "CBP_STATE_DIR": root}, clear=True):
                    self.assertEqual(publisher.main(argv), rc)
                if rc == 0:
                    lock.assert_called_once_with(Path(root) / "runtime/locks")
                else:
                    lock.assert_not_called()

    def test_rules_refresh_invocations_use_the_correct_root(self):
        args, _ = service_args("rules-refresh", "run_group_a_rules_refresh.py")
        for argv, root, options in [(args, "/srv/cryptkeep-smoke", {"smoke_btc": True}),
                                    ([RELEASE], "/srv/cryptkeep", {})]:
            with self.subTest(root=root), patch.object(sys, "argv", ["refresh", *argv]), \
                    patch.object(refresh, "run", return_value={"cycle_complete": True}) as run, \
                    redirect_stdout(StringIO()):
                self.assertEqual(refresh.main(), 0)
                run.assert_called_once_with(RELEASE, Path(root) / "state" / RELEASE, **options)

    def test_cache_provision_uses_same_release_lock_before_account_lock(self):
        for base, name, managed in [("/srv/cryptkeep-smoke", "breakout-default-btc", True),
                                    ("/srv/cryptkeep", "breakout-default-btc", True),
                                    ("/srv/cryptkeep-smoke", "ema-cross-default-eth", False)]:
            state = Path(base) / "state" / RELEASE
            account = state / name
            locks = []

            def lock(path):
                locks.append(path)
                return nullcontext(True)

            with self.subTest(base=base, name=name), redirect_stdout(StringIO()), \
                    patch.object(cache, "_paper_target", return_value=(account / "data/execution.sqlite", ["BTC-USD"])), \
                    patch.object(cache, "refresh_lock", side_effect=lock), \
                    patch.object(cache, "refresh_rows", return_value=[{"ok": True}]):
                self.assertEqual(cache._refresh_paper(str(account), "coinbase", ["BTC-USD"]), 0)
                expected = [state / "support/rules_refresh.flock"] if managed else []
                self.assertEqual(locks, [*expected, account / "data/rules_refresh.flock"])
