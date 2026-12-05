#!/usr/bin/env python3
"""Read-only cutoff observer; evaluator follows the 2026-11-27 acceptance freeze.
A PASS covers the observed shutdown, not the separate preflight and host proof.
Issuer is by procedure, not technically attributed. A journal arming message
cannot establish a trigger, and a trigger or successful exit cannot establish
quiescence. Uncertain shutdown evidence fails the verdict.
Only baseline/watch query the local system.
Use a fresh private receipt directory per attempt; never retry into an old record.
"""
import argparse
from contextlib import contextmanager
import ctypes
import json
import math
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time

import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("release_params", Path(__file__).with_name("release_params.py"))
params = _ilu.module_from_spec(_spec); _spec.loader.exec_module(params)   # pinned run record (item 5); beside this file
P = params.PREFIX
LONG = [P + suffix for suffix in ("-publisher.service", "-breakout-default-btc-strategy.service",
                                  "-breakout-default-btc-paper.service")]
SIX = LONG + [P + "-rules-refresh.service", P + "-rules-refresh.timer", P + ".target"]
CUT, TIMER = P + "-cutoff.service", P + "-cutoff.timer"
FIRE_REALTIME = params.FIRE
OUTER = FIRE_REALTIME + 120
GAP = 3_000_000
UNIT = "Id LoadState ActiveState SubState MainPID NRestarts InvocationID ControlGroup ExecMainStartTimestampMonotonic InactiveEnterTimestampMonotonic"
CUT_FIELDS = "Id LoadState User Result InvocationID ExecMainCode ExecMainStatus ExecMainStartTimestampMonotonic ExecMainExitTimestampMonotonic"
TIMER_FIELDS = "Id LoadState Unit InvocationID"
ISSUER_LIMIT = "issuer: by procedure, not technically attributed"
SEPARATE_HOST_EVIDENCE = (
    "Frozen release/window and exact effective overlay and roster, including six stop operands",
    "Trustworthy UTC and no sleep; armed/waiting with future NextElapse before activation",
    "Exact noninteractive stop grant without root fallback; operator coverage and other accounts unchanged",
    "No early start, window reuse, re-anchoring, extension, or restart after deadline or missed cutoff",
)


def hm(ts):
    return time.strftime("%H:%M", time.gmtime(ts))


def mono():
    return time.monotonic_ns() // 1000


def boot():
    return Path("/proc/sys/kernel/random/boot_id").read_text().strip().replace("-", "")


def run(args, deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError("collection deadline")
    return subprocess.run(args, check=True, capture_output=True, text=True, timeout=min(2, remaining),
                          env={"LC_ALL": "C", "PATH": "/usr/bin:/bin", "SYSTEMD_COLORS": "0"}).stdout


def show(unit, fields, deadline):
    out = run(["/usr/bin/systemctl", "show", "--all", "--property=" + ",".join(fields.split()), unit], deadline)
    row = dict(line.split("=", 1) for line in out.splitlines())
    if row.get("Id") != unit or row.get("LoadState") != "loaded":
        raise ValueError("unidentified unit: " + unit)
    return row


def timer_status(deadline):
    row = show(TIMER, TIMER_FIELDS, deadline)
    bus = "org.freedesktop.systemd1"
    suffix = "".join(c if c.isascii() and c.isalnum() else f"_{ord(c):02x}" for c in TIMER)
    key = "LastTriggerUSecMonotonic"
    # Read the typed property; systemctl show formats this value as a timespan.
    result = json.loads(run(["/usr/bin/busctl", "--system", "--json=short", "get-property", bus,
                             "/org/freedesktop/systemd1/unit/" + suffix, bus + ".Timer", key], deadline))
    if not isinstance(result, dict) or result.get("type") != "t":
        raise ValueError("unexpected timer trigger D-Bus type")
    tick = result.get("data")
    if type(tick) is not int or not 0 <= tick < 2**64:
        raise ValueError("invalid timer trigger microseconds")
    row[key] = str(tick)
    return row


@contextmanager
def hold_unit_evidence(deadline):
    # A connection-scoped RefUnit pins manager metadata, not the unit's active state.
    remaining_until = min(deadline, time.monotonic()+2)
    if remaining_until <= time.monotonic():
        raise TimeoutError("unit evidence reference deadline")
    if os.environ.get("DBUS_SYSTEM_BUS_ADDRESS"):
        raise ValueError("unit evidence requires the default local system bus")
    lib = ctypes.CDLL("libsystemd.so.0")
    ptr, string = ctypes.c_void_p, ctypes.c_char_p
    lib.sd_bus_open_system.argtypes = [ctypes.POINTER(ptr)]
    lib.sd_bus_set_allow_interactive_authorization.argtypes = [ptr, ctypes.c_int]
    lib.sd_bus_set_method_call_timeout.argtypes = [ptr, ctypes.c_uint64]
    lib.sd_bus_call_method.argtypes = [ptr, string, string, string, string, ptr, ptr, string]
    lib.sd_bus_close_unref.argtypes = [ptr]
    lib.sd_bus_close_unref.restype = ptr

    def checked(rc, operation):
        if rc < 0:
            raise OSError(-rc, operation + ": " + os.strerror(-rc))

    bus = ptr()
    try:
        checked(lib.sd_bus_open_system(ctypes.byref(bus)), "open system evidence bus")
        checked(lib.sd_bus_set_allow_interactive_authorization(bus, 0), "disable interactive authorization")
        for unit in (TIMER, CUT, *SIX):
            remaining_us = int((remaining_until-time.monotonic())*1_000_000)
            if remaining_us <= 0:
                raise TimeoutError("unit evidence reference deadline")
            checked(lib.sd_bus_set_method_call_timeout(bus, remaining_us), "set reference timeout")
            checked(lib.sd_bus_call_method(
                bus, b"org.freedesktop.systemd1", b"/org/freedesktop/systemd1",
                b"org.freedesktop.systemd1.Manager", b"RefUnit", None, None, b"s",
                string(unit.encode("ascii"))), "reference " + unit)
        yield
    finally:
        if bus:
            lib.sd_bus_close_unref(bus)


def cgroup_procs(unit, cg, root=Path("/sys/fs/cgroup")):
    # These system services have the default system.slice; do not follow arbitrary paths.
    expected = "/system.slice/" + unit
    if cg not in ("", expected):
        raise ValueError("unexpected cgroup: " + cg)
    parent = root / "system.slice"
    if not (root / "cgroup.controllers").is_file():
        raise ValueError("cgroup v2 required")
    if unit not in os.listdir(parent):
        if cg:
            raise ValueError("advertised cgroup missing")
        return []
    def visit(path):
        if path.is_symlink():
            raise ValueError("unexpected cgroup symlink")
        values = [int(x) for x in (path / "cgroup.procs").read_text().split()]
        with os.scandir(path) as entries:
            for entry in entries:
                if entry.is_symlink():
                    raise ValueError("unexpected cgroup symlink")
                if entry.is_dir(follow_symlinks=False):
                    values.extend(visit(Path(entry.path)))
        return values
    return sorted(set(visit(parent / unit)))


def sample(deadline):
    s = {"boot": boot(), "mono_us": mono(), "realtime": time.time(), "units": {}}
    for unit in SIX:
        row = show(unit, UNIT, deadline)
        cg = row.get("ControlGroup", "") if unit in (P+".target", P+"-rules-refresh.timer") else row["ControlGroup"]
        row["procs"] = cgroup_procs(unit, cg)
        s["units"][unit] = row
    jobs = run(["/usr/bin/systemctl", "list-jobs", "--no-legend", "--plain", "--no-pager"], deadline)
    s["jobs"] = matching_jobs(jobs)
    s["end_us"] = mono()
    return s


def matching_jobs(output):
    matches = []
    for line in output.splitlines():
        fields = line.split()
        if len(fields) != 4 or not fields[0].isascii() or not fields[0].isdigit():
            raise ValueError("unrecognized list-jobs row")
        if fields[1] in {*SIX, CUT, TIMER}:
            matches.append(line)
    return matches


def journal(unit, bid, deadline):
    out = run(["/usr/bin/journalctl", "-b", bid, "-u", unit, "--since", params.JOURNAL_SINCE,
               "--no-pager", "-o", "json"], deadline)
    return [json.loads(line) for line in out.splitlines()]


def ident(s):
    return isinstance(s, str) and re.fullmatch("[0-9a-f]{32}", s) and int(s, 16) != 0


def number(x):
    if type(x) not in (int, str) or not re.fullmatch("[0-9]+", str(x)):
        raise ValueError("invalid unsigned integer")
    return int(x)


def evaluate(r):
    missing, failed, good = [], [], []
    def check(name, fn, negative=False):
        try:
            ok = fn()
        except (KeyError, TypeError, IndexError, ValueError, AttributeError, OverflowError):
            missing.append(name)
            return
        (good if ok else failed if negative else missing).append(name)

    b = lambda: r["baseline"]
    watch = lambda: r["samples"]
    start = lambda: number(r["cutoff"]["ExecMainStartTimestampMonotonic"])
    end = lambda: number(r["cutoff"]["ExecMainExitTimestampMonotonic"])
    bid = lambda: b()["boot"]
    def snapshots():
        return [b(), *watch(), r["after"], *r["quiescence"]]
    def window(s):
        return number(s["mono_us"]), number(s["end_us"])
    def cover():
        w = watch()
        a = w[0]
        # Require collection spanning the start AND end of the watch window.
        return (FIRE_REALTIME-123 <= a["realtime"] <= FIRE_REALTIME-117 and
                window(b())[1] < window(a)[0] and window(w[-1])[1] >= start() and
                all(0 < y["mono_us"]-x["mono_us"] <= GAP and x["end_us"] <= y["mono_us"]
                    for x, y in zip(w, w[1:])) and
                any(0 < start()-s["end_us"] <= GAP for s in w))
    def live():
        for s in [b(), *(x for x in watch() if x["end_us"] < start())]:
            if (any(s["units"][u]["ActiveState"] == "failed" for u in SIX) or
                    any(s["units"][u]["ActiveState"] != "active" for u in (P+".target", P+"-rules-refresh.timer"))):
                return False
            ids, pids = set(), set()
            for u in LONG:
                x, y = s["units"][u], b()["units"][u]
                pid = number(x["MainPID"])
                if not (x["ActiveState"] == "active" and x["SubState"] == "running" and
                        x["ControlGroup"] == "/system.slice/"+u and pid > 0 and pid in x["procs"] and
                        ident(x["InvocationID"]) and number(x["NRestarts"]) >= 0 and
                        0 < number(x["ExecMainStartTimestampMonotonic"]) <= b()["mono_us"] and
                        all(x[k] == y[k] for k in ("InvocationID","MainPID","NRestarts","ExecMainStartTimestampMonotonic"))):
                    return False
                ids.add(x["InvocationID"])
                pids.add(pid)
            if len(ids) != len(LONG) or len(pids) != len(LONG):
                return False
        return True
    def journal_saved(u, earliest, invocation):
        rows = r["journals"][u]
        if not isinstance(rows, list):
            return False
        for e in rows:
            if e["_BOOT_ID"] != bid() or not earliest <= number(e["__MONOTONIC_TIMESTAMP"]) <= r["after"]["end_us"]:
                continue
            if e.get("_PID") == "1" and e.get("UNIT") == u and e.get("INVOCATION_ID", invocation) == invocation:
                return True
            if e.get("_SYSTEMD_UNIT") == u and e.get("_SYSTEMD_INVOCATION_ID") == invocation:
                return True
        return False
    def trigger():
        t = r["timer"]
        tick = number(t["LastTriggerUSecMonotonic"])
        return (t["Id"] == TIMER and t["LoadState"] == "loaded" and t["Unit"] == CUT and ident(t["InvocationID"])
                and 0 < tick <= start() <= tick + GAP and
                all(FIRE_REALTIME <= s["realtime"] + (tick-s["mono_us"])/1e6 <= FIRE_REALTIME+3
                    for s in watch()))
    def quiet():
        q = r["quiescence"]
        last_watch = watch()[-1]
        return (len(q) == 2 and end() <= r["after"]["mono_us"] <= r["after"]["end_us"] <= q[0]["mono_us"]
                and q[1]["mono_us"]-q[0]["end_us"] >= 5_000_000
                and q[1]["realtime"] + (q[1]["end_us"]-q[1]["mono_us"])/1e6 <= OUTER and
                last_watch["realtime"] + (q[1]["end_us"]-last_watch["mono_us"])/1e6 <= OUTER and
                all(s["jobs"] == [] and all(s["units"][u]["ActiveState"] == "inactive" and
                    s["units"][u]["procs"] == [] for u in SIX) for s in [r["after"], *q]))
    check("completed collection", lambda: r["phase"] == "complete" and "error" not in r)
    check("same boot, complete ordered snapshot bounds and six loaded identities", lambda: ident(bid()) and
          all(s["boot"] == bid() and 0 < window(s)[0] <= window(s)[1] <= window(s)[0]+GAP and
              type(s["realtime"]) in (int,float) and math.isfinite(s["realtime"]) and
              set(s["units"]) == set(SIX) and all(x["Id"] == u and x["LoadState"] == "loaded"
              for u,x in s["units"].items()) for s in snapshots()))
    check(f"baseline {hm(FIRE_REALTIME-1200)}-{hm(FIRE_REALTIME-1080)} UTC", lambda: FIRE_REALTIME-1200 <= b()["realtime"] <= FIRE_REALTIME-1080)
    check("continuous watch", cover)
    check("same live baseline processes and healthy roster before cutoff start", live)
    check("cutoff identity and bounded successful execution", lambda: r["cutoff"]["Id"] == CUT and
          r["cutoff"]["LoadState"] == "loaded" and ident(r["cutoff"]["InvocationID"]) and
          r["cutoff"]["User"] == params.STOP and r["cutoff"]["ExecMainCode"] == "1" and
          r["cutoff"]["ExecMainStatus"] == "0" and r["cutoff"]["Result"] == "success" and
          0 < start() < end() <= start()+75_000_000 and all(FIRE_REALTIME <=
          s["realtime"]+(start()-s["mono_us"])/1e6 <= FIRE_REALTIME+3 for s in watch()))
    check("scheduled timer trigger", trigger)
    check("timer journal saved separately", lambda: journal_saved(TIMER, 1, r["timer"]["InvocationID"]))
    check("cutoff journal for this execution", lambda: journal_saved(CUT, max(1, start()-GAP), r["cutoff"]["InvocationID"]))
    check("six unit journal queries and observed baseline service stops", lambda:
          all(isinstance(r["journals"][u],list) for u in SIX) and
          all(start() <= number(r["after"]["units"][u]["InactiveEnterTimestampMonotonic"]) <= end() for u in LONG))
    check("post-exit recursive quiescence", quiet)
    check("baseline PID probes", lambda: r["pids_alive_after"] == {str(number(b()["units"][u]["MainPID"])): False
          for u in LONG} and all(v is False for v in r["pids_alive_after"].values()))
    check("explicit operator declaration", lambda: r["operator_actions"] == "none")
    check("no reported intervention", lambda: r["operator_actions"] in (None,"","none"), True)
    # Only classify positive observations as failures; missing rows stay unknown.
    check("no observed cutoff execution failure", lambda: r["cutoff"]["Result"] in ("","success")
          and number(r["cutoff"]["ExecMainStatus"]) == 0, True)
    check("no surviving baseline PID reported", lambda: not any(v is True for v in
          r["pids_alive_after"].values()), True)
    check("no observed residual unit activity", lambda: not any(
          x.get("ActiveState") in ("active","activating","deactivating","failed") or
          isinstance(x.get("procs"),list) and bool(x["procs"])
          for s in r["quiescence"] for x in s["units"].values()), True)
    # Procedure is not attribution. Do not consume caller-supplied issuer or causal flags.
    return ("FAIL" if failed or missing else "PASS"), failed + missing, good


def save(path, data):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            json.dump(data, f, separators=(",", ":"), allow_nan=False)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            tmp.unlink()
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def collect(mode, out):
    path = out / "record.json"
    if mode == "baseline":
        out.mkdir(mode=0o700, exist_ok=True)
        with path.open("x") as f:
            json.dump({"phase":"baseline-started"}, f)
        r = {"phase":"baseline-started"}
    else:
        r = json.loads(path.read_text())
        if mode == "evaluate":
            return r
        if r["phase"] != "baseline":
            raise ValueError("watch needs a fresh completed baseline")
        (out / "watch.started").touch(exist_ok=False)
    try:
        if mode == "baseline":
            r.update(baseline=sample(time.monotonic()+10), phase="baseline")
        else:
            r.update(phase="watch", samples=[], journals={}, quiescence=[],
                     operator_actions=os.environ.get("OPERATOR_ACTIONS"))
            save(path,r)
            now = time.time()
            if not FIRE_REALTIME-123 <= now <= FIRE_REALTIME-117:
                raise ValueError("outside initial watch window")
            deadline = time.monotonic() + OUTER-now
            with hold_unit_evidence(deadline):
                armed = show(TIMER, TIMER_FIELDS + " ActiveState SubState", deadline)
                if ((armed["ActiveState"], armed["SubState"], armed["Unit"]) != ("active", "waiting", CUT)
                        or not ident(armed["InvocationID"])):
                    raise ValueError("armed cutoff timer identity unavailable")
                r["timer_armed"] = armed
                save(path,r)
                while True:
                    s = sample(deadline)
                    r["samples"].append(s)
                    save(path,r)
                    c = show(CUT,CUT_FIELDS,deadline)
                    if number(c["ExecMainStartTimestampMonotonic"]) and s["end_us"] >= number(c["ExecMainStartTimestampMonotonic"]):
                        break
                    time.sleep(1)
                while not number(c["ExecMainExitTimestampMonotonic"]):
                    time.sleep(0.25)
                    c = show(CUT,CUT_FIELDS,deadline)
                r["cutoff"] = c
                save(path,r)
                timer = timer_status(deadline)
                if timer["InvocationID"] != armed["InvocationID"]:
                    raise ValueError("cutoff timer invocation changed during collection")
                r["timer"] = timer
                save(path,r)
                r["after"] = sample(deadline)
                save(path,r)
                for u in [CUT,TIMER,*SIX]:
                    r["journals"][u] = journal(u,r["baseline"]["boot"],deadline)
                    save(path,r)
                for delay in (0,5.2):
                    time.sleep(delay)
                    r["quiescence"].append(sample(deadline))
                    save(path,r)
                r["pids_alive_after"] = {}
                for u in LONG:
                    pid = number(r["baseline"]["units"][u]["MainPID"])
                    if pid <= 0:
                        raise ValueError("invalid baseline PID")
                    try:
                        os.kill(pid,0)
                        alive = True
                    except ProcessLookupError:
                        alive = False
                    r["pids_alive_after"][str(pid)] = alive
            r["phase"] = "complete"
    except (Exception, KeyboardInterrupt) as exc:
        r.update(phase="partial", error=f"{type(exc).__name__}: {exc}")
    save(path,r)
    return r


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("mode", choices=("baseline","watch","evaluate"))
    p.add_argument("out",type=Path)
    args = p.parse_args()
    r = collect(args.mode,args.out)
    if args.mode == "baseline" and r["phase"] == "baseline":
        return 0
    verdict,bad,good = evaluate(r)
    report = {"verdict":verdict, "scope":"shutdown evidence only; not a host drill verdict",
              "issuer_limitation":ISSUER_LIMIT, "separate_host_evidence_required":SEPARATE_HOST_EVIDENCE,
              "not_proven_or_failed":bad,"observed":good}
    save(args.out/"verdict.json",report)
    print(json.dumps(report,indent=2))
    if args.mode != "evaluate" and verdict != "PASS":
        print("OPERATOR: shutdown not proven; check the six units and follow the supervised manual-stop procedure.")
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
