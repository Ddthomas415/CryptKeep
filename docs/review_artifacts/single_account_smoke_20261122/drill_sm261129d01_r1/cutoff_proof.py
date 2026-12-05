#!/usr/bin/env python3
"""Cutoff proof for drill sm261129d01 (run as root on the host).

  cutoff_proof.py baseline OUT   right after the target starts (11:38-11:40 UTC): records the live processes
  cutoff_proof.py watch OUT      from 11:56 UTC: samples every second until the cutoff service starts, waits for it
                                 to finish (outer limit 12:00:00 UTC), saves journals, takes two quiescence samples
                                 5 s apart, then writes OUT/record.json and the verdict
  cutoff_proof.py evaluate OUT   recompute the verdict from OUT/record.json (pure; used by the offline tests)

PASS requires every check in evaluate(). A manual stop, a process that exited before the cutoff, a restart, a stop
not inside the cutoff service's own run, a late or failed cutoff, or any non-quiet sample is FAIL.
Timestamps: systemd *Monotonic fields and sample times are CLOCK_MONOTONIC microseconds (same clock)."""
import json, os, subprocess, sys, time

REL = "sm261129d01"; P = f"cbp-smoke-{REL}"
LONG = [f"{P}-publisher.service", f"{P}-breakout-default-btc-strategy.service", f"{P}-breakout-default-btc-paper.service"]
SIX = [f"{P}-breakout-default-btc-paper.service", f"{P}-breakout-default-btc-strategy.service", f"{P}-publisher.service",
       f"{P}-rules-refresh.service", f"{P}-rules-refresh.timer", f"{P}.target"]
CUT, TIMER = f"{P}-cutoff.service", f"{P}-cutoff.timer"
FIRE_REALTIME = 1796039880          # 2026-11-30T11:58:00Z
OUTER = FIRE_REALTIME + 120         # 12:00:00Z
STOP_BUDGET_US = 75_000_000         # cutoff TimeoutStartSec
SAMPLE_GAP_US = 3_000_000           # last pre-fire sample must be this close to the cutoff start
UNIT_PROPS = ["Id", "ActiveState", "SubState", "MainPID", "NRestarts", "InvocationID", "ControlGroup",
              "ExecMainStartTimestampMonotonic", "InactiveEnterTimestampMonotonic", "Result"]
CUT_PROPS = ["ActiveState", "Result", "ExecMainCode", "ExecMainStatus", "User", "InvocationID",
             "ExecMainStartTimestampMonotonic", "ExecMainExitTimestampMonotonic", "ExecMainStartTimestamp"]
TIMER_PROPS = ["ActiveState", "LastTriggerUSec", "LastTriggerUSecMonotonic", "Result"]
SYSTEMCTL = os.environ.get("SYSTEMCTL", "systemctl"); JOURNALCTL = os.environ.get("JOURNALCTL", "journalctl")


def mono_us():
    return int(time.clock_gettime(time.CLOCK_MONOTONIC) * 1_000_000)


def show(unit, props):
    out = subprocess.run([SYSTEMCTL, "show", "--property=" + ",".join(props), unit], capture_output=True, text=True, check=True).stdout
    return dict(line.split("=", 1) for line in out.splitlines() if "=" in line)


def cgroup_procs(cg):
    if not cg:
        return []
    try:
        return [int(x) for x in open(f"/sys/fs/cgroup{cg}/cgroup.procs").read().split()]
    except FileNotFoundError:
        return []


def sample():
    t = mono_us(); units = {}
    for u in SIX:
        s = show(u, UNIT_PROPS); s["procs"] = cgroup_procs(s.get("ControlGroup", "")); units[u] = s
    jobs = subprocess.run([SYSTEMCTL, "list-jobs", "--no-legend", "--plain"], capture_output=True, text=True).stdout
    return {"mono_us": t, "realtime": time.time(), "units": units, "jobs": [l for l in jobs.splitlines() if P in l]}


def journal(args):
    out = subprocess.run([JOURNALCTL, "-o", "json", "--no-pager", "--since", "2026-11-30 11:25:00 UTC"] + args,
                         capture_output=True, text=True).stdout
    return [json.loads(l) for l in out.splitlines() if l.strip()]


def evaluate(rec):
    """Pure function of the saved record. Returns (verdict, [failed checks], [passed checks])."""
    bad, good = [], []
    def need(cond, name):
        (good if cond else bad).append(name)
    base = rec.get("baseline") or {}
    bu = base.get("units", {})
    need(all(bu.get(u, {}).get("ActiveState") == "active" and int(bu[u].get("MainPID", 0)) > 0 for u in LONG),
         "E1 baseline: publisher, strategy, paper active with a main PID")
    cut = rec.get("cutoff", {})
    start = int(cut.get("ExecMainStartTimestampMonotonic") or 0); end = int(cut.get("ExecMainExitTimestampMonotonic") or 0)
    need(start > 0 and end >= start, "E2 cutoff service ran (start/exit timestamps present)")
    pre = [s for s in rec.get("samples", []) if s["mono_us"] < start] if start else []
    last = pre[-1] if pre else None
    need(last is not None and start - last["mono_us"] <= SAMPLE_GAP_US, f"E3 a sample within {SAMPLE_GAP_US // 1_000_000}s before the cutoff started")
    if last is not None:
        lu = last["units"]
        need(all(lu[u].get("ActiveState") == "active" for u in LONG), "E4 publisher, strategy, paper still active at that sample")
        need(all(lu[u].get("MainPID") == bu.get(u, {}).get("MainPID") and lu[u].get("InvocationID") == bu.get(u, {}).get("InvocationID")
                 and lu[u].get("NRestarts") == bu.get(u, {}).get("NRestarts") for u in LONG),
             "E5 same processes as baseline (MainPID, InvocationID, NRestarts unchanged): no restart, no replacement")
        need(all(s["units"][u].get("ActiveState") == "active" for s in pre for u in LONG),
             "E6 no long-running unit left active state at any sample between 11:56 and the cutoff")
    need(cut.get("User") == "cbp-smoke-stop", "E7 cutoff service effective User is cbp-smoke-stop")
    need(cut.get("Result") == "success" and cut.get("ExecMainStatus") == "0", "E8 cutoff service Result=success, exit status 0")
    trig = rec.get("timer", {})
    rt = rec.get("cutoff_start_realtime")
    need(rt is not None and FIRE_REALTIME <= rt <= FIRE_REALTIME + 3, "E9 cutoff started 11:58:00-11:58:03 UTC (timer, not a manual start)")
    need(bool(rec.get("journal_timer")) and bool(rec.get("journal_cutoff")), "E10 cutoff timer and cutoff service journals saved")
    stops = {u: [int(e["__MONOTONIC_TIMESTAMP"]) for e in rec.get("journal_units", {}).get(u, [])
                 if e.get("JOB_TYPE") == "stop" and e.get("JOB_RESULT") == "done"] for u in LONG}
    need(all(any(start <= t <= end for t in stops[u]) for u in LONG),
         "E11 each long-running unit's stop job completed inside the cutoff service's own run")
    need(all(start <= int(rec.get("after", {}).get("units", {}).get(u, {}).get("InactiveEnterTimestampMonotonic") or 0) <= end for u in LONG),
         "E12 each long-running unit became inactive inside the cutoff run")
    need(end and end - start <= STOP_BUDGET_US, "E13 cutoff finished within 75 s")
    q = rec.get("quiescence", [])
    need(len(q) == 2 and q[1]["mono_us"] - q[0]["mono_us"] >= 5_000_000 and
         all(s["units"][u].get("ActiveState") == "inactive" and not s["units"][u].get("procs") for s in q for u in SIX)
         and all(not s["jobs"] for s in q), "E14 two quiescence samples >=5 s apart: all six inactive (not failed), empty cgroups, no jobs")
    base_pids = [int(bu[u]["MainPID"]) for u in LONG if bu.get(u)]
    need(not any(p in rec.get("pids_alive_after", []) for p in base_pids), "E15 baseline main PIDs no longer exist")
    need(not rec.get("operator_actions"), "E16 no operator stop/start recorded during the window")
    return ("PASS" if not bad else "FAIL"), bad, good


def main():
    mode, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True); path = os.path.join(out, "record.json")
    if mode == "baseline":
        b = sample(); json.dump({"baseline": b}, open(path, "x"), indent=1); print(json.dumps({u: b["units"][u]["ActiveState"] for u in SIX})); return 0
    if mode == "watch":
        rec = json.load(open(path)); rec["samples"] = []
        start0 = int(show(CUT, CUT_PROPS).get("ExecMainStartTimestampMonotonic") or 0)
        while True:                                        # sample until the cutoff service has a new start timestamp
            rec["samples"].append(sample()); c = show(CUT, CUT_PROPS)
            if int(c.get("ExecMainStartTimestampMonotonic") or 0) > start0:
                rec["cutoff_start_realtime"] = time.time() - (mono_us() - int(c["ExecMainStartTimestampMonotonic"])) / 1e6; break
            if time.time() > OUTER:
                break
            time.sleep(1)
        while time.time() < OUTER and show(CUT, ["ActiveState"]).get("ActiveState") in ("activating", "active"):
            time.sleep(0.5)
        rec["cutoff"] = show(CUT, CUT_PROPS); rec["timer"] = show(TIMER, TIMER_PROPS)
        rec["after"] = sample()
        rec["journal_cutoff"] = journal(["-u", CUT]); rec["journal_timer"] = journal(["-u", TIMER])
        rec["journal_units"] = {u: journal([f"UNIT={u}", "_PID=1"]) for u in SIX}
        rec["quiescence"] = [sample()]; time.sleep(5.2); rec["quiescence"].append(sample())
        rec["pids_alive_after"] = [p for p in (int(rec["baseline"]["units"][u]["MainPID"]) for u in LONG) if os.path.exists(f"/proc/{p}")]
        rec["operator_actions"] = os.environ.get("OPERATOR_ACTIONS", "")
        json.dump(rec, open(path, "w"), indent=1)
    rec = json.load(open(path)); verdict, bad, good = evaluate(rec)
    report = {"verdict": verdict, "failed": bad, "passed": good}
    json.dump(report, open(os.path.join(out, "verdict.json"), "w"), indent=1); print(json.dumps(report, indent=1))
    if verdict != "PASS" and time.time() <= OUTER + 60:
        active = [u for u in SIX if rec.get("after", {}).get("units", {}).get(u, {}).get("ActiveState") not in ("inactive", "failed", None)]
        if active:
            print("OPERATOR: units still active -> stop them manually now; the drill is FAIL:", " ".join(active))
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
