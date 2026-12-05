"""Fail-closed stage2 evidence checks. No injectable host commands or bus address."""
import hashlib
import json
import os
import pwd
import shlex
import stat
import subprocess
import sys
from contextlib import ExitStack
from pathlib import Path

ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C", "TZ": "UTC"}
BASE = Path("/etc/systemd/system")
BUS = "org.freedesktop.systemd1"
PREFIX = "cbp-smoke-sm261129d01"
CUT = PREFIX + "-cutoff"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def run(*args):
    return subprocess.run(args, env=ENV, capture_output=True, text=True, timeout=15)


def checked(*args):
    p = run(*args)
    need(p.returncode == 0 and not p.stderr, f"{args}: rc={p.returncode} {p.stderr}")
    return p.stdout


def prop(unit, interface, key):
    suffix = "".join(c if c.isascii() and c.isalnum() else "_%02x" % ord(c) for c in unit)
    raw = checked("/usr/bin/busctl", "--system", "--json=short", "get-property", BUS,
                  "/org/freedesktop/systemd1/unit/" + suffix, BUS + "." + interface, key)
    value = json.loads(raw)["data"]
    print(f"manager {unit} {interface}.{key}={json.dumps(value)}", flush=True)
    return value


def equal(actual, expected, name):
    need(type(actual) is type(expected) and actual == expected, f"{name}: {actual!r} != {expected!r}")


def verify_unit(unit, body, six, get):
    def check(iface, **values):
        for k, v in values.items():
            equal(get(unit, iface, k), v, unit + "." + k)

    drop = [str(BASE / (unit + ".d/80-cutoff.conf"))] if unit in six else []
    check("Unit", Id=unit, LoadState="loaded", ActiveState="inactive", SubState="dead",
          FragmentPath=str(BASE / unit), DropInPaths=drop, NeedDaemonReload=False,
          UnitFileState="static")
    if unit in six:
        need(CUT + ".timer" in get(unit, "Unit", "After"), unit + " missing cutoff ordering")
        expected = [CUT + ".timer"] + ([PREFIX + ".target"] if "Requisite=" in body else [])
        equal(sorted(get(unit, "Unit", "Requisite")), sorted(expected), unit + ".Requisite")
    fields = dict(line.split("=", 1) for line in body.splitlines() if "=" in line)
    if unit.endswith(".service"):
        check("Service", Type=fields["Type"], User=fields["User"], Restart="no",
              ProtectSystem="strict", ProtectHome="yes", NoNewPrivileges=True)
        # PrivateTmp is a boolean on older managers, a mode string on newer ones.
        private = get(unit, "Service", "PrivateTmp")
        need(private is True or private == "yes", unit + ".PrivateTmp")
        argv = shlex.split(fields["ExecStart"])
        # ExecStartEx includes execution flags, unlike the legacy ExecStart array.
        commands = get(unit, "Service", "ExecStartEx")
        need(len(commands) == 1 and commands[0][:3] == [argv[0], argv, []], unit + ".ExecStartEx")
    if unit == CUT + ".service":
        check("Unit", RefuseManualStart=True, TriggeredBy=[CUT + ".timer"],
              Description=fields["Description"])
        check("Service", CapabilityBoundingSet=0, TimeoutStartUSec=75000000,
              StandardOutput="journal", StandardError="journal", RemainAfterExit=False,
              ExecCondition=[], ExecStartPre=[], ExecStartPost=[], ExecReload=[], ExecStop=[], ExecStopPost=[])
    if unit.endswith(".timer"):
        target = fields["Unit"]
        check("Unit", Triggers=[target])
        check("Timer", Unit=target)
        mono = get(unit, "Timer", "TimersMonotonic")
        cal = get(unit, "Timer", "TimersCalendar")
        if unit == CUT + ".timer":
            check("Unit", Description=fields["Description"])
            check("Timer", AccuracyUSec=1000000, RandomizedDelayUSec=0, Persistent=True,
                  RemainAfterElapse=False, OnClockChange=False, OnTimezoneChange=False, WakeSystem=False)
            equal(mono, [], "unexpected monotonic timer")
            need(len(cal) == 1 and len(cal[0]) == 3 and
                 cal[0][:2] == ["OnCalendar", fields["OnCalendar"]], "wrong calendar trigger")
        else:
            equal(cal, [], "refresh calendar")
            equal(sorted((r[0], r[1]) for r in mono),
                  [("OnActiveUSec", 120000000), ("OnUnitActiveUSec", 7200000000)], "refresh triggers")


def matrix(six):
    for unit in six:
        yield "stop", unit, "stop", "allow"
        for verb in ("start", "restart", None, "unknown"):
            yield "stop", unit, verb, "deny"
        yield "paper", unit, "stop", "deny"
    for unit in (CUT + ".timer", CUT + ".service", "ssh.service", None, "unknown"):
        yield "stop", unit, "stop", "deny"
    yield "stop", None, None, "deny"


def subject(pid, uid, root=Path("/proc")):
    directory = root / str(pid)
    def ticks():
        row = (directory / "stat").read_text()
        head, sep, tail = row.rpartition(") ")
        need(sep and head.startswith(f"{pid} (") and tail.split()[0] not in ("X", "Z"), "bad process identity")
        t = int(tail.split()[19])
        need(t > 0, "bad start ticks")
        return t
    start = ticks()
    ids = [line.split()[1:] for line in (directory / "status").read_text().splitlines() if line.startswith("Uid:")]
    equal(ids, [[str(uid)] * 4], "subject UIDs")
    equal(ticks(), start, "subject changed")
    return f"{pid},{start},{uid}"


def probe(token, unit, verb, want, runner=run):
    args = ["/usr/bin/pkcheck", "--action-id", BUS + ".manage-units", "--process", token]
    for k, v in (("unit", unit), ("verb", verb)):
        if v is not None:
            args.extend(["--detail", k, v])
    p = runner(*args)
    got = {0: "allow", 1: "deny", 2: "challenge"}.get(p.returncode, "indeterminate")
    equal(got, want, f"pkcheck {token} unit={unit} verb={verb} rc={p.returncode}")
    print(f"pkcheck {token} unit={unit} verb={verb} rc={p.returncode} {got}", flush=True)


def permissions(m):
    with ExitStack() as stack:
        subjects = {}
        for role, name in (("stop", m["stop_user"]), ("paper", m["service_user"])):
            pw = pwd.getpwnam(name)
            need(pw.pw_uid > 0, "root subject")
            equal(set(os.getgrouplist(name, pw.pw_gid)), {pw.pw_gid}, "unexpected subject groups")
            p = stack.enter_context(subprocess.Popen(["/usr/bin/sleep", "300"], user=pw.pw_uid,
                                    group=pw.pw_gid, extra_groups=os.getgrouplist(name, pw.pw_gid), env=ENV))
            stack.callback(p.kill)
            subjects[role] = p, pw.pw_uid, subject(p.pid, pw.pw_uid)
        need(subjects["stop"][1] != subjects["paper"][1], "shared uid")
        for role, unit, verb, want in matrix(m["stop_operands"]):
            p, uid, token = subjects[role]
            equal(subject(p.pid, uid), token, "subject before")
            probe(token, unit, verb, want)
            equal(subject(p.pid, uid), token, "subject after")


def manager(m, before=False, query=checked, get=prop):
    def ctl(*args):
        return query("/usr/bin/systemctl", "--system", "--no-pager", "--no-legend", "--plain", "--full", *args)
    units = {Path(f["path"]).name: f["utf8"] for f in m["files"] if Path(f["path"]).parent == BASE}
    wanted = set() if before else set(units)
    prefixes = (PREFIX, "cbp-group-a-sm261129d01")
    for cmd in ("list-unit-files", "list-units"):
        rows = ctl(cmd, "--all").splitlines()
        need(rows and all(len(r.split()) >= 2 for r in rows), "unreadable manager inventory")
        found = {r.split()[0] for r in rows if r.split()[0].startswith(prefixes)}
        if cmd == "list-unit-files" or before:
            equal(found, wanted, cmd)
        else:
            need(found <= wanted, "unexpected loaded unit")
    equal(ctl("list-jobs").strip(), "", "queued jobs")
    timers = ctl("list-timers")
    need(not any(s in timers for s in prefixes), "armed drill timer")
    if not before:
        for unit, body in units.items():
            # show loads inactive fragments by name before busctl inspects them.
            equal(ctl("show", "--property=Id", "--value", unit).strip(), unit, "manager identity")
            verify_unit(unit, body, m["stop_operands"], get)


def ledger(path, m):
    rows = [line.split("\t") for line in path.read_text().splitlines()]
    need(rows and all(len(row) == 4 for row in rows), "incomplete ledger")
    equal(rows[0][1:], ["ledger", str(path), "R2"], "not stage1 R2 ledger")
    equal(rows[-1][1:], ["note", "STAGE1_DONE", "-"], "stage1 not last")
    need(sum(row[1:3] == ["note", "STAGE1_DONE"] for row in rows) == 1, "duplicate completion")
    for name in (m["stop_user"], m["service_user"]):
        for kind, db in (("user", "passwd"), ("group", "group")):
            observed = checked("/usr/bin/getent", db, name).rstrip("\n")
            need(observed.startswith(name + ":") and "\n" not in observed, "identity query")
            equal([r[3] for r in rows if r[1:3] == [kind, name]], [observed], "stage1 identity")


def main():
    mode, manifest, *args = sys.argv[1:]
    raw = Path(manifest).read_bytes()
    equal(hashlib.sha256(raw).hexdigest(), "4540a9701580969421b80e64f42ec5cf613d049e634ab6a5e0fc5552322ea7b2", "manifest")
    m = json.loads(raw)
    if mode == "ledger":
        ledger(Path(args[0]), m)
    elif mode == "precheck":
        manager(m, before=True)
    elif mode == "dirs":
        print(*m["dropin_directories"], sep="\n")
    elif mode == "files":
        for i, f in enumerate(m["files"]):
            print(i, f["path"])
    elif mode == "bytes":
        f = m["files"][int(args[0])]
        data = f["utf8"].encode()
        equal(hashlib.sha256(data).hexdigest(), f["sha256"], "manifest bytes")
        sys.stdout.buffer.write(data)
    elif mode == "disk":
        for f in m["files"] + [{"path": args[0], "sha256": "8bcfbbee6458ab6732cde3a705c4ff65611cc6dc3007ce551de74a7b5495c42a"}]:
            path = Path(f["path"])
            s = path.lstat()
            equal((s.st_uid, s.st_gid, s.st_mode), (0, 0, stat.S_IFREG | 0o644), str(path))
            equal(hashlib.sha256(path.read_bytes()).hexdigest(), f["sha256"], str(path))
    elif mode == "check":
        manager(m)
        permissions(m)
        manager(m)
        print("Policy sample only; not a proof of absence of broader grants.")
    else:
        raise ValueError(mode)


if __name__ == "__main__":
    main()
