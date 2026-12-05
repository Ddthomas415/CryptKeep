import pathlib
import subprocess
import unittest


class ArmResidual(unittest.TestCase):
    def test_never_stops_by_name(self):
        helper = pathlib.Path(__file__).with_name("arm_residual.sh")
        program = '''
source "$1"; timer=fixture.timer
mgr(){ printf '%s\n' "$*" >&2; printf '%s\n' "$2" >/dev/null
       printf 'Id=fixture.timer\nLoadState=loaded\nActiveState=%s\nSubState=%s\n' "$ACTIVE" "$SUB"; return "$RC"; }
log(){ printf '%s\n' "$*"; }
report_arm_residual
'''
        for rc, state, sub, residual in [(0, "inactive", "dead", False), (1, "inactive", "dead", True),
                                         (0, "active", "waiting", True), (0, "inactive", "other", True)]:
            with self.subTest(rc=rc, state=state, sub=sub):
                p = subprocess.run(["bash", "-c", program, "_", str(helper)], check=True,
                                   env={"PATH": "/usr/bin:/bin", "RC": str(rc), "ACTIVE": state, "SUB": sub},
                                   capture_output=True, text=True)
                self.assertEqual("RESIDUAL" in p.stdout, residual)
                self.assertEqual([line.split()[0] for line in p.stderr.splitlines()], ["show"])
