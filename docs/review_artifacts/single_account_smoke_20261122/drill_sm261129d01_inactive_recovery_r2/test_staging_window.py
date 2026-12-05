from pathlib import Path
import subprocess
import unittest


HERE = Path(__file__).resolve().parent
END = 1796036400


def shell(code):
    return subprocess.run(["/bin/bash", "-c", code, "_", str(HERE)], timeout=5,
                          capture_output=True, text=True)


class StagingWindow(unittest.TestCase):
    def test_frozen_wall_boundary_and_one_forward_budget(self):
        for delta, expected in ((-1000, "600"), (-11, "1")):
            p = shell(f'. "$1/drill_lib.sh"; staging_now() {{ echo {END + delta}; }}; staging_budget')
            self.assertEqual((p.returncode, p.stdout.strip()), (0, expected))
        p = shell(f'. "$1/drill_lib.sh"; staging_now() {{ echo {END}; }}; require_staging_window; echo write')
        self.assertEqual(p.returncode, 3)
        self.assertNotIn("write", p.stdout)

    def test_preflight_to_first_write_and_reload_have_late_clock_checks(self):
        first = (HERE / "recover_release.sh").read_text()
        second = (HERE / "stage2_units_policy.sh").read_text()
        self.assertIn('retained "$MAN" || die "retained Stage 1 evidence mismatch"\n\n'
                      'require_staging_window\n(umask 077;', first)
        self.assertIn('files=$(verify files "$MAN")\nrequire_staging_window\nwhile', second)
        self.assertIn('verify disk "$MAN" "$RULE_DEST"\nrequire_staging_window\n', second)
        self.assertIn('verify check "$MAN" | tee -a "$RECEIPT"\nrequire_staging_window\nled note STAGE2_DONE', second)

    def test_timeout_uses_only_attributed_recovery_and_cannot_pass(self):
        for owned, marker in (("return 0", "ROLLBACK"), ("return 1", "NO_OWNED_RECOVERY")):
            p = shell(f'''
. "$1/complete_inactive.sh"
forward_pass() {{ [[ $1 == 37 ]] || return 99; return 124; }}
owns_recovery_journal() {{ {owned}; }}
revert_owned() {{ echo ROLLBACK; }}
coordinate 37 "$1"
''')
            with self.subTest(owned=owned):
                self.assertEqual(p.returncode, 124)
                self.assertIn(marker, p.stdout)
                self.assertNotIn("INACTIVE_STAGING_PASS", p.stdout)

    def test_single_timeout_wraps_both_stages_and_final_check(self):
        text = (HERE / "complete_inactive.sh").read_text()
        start = text.index('/usr/bin/timeout --signal=TERM --kill-after=5s "${budget}s"')
        release = text.index('/bin/bash ./recover_release.sh', start)
        stage2 = text.index('/bin/bash ./stage2_units_policy.sh', release)
        final = text.index('guard idle "$LEDGER"', stage2)
        self.assertLess(final, text.index("' cbp-inactive", final))

    def test_timeout_receives_intact_child_code(self):
        p = shell(r'''
fake_timeout() {
    [[ $1 == --signal=TERM && $2 == --kill-after=5s && $3 == 27s && $4 == /bin/bash && $5 == -c ]] || return 99
    printf "%s\n" "$6"
}
eval "$(sed 's|/usr/bin/timeout|fake_timeout|g' "$1/complete_inactive.sh")"
forward_pass 27 "$1"
''')
        self.assertEqual(p.returncode, 0, p.stderr)
        for marker in ("STAGE1_DONE", "STAGE2_DONE"):
            self.assertIn(r'grep -q "$(printf "\tnote\t' + marker + r'\t-$")" "$LEDGER"', p.stdout)

    def test_late_success_is_a_stop_and_routes_to_owned_rollback(self):
        p = shell('''
. "$1/complete_inactive.sh"
forward_pass() { return 0; }
require_staging_window() { return 3; }
owns_recovery_journal() { return 0; }
revert_owned() { echo ROLLBACK; }
coordinate 5 "$1"
''')
        self.assertEqual(p.returncode, 3, p.stderr)
        self.assertIn("ROLLBACK", p.stdout)
        self.assertNotIn("INACTIVE_STAGING_PASS", p.stdout)
