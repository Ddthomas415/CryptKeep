"""Offline tests of cutoff_proof.evaluate() on synthetic records (no systemd). Run: python3 test_cutoff_proof.py"""
import copy, sys
sys.path.insert(0, ".")
import cutoff_proof as cp
T0 = 5_000_000_000; FIRE = T0 + 20 * 60 * 1_000_000          # monotonic us; baseline at T0, cutoff 20 min later
def unit(state="active", pid=100, inv="a", nr="0", inactive=0, procs=None):
    return {"ActiveState": state, "MainPID": str(pid if state == "active" else 0), "InvocationID": inv, "NRestarts": nr,
            "InactiveEnterTimestampMonotonic": str(inactive), "procs": procs if procs is not None else ([pid] if state == "active" else [])}
def snap(t, states=None, pids=None):
    u = {}
    for i, name in enumerate(cp.SIX):
        st = (states or {}).get(name, "active" if name in cp.LONG else "inactive")
        u[name] = unit(st, (pids or {}).get(name, 100 + i), inv=f"inv{i}")
    return {"mono_us": t, "units": u, "jobs": []}
def good():
    base = snap(T0)
    samples = [snap(FIRE - 120_000_000 + k * 1_000_000) for k in range(119)]       # 11:56:00 .. 11:57:58, 1 s apart
    start, end = FIRE + 200_000, FIRE + 4_000_000
    after = snap(end + 500_000, states={u: "inactive" for u in cp.SIX})
    for i, u in enumerate(cp.LONG): after["units"][u]["InactiveEnterTimestampMonotonic"] = str(start + 1_000_000 + i)
    q = [snap(end + 1_000_000, states={u: "inactive" for u in cp.SIX}), snap(end + 6_300_000, states={u: "inactive" for u in cp.SIX})]
    return {"baseline": base, "samples": samples, "cutoff_start_realtime": cp.FIRE_REALTIME + 0.2,
            "cutoff": {"ExecMainStartTimestampMonotonic": str(start), "ExecMainExitTimestampMonotonic": str(end), "User": "cbp-smoke-stop",
                       "Result": "success", "ExecMainStatus": "0"},
            "timer": {"LastTriggerUSec": "Mon 2026-11-30 11:58:00 UTC"}, "after": after,
            "journal_cutoff": [{"MESSAGE": "Starting"}], "journal_timer": [{"MESSAGE": "Triggering"}],
            "journal_units": {u: [{"JOB_TYPE": "stop", "JOB_RESULT": "done", "__MONOTONIC_TIMESTAMP": str(start + 1_500_000)}] for u in cp.LONG},
            "quiescence": q, "pids_alive_after": [], "operator_actions": ""}
cases = {}
r = good(); cases["S0 good drill"] = (r, "PASS", None)
r = good(); strat = cp.LONG[1]
for s in r["samples"][60:]: s["units"][strat] = unit("inactive", inv="inv1")
r["journal_units"][strat] = [{"JOB_TYPE": "stop", "JOB_RESULT": "done", "__MONOTONIC_TIMESTAMP": str(FIRE - 60_000_000)}]
r["after"]["units"][strat]["InactiveEnterTimestampMonotonic"] = str(FIRE - 60_000_000)
cases["S1 strategy exited at 11:57:00, before the cutoff"] = (r, "FAIL", "E4")
r = good(); r["samples"] = r["samples"][:110]; cases["S2 last sample 10 s before cutoff"] = (r, "FAIL", "E3")
r = good(); r["samples"][-1]["units"][cp.LONG[2]]["MainPID"] = "999"; r["samples"][-1]["units"][cp.LONG[2]]["NRestarts"] = "1"
cases["S3 paper engine restarted (new PID)"] = (r, "FAIL", "E5")
r = good(); r["cutoff"]["User"] = "root"; cases["S4 cutoff ran as root"] = (r, "FAIL", "E7")
r = good()
for u in cp.LONG: r["journal_units"][u][0]["__MONOTONIC_TIMESTAMP"] = str(FIRE - 5_000_000)
cases["S5 stops done by someone else at 11:57:55"] = (r, "FAIL", "E11")
r = good(); r["quiescence"][1]["units"][cp.LONG[0]] = unit("active", 555); cases["S6 publisher active again after stop"] = (r, "FAIL", "E14")
r = good(); r["cutoff_start_realtime"] = cp.FIRE_REALTIME - 480; cases["S7 cutoff started at 11:50 (not by timer)"] = (r, "FAIL", "E9")
r = good(); r["cutoff"]["Result"] = "exit-code"; r["cutoff"]["ExecMainStatus"] = "1"; cases["S8 cutoff systemctl failed (e.g. polkit denied)"] = (r, "FAIL", "E8")
r = good(); r["journal_timer"] = []; cases["S9 timer journal missing"] = (r, "FAIL", "E10")
r = good(); r["cutoff"]["ExecMainExitTimestampMonotonic"] = str(int(r["cutoff"]["ExecMainStartTimestampMonotonic"]) + 80_000_000)
cases["S10 cutoff took 80 s"] = (r, "FAIL", "E13")
r = good(); r["quiescence"][0]["units"][cp.LONG[1]]["ActiveState"] = "failed"; cases["S11 strategy failed instead of stopping"] = (r, "FAIL", "E14")
r = good(); r["operator_actions"] = "11:57 manual stop"; cases["S12 operator acted"] = (r, "FAIL", "E16")
r = good(); r["pids_alive_after"] = [100]; cases["S13 baseline PID still alive"] = (r, "FAIL", "E15")
ok = 0
for name, (rec, want, check) in cases.items():
    verdict, bad, _ = cp.evaluate(copy.deepcopy(rec))
    hit = verdict == want and (check is None or any(b.startswith(check + " ") for b in bad))
    ok += hit; print(("ok  " if hit else "BAD ") + f"{name}: {verdict}" + (f" via {[b.split(' ')[0] for b in bad]}" if bad else ""))
print(f"{ok}/{len(cases)} cases as expected"); sys.exit(0 if ok == len(cases) else 1)
