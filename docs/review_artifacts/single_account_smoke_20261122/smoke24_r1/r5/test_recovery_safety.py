import fcntl
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from forward_group import run
from test_staging_window import shell


HERE = Path(__file__).resolve().parent
ATTEMPT = "12345678-abcd-abcd-abcd-1234567890ab"


class RecoverySafety(unittest.TestCase):
    def test_only_settled_owned_attempt_rolls_back(self):
        for rc, owned, settled, marker in (
            (3, 0, 0, "ROLLBACK"), (3, 1, 0, "NO_OWNED_RECOVERY"),
            (3, 0, 1, "manager reload completion is unproven"),
            (125, 0, 0, "forward process termination"), (143, 0, 0, "forward process termination"),
        ):
            with self.subTest(rc=rc, owned=owned, settled=settled):
                p = shell(f'''
. "$1/complete_inactive.sh"
forward_pass() {{ return {rc}; }}
require_recovery_lock() {{ echo LOCK_HELD; }}
owns_recovery_journal() {{ return {owned}; }}
manager_reload_settled() {{ return {settled}; }}
revert_owned() {{ echo ROLLBACK; }}
report_residuals() {{ echo DISK; }}
coordinate 30 "$1"
''')
                self.assertEqual(p.returncode, rc, p.stderr)
                self.assertIn("LOCK_HELD", p.stdout)
                self.assertIn(marker, p.stdout)
                self.assertEqual("ROLLBACK" in p.stdout, marker == "ROLLBACK")
                self.assertEqual("DISK" in p.stdout, marker != "ROLLBACK")

    def test_current_receipt_id_and_preflight_required(self):
        ok = "recovery preflight OK; original receipts, identities and flat state are read-only\n"
        own = "RECOVERY_ATTEMPT\t" + ATTEMPT + "\n"
        for case, receipt, match in (
            ("ours", own + ok, True), ("wrong ID", own.replace("12345678", "87654321") + ok, False),
            ("different first line", "\n" + own + ok, False), ("no preflight", own, False),
        ):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                ledger, receipt_path = Path(tmp) / "ledger", Path(tmp) / "receipt"
                ledger.touch()
                receipt_path.write_text(receipt)
                p = shell(f'''
. "$1/drill_lib.sh"
LEDGER={ledger}
RECEIPT={receipt_path}
CBP_RECOVERY_ATTEMPT={ATTEMPT}
stat() {{ echo 0:0:600:1; }}
owns_recovery_journal
''')
                self.assertEqual(p.returncode == 0, match, p.stderr)

    def test_reload_requires_own_success_reply_after_intent(self):
        begin = "RECOVERY_RELOAD_BEGIN\t" + ATTEMPT + "\n"
        done = "RECOVERY_RELOAD_DONE\t" + ATTEMPT + "\n"
        for receipt, settled in (
            ("no reload\n", True), (begin + done, True), (begin, False),
            (done, False), (done + begin, False), (begin + done + done, False),
            (begin + done.replace("12345678", "87654321"), False),
            (begin + done.rstrip() + "\textra\n", False),
        ):
            with self.subTest(receipt=receipt), tempfile.TemporaryDirectory() as tmp:
                f = Path(tmp) / "receipt"
                f.write_text(receipt)
                p = shell(f'''
. "$1/drill_lib.sh"
RECEIPT={f}
CBP_RECOVERY_ATTEMPT={ATTEMPT}
manager_reload_settled
''')
                self.assertEqual(p.returncode == 0, settled, p.stderr)
        stage = (HERE / "stage2_units_policy.sh").read_text()
        self.assertLess(stage.index("mark_recovery RELOAD_BEGIN"), stage.index("daemon-reload\n"))
        self.assertLess(stage.index("daemon-reload\n"), stage.index("mark_recovery RELOAD_DONE"))

    def test_actual_group_leader_exit_is_not_group_quiescence(self):
        fd = os.open(HERE, os.O_RDONLY)
        try:
            self.assertEqual(run(["/bin/bash", "-c", "exit 3"], 2, fd), 3)
            self.assertEqual(run(["/bin/bash", "-c", "exit 124"], 2, fd), 125)
            self.assertEqual(run(["/bin/bash", "-c", "sleep 1 & exit 3"], 2, fd), 125)
            self.assertEqual(run(["/bin/bash", "-c", "kill -TERM $$"], 2, fd), 125)
        finally:
            os.close(fd)

    def test_exclusive_lock_is_real_and_owned_fd_reaches_forward_child(self):
        with tempfile.TemporaryDirectory() as tmp:
            fd = os.open(tmp, os.O_RDONLY)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                payload = """
import fcntl, os, sys
fcntl.flock(int(sys.argv[1]), fcntl.LOCK_EX | fcntl.LOCK_NB)
other = os.open(sys.argv[2], os.O_RDONLY)
try:
    fcntl.flock(other, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    sys.exit(0)
sys.exit(3)
"""
                self.assertEqual(run([sys.executable, "-c", payload, str(fd), tmp], 2, fd), 0)
            finally:
                os.close(fd)
        wrapper = (HERE / "complete_inactive.sh").read_text()
        self.assertLess(wrapper.index("  lock_recovery\n"), wrapper.index('  for p in "$LEDGER"'))
        self.assertLess(wrapper.index('  for p in "$LEDGER"'), wrapper.index('  coordinate "$budget"'))
