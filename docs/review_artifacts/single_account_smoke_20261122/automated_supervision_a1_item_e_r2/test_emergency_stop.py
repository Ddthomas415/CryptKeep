"""Offline fixtures; no root, real systemctl, network, or host cgroup needed."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("emergency_stop.sh")
PREFIX = "cbp-smoke-sm261129d01"
SIX = [
    PREFIX + suffix for suffix in (
        "-breakout-default-btc-paper.service", "-breakout-default-btc-strategy.service",
        "-publisher.service", "-rules-refresh.service", "-rules-refresh.timer", ".target",
    )
]
STOP_LINE = "ExecStart=/usr/bin/systemctl --system --no-ask-password stop -- " + " ".join(SIX)
HARNESS = r"""
source "$SCRIPT"
REL=sm261129d01
P=cbp-smoke-$REL
load_six "$FIX/cutoff" || exit 3
CG="$FIX/cgroup"
stat() {
  if [[ $1 == -f ]]; then echo cgroup2fs; else command stat "$@"; fi
}
open_record() {
  [[ ${NO_LOG:-} != yes ]] || return 1
  OUT="$FIX/record"
  exec 3>>"$OUT"
}
stop_six() {
  printf '%s\n' "${UNITS[@]}" >>"$FIX/stops"
  return "${STOP_RC:-0}"
}
sleep() { printf '%s\n' "$1" >>"$FIX/sleeps"; }
mgr() {
  if [[ $1 == list-jobs ]]; then
    [[ ${JOBS_FAIL:-} != yes ]] || return 1
    cat "$FIX/jobs"
  else
    [[ ${SHOW_FAIL:-} != yes ]] || return 1
    cat "$FIX/${@: -1}"
  fi
}
run_stop
"""


class ItemETests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.slice = self.root / "cgroup/system.slice"
        self.slice.mkdir(parents=True)
        (self.root / "cutoff").write_text(STOP_LINE + "\n")
        (self.root / "jobs").touch()
        for unit in SIX:
            self.status(unit)

    def status(self, unit, *, state="inactive", cg="", pid=0, loaded="loaded"):
        proc = f"ControlGroup={cg}\nMainPID={pid}\n" if unit.endswith(".service") else ""
        (self.root / unit).write_text(f"Id={unit}\nLoadState={loaded}\nActiveState={state}\n{proc}")

    def run_fixture(self, **overrides):
        return subprocess.run(
            ["/bin/bash", "-c", HARNESS], capture_output=True, text=True, timeout=10,
            env={**os.environ, "SCRIPT": str(SCRIPT), "FIX": str(self.root), **overrides},
        )

    def assert_stopped_not_clean(self, **overrides):
        result = self.run_fixture(**overrides)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertNotIn("QUIESCENT_CLEAN", result.stdout)
        self.assertEqual((self.root / "stops").read_text().splitlines(), SIX)

    def test_clean_removed_and_empty_subtrees(self):
        group = self.slice / SIX[0]
        group.mkdir()
        (group / "cgroup.events").write_text("populated 0\nfrozen 0\n")
        result = self.run_fixture()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("QUIESCENT_CLEAN", result.stdout)
        self.assertIn("QUIESCENT_CLEAN", (self.root / "record").read_text())
        self.assertEqual((self.root / "stops").read_text().splitlines(), SIX)
        self.assertEqual((self.root / "sleeps").read_text().splitlines(), ["5"])
        self.assertEqual(result.stdout.count("quiescence sample"), 2)

    def test_failed_unit_is_stopped_after_failure(self):
        self.status(SIX[0], state="failed")
        result = self.run_fixture()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("RESULT: STOPPED_AFTER_FAILURE", result.stdout)
        self.assertIn("RESULT: STOPPED_AFTER_FAILURE", (self.root / "record").read_text())
        self.assertNotIn("QUIESCENT_CLEAN", result.stdout)

    def test_unreadable_events_not_empty(self):
        group = self.slice / SIX[0]
        (group / "cgroup.events").mkdir(parents=True)
        self.assert_stopped_not_clean()

    def test_advertised_cgroup_missing(self):
        self.status(SIX[0], cg="/system.slice/" + SIX[0])
        self.assert_stopped_not_clean()

    def test_child_population_even_when_manager_cgroup_is_blank(self):
        group = self.slice / SIX[0]
        (group / "child").mkdir(parents=True)
        (group / "cgroup.procs").touch()
        (group / "cgroup.events").write_text("populated 1\nfrozen 0\n")
        (group / "child/cgroup.procs").write_text("1234\n")
        self.assert_stopped_not_clean()

    def test_missing_parent_is_not_evidence_of_removed_cgroups(self):
        self.slice.rmdir()
        self.assert_stopped_not_clean()

    def test_pending_release_job(self):
        (self.root / "jobs").write_text(f"5 {SIX[-1]} start waiting\n")
        self.assert_stopped_not_clean()

    def test_unrelated_job_does_not_block(self):
        (self.root / "jobs").write_text("5 unrelated.service start waiting\n")
        self.assertEqual(self.run_fixture().returncode, 0)

    def test_live_main_pid(self):
        self.status(SIX[0], pid=1234)
        self.assert_stopped_not_clean()

    def test_stop_error(self):
        self.assert_stopped_not_clean(STOP_RC="1")

    def test_job_query_failure(self):
        self.assert_stopped_not_clean(JOBS_FAIL="yes")

    def test_unit_query_failure(self):
        self.assert_stopped_not_clean(SHOW_FAIL="yes")

    def test_unloaded_unit(self):
        self.status(SIX[0], loaded="not-found")
        self.assert_stopped_not_clean()

    def test_evidence_unavailable_does_not_prevent_stop(self):
        self.assert_stopped_not_clean(NO_LOG="yes")

    def test_mismatched_operand_never_dispatches(self):
        (self.root / "cutoff").write_text(STOP_LINE.replace(SIX[0], SIX[1]) + "\n")
        self.assertEqual(self.run_fixture().returncode, 3)
        self.assertFalse((self.root / "stops").exists())

    def check_log_dir(self, path, owner_mode):
        command = 'source "$SCRIPT"; stat() { echo "$OWNER_MODE"; }; trusted_log_dirs "$FIX"'
        return subprocess.run(
            ["/bin/bash", "-c", command], timeout=10,
            env={**os.environ, "SCRIPT": str(SCRIPT), "FIX": str(path), "OWNER_MODE": owner_mode},
        ).returncode

    def test_protected_log_directory(self):
        self.assertEqual(self.check_log_dir(self.root, "0:755"), 0)
        self.assertNotEqual(self.check_log_dir(self.root, "1:755"), 0)
        self.assertNotEqual(self.check_log_dir(self.root, "0:775"), 0)
        self.assertNotEqual(self.check_log_dir(self.root, "0:757"), 0)
        alias = self.root / "alias"
        alias.symlink_to(self.root)
        self.assertNotEqual(self.check_log_dir(alias, "0:755"), 0)


if __name__ == "__main__":
    unittest.main()
