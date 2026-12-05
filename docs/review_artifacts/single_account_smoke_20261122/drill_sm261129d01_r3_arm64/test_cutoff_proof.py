"""Offline only: fixture journals are synthetic, not systemd compatibility evidence."""
from contextlib import nullcontext
from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import cutoff_proof as p


B = "a"*32
I = "b"*32
T = "c"*32
START = 2_000_000_000
END = START+1_000_000


def snap(offset, quiet=False):
    t = START+offset*1_000_000
    units = {}
    for i,u in enumerate(p.SIX):
        units[u] = dict(Id=u, LoadState="loaded", ActiveState="inactive" if quiet else "active",
                        SubState="dead" if quiet else "running", MainPID=str(10+i),
                        ControlGroup="/system.slice/"+u, procs=[] if quiet else [10+i],
                        InvocationID=f"{i+1:032x}", NRestarts="0",
                        ExecMainStartTimestampMonotonic="1", InactiveEnterTimestampMonotonic=str(END))
    return dict(mono_us=t,end_us=t+100,realtime=p.FIRE_REALTIME+offset,
                units=units,boot=B,jobs=[])


def event(t,**fields):
    return dict(_BOOT_ID=B,__MONOTONIC_TIMESTAMP=str(t),**fields)


def fixture():
    b = snap(-1190)
    j = {u:[] for u in p.SIX}
    for u in p.LONG:
        j[u] = [event(END,UNIT=u,_PID="1",JOB_TYPE="stop",JOB_RESULT="done",
                      INVOCATION_ID=b["units"][u]["InvocationID"])]
    j[p.TIMER] = [event(START,_PID="1",UNIT=p.TIMER,INVOCATION_ID=T,MESSAGE=p.TIMER+": Timer elapsed.")]
    j[p.CUT] = [event(START,_SYSTEMD_UNIT=p.CUT,_SYSTEMD_INVOCATION_ID=I)]
    return dict(phase="complete",baseline=b,samples=[snap(i) for i in range(-120,1)],
                cutoff=dict(Id=p.CUT,LoadState="loaded",User="cbp-smoke-stop",InvocationID=I,
                            ExecMainCode="1",ExecMainStatus="0",Result="success",
                            ExecMainStartTimestampMonotonic=str(START),ExecMainExitTimestampMonotonic=str(END)),
                timer=dict(Id=p.TIMER,LoadState="loaded",Unit=p.CUT,InvocationID=T,
                           LastTriggerUSecMonotonic=str(START)),after=snap(2,True),
                quiescence=[snap(3,True),snap(9,True)],journals=j,
                operator_actions="none",pids_alive_after={str(i):False for i in range(10,13)})


class Proof(unittest.TestCase):
    def setUp(self):
        self.r = fixture()

    def rejected(self, label):
        verdict, reasons, _ = p.evaluate(self.r)
        self.assertEqual(verdict,"FAIL")
        self.assertTrue(any(x.startswith(label) for x in reasons), reasons)

    def test_complete_shutdown_evidence_passes_without_causal_trace(self):
        self.r["journals"][p.TIMER] = [event(START-1_500_000_000, _PID="1", UNIT=p.TIMER)]
        self.r["journals"][p.CUT] = [event(END, _PID="1", UNIT=p.CUT)]
        for u in p.LONG:
            self.r["journals"][u] = []
        self.r.update(causal=True,stop_issuer=p.CUT)
        verdict, reasons, _ = p.evaluate(self.r)
        self.assertEqual((verdict, reasons), ("PASS", []))

    def test_arming_journal_cannot_substitute_for_trigger(self):
        self.r["journals"][p.TIMER] = [event(START-1_500_000_000, _PID="1", UNIT=p.TIMER, MESSAGE="Armed.")]
        del self.r["timer"]["LastTriggerUSecMonotonic"]
        self.rejected("scheduled timer")

    def test_trigger_does_not_substitute_for_saved_timer_journal(self):
        self.r["journals"][p.TIMER] = []
        self.rejected("timer journal")

    def test_early_and_late_timer(self):
        for tick in (START-1_000_000, START+4_000_000):
            with self.subTest(tick=tick):
                self.r["timer"]["LastTriggerUSecMonotonic"] = str(tick)
                self.rejected("scheduled timer")

    def test_wrong_stop_identity_and_excess_duration(self):
        self.r["cutoff"]["User"] = "root"
        self.rejected("cutoff identity")
        self.r["cutoff"]["User"] = "cbp-smoke-stop"
        self.r["cutoff"]["ExecMainExitTimestampMonotonic"] = str(START+76_000_000)
        self.rejected("cutoff identity")

    def test_baseline_process_already_stopped(self):
        self.r["after"]["units"][p.LONG[0]]["InactiveEnterTimestampMonotonic"] = str(START-1)
        self.rejected("six unit")

    def test_cutoff_journal_missing(self):
        del self.r["journals"][p.CUT]
        self.rejected("cutoff journal")

    def test_r1_one_final_sample(self):
        self.r["samples"] = self.r["samples"][-2:-1]
        self.rejected("continuous watch")

    def test_r1_absent_invocation_everywhere(self):
        for s in [self.r["baseline"],*self.r["samples"]]:
            del s["units"][p.LONG[0]]["InvocationID"]
        self.rejected("same live baseline")

    def test_r1_missing_pid_and_operator(self):
        del self.r["operator_actions"],self.r["pids_alive_after"]
        self.rejected("baseline PID")
        self.rejected("explicit operator")

    def test_operator_intervened(self):
        self.r["operator_actions"] = "manual stop"
        self.assertEqual(p.evaluate(self.r)[0],"FAIL")

    def test_gap_and_intermediate_restart(self):
        del self.r["samples"][10:14]
        self.rejected("continuous watch")
        self.r["samples"][2]["units"][p.LONG[0]]["NRestarts"]="1"
        self.rejected("same live baseline")

    def test_foreign_boot_and_foreign_journals(self):
        self.r["after"]["boot"] = I
        self.rejected("same boot")
        self.r["after"]["boot"] = B
        for unit, field, val, label in [(p.TIMER,"_BOOT_ID",I,"timer journal"),
                (p.CUT,"_SYSTEMD_INVOCATION_ID",T,"cutoff journal")]:
            self.r["journals"][unit][0][field] = val
            self.rejected(label)

    def test_quiet_must_be_positive_and_after_exit(self):
        self.r["quiescence"][0] = snap(-2,True)
        self.rejected("post-exit")
        self.r["quiescence"][0] = snap(3,True)
        del self.r["quiescence"][0]["units"][p.SIX[-1]]["procs"]
        self.rejected("post-exit")

    def test_failed_units_pending_jobs_and_late_quiescence(self):
        for changed in (
            {"ActiveState":"failed"}, {"ActiveState":"active"},
        ):
            with self.subTest(changed=changed):
                self.r = fixture()
                self.r["quiescence"][1]["units"][p.SIX[0]].update(changed)
                self.rejected("post-exit")
        self.r = fixture()
        self.r["quiescence"][1]["jobs"].append("72 pending")
        self.rejected("post-exit")
        self.r["quiescence"][1] = snap(121, True)
        self.rejected("post-exit")
        self.r["quiescence"][1]["realtime"] = p.FIRE_REALTIME+9
        self.rejected("post-exit")

    def test_failed_refresh_before_cutoff(self):
        self.r["samples"][10]["units"][p.P+"-rules-refresh.service"]["ActiveState"] = "failed"
        self.rejected("same live baseline")

    def test_cli_scope_and_exit_status(self):
        with tempfile.TemporaryDirectory() as d, patch.object(sys, "argv", ["cutoff_proof", "evaluate", d]), \
                patch("builtins.print"):
            path = Path(d)
            for action, verdict, code in [("none","PASS",0), ("unknown","FAIL",1)]:
                self.r["operator_actions"] = action
                (path/"record.json").write_text(json.dumps(self.r))
                self.assertEqual(p.main(), code)
                report = json.loads((path/"verdict.json").read_text())
                self.assertEqual(report["verdict"], verdict)
                self.assertIn("not a host drill verdict", report["scope"])
                self.assertEqual(report["issuer_limitation"], "issuer: by procedure, not technically attributed")
                self.assertTrue(report["separate_host_evidence_required"])

    def test_malformed(self):
        for v in (None, [], "", {}, {"samples":[None]}, {"cutoff":{"ExecMainExitTimestampMonotonic":"NaN"}}):
            with self.subTest(v=v):
                self.assertNotEqual(p.evaluate(v)[0],"PASS")

    def test_recursive_cgroup_and_read_failure(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            root=Path(d)
            (root/"cgroup.controllers").touch()
            u=p.LONG[0]
            cg=root/"system.slice"/u
            (cg/"child").mkdir(parents=True)
            (cg/"cgroup.procs").touch()
            (cg/"child/cgroup.procs").write_text("42\n")
            self.assertEqual(p.cgroup_procs(u,"",root),[42])
            (cg/"child/cgroup.procs").unlink()
            with self.assertRaises(OSError):
                p.cgroup_procs(u,"",root)
            with self.assertRaises(ValueError):
                p.cgroup_procs(u,"/../../tmp",root)

    def test_query_errors_and_deadline(self):
        with patch.object(p.subprocess,"run",side_effect=subprocess.CalledProcessError(1,"stub")) as run:
            with self.assertRaises(subprocess.CalledProcessError):
                p.run(["stub"],p.time.monotonic()+1)
            self.assertTrue(run.call_args.kwargs["check"])
            self.assertLessEqual(run.call_args.kwargs["timeout"],1)
            with self.assertRaises(TimeoutError):
                p.run(["stub"],0)
            self.assertEqual(run.call_count,1)

    def test_manager_job_inventory(self):
        line = "72 "+p.LONG[0]+" stop running"
        self.assertEqual(p.matching_jobs(line+"\n73 unrelated.service start waiting"),[line])
        self.assertEqual(p.matching_jobs(""),[])
        with self.assertRaises(ValueError):
            p.matching_jobs("unknown response")

    def test_observed_failures(self):
        for label, row, key, value in [
                ("no observed cutoff execution",self.r["cutoff"],"ExecMainStatus","1"),
                ("no surviving baseline PID",self.r["pids_alive_after"],"10",True),
                ("no observed residual",self.r["quiescence"][1]["units"][p.SIX[0]],"procs",[72])]:
            with self.subTest(label=label):
                old=row[key]
                row[key]=value
                self.assertEqual(p.evaluate(self.r)[0],"FAIL")
                self.rejected(label)
                row[key]=old

    def test_partial_watch_preserves_completed_sample(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as d:
            out=Path(d)
            b=self.r["baseline"]
            s=self.r["samples"][0]
            with patch.object(p,"sample",return_value=b):
                p.collect("baseline",out)
            armed = {**self.r["timer"], "ActiveState": "active", "SubState": "waiting"}
            with patch.object(p.time,"time",return_value=p.FIRE_REALTIME-120), patch.object(p,"sample",return_value=s), \
                    patch.object(p,"hold_unit_evidence",return_value=nullcontext()), \
                    patch.object(p,"show",side_effect=[armed, TimeoutError("mock")]):
                p.collect("watch",out)
            saved=json.loads((out/"record.json").read_text())
            self.assertEqual((saved["phase"],saved["samples"],saved["baseline"]),("partial",[s],b))
            self.assertIn("TimeoutError",saved["error"])
            with self.assertRaises(ValueError):
                p.collect("watch",out)


if __name__ == "__main__":
    unittest.main(verbosity=2)
