"""Fail-closed stage2 evidence checks. No injectable host commands or bus address."""
import hashlib
import importlib.util
import json
import os
import pwd
import shlex
import stat
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path

ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C", "TZ": "UTC"}
BASE = Path("/etc/systemd/system")
BUS = "org.freedesktop.systemd1"

# Resolve helpers beside this verifier, not via a caller's import path.
def sibling(module):
    spec = importlib.util.spec_from_file_location(module, Path(__file__).with_name(module + ".py"))
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


params = sibling("release_params")
PREFIX = params.PREFIX
CUT = PREFIX + "-cutoff"
guard = sibling("r2_guard")
recovery = sibling("retained_stage1")
hold_unit_evidence = sibling("cutoff_proof").hold_unit_evidence
ROOT = params.ROOT
PROFILE_HASH = "a7a7daeefa540a833fcc0259a4bb4d8aa7605390e11d9bd214fb712cc774a382"
RELEASE_HASH = "9071974664fcc49d1286908dfe083910e0c95f2b943971ec23cbe50cfbbef28e"
LAYOUT_HASH = "35ace193941573159acce95ce2d6780434d611988ab9413e9205442aaf830478"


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
        # Owner 2026-11-29 option A: paper-subject stops need noninteractive nonauthorization,
        # explicit deny or an authentication challenge; challenge is recorded as challenge.
        yield "paper", unit, "stop", "nonauthorized"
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
    if want == "nonauthorized":
        need(got in ("deny", "challenge"),
             f"pkcheck {token} unit={unit} verb={verb} rc={p.returncode}: {got} is not noninteractive nonauthorization")
        print(f"pkcheck {token} unit={unit} verb={verb} rc={p.returncode} {got} (noninteractive nonauthorization)", flush=True)
        return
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
            need(want != "nonauthorized" or (role == "paper" and verb == "stop"), "nonauthorized outside paper stops")
            p, uid, token = subjects[role]
            equal(subject(p.pid, uid), token, "subject before")
            probe(token, unit, verb, want)
            equal(subject(p.pid, uid), token, "subject after")


def manager(m, before=False, query=checked, get=prop):
    def ctl(*args):
        return query("/usr/bin/systemctl", "--system", "--no-pager", "--no-legend", "--plain", "--full", *args)
    units = {Path(f["path"]).name: f["utf8"] for f in m["files"] if Path(f["path"]).parent == BASE}
    wanted = set() if before else set(units)
    prefixes = params.PREFIXES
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
        # RefUnit loads and pins the cutoff timer first without activating it.
        with hold_unit_evidence(time.monotonic() + 2):
            for unit, body in units.items():
                equal(ctl("show", "--property=Id", "--value", unit).strip(), unit, "manager identity")
                verify_unit(unit, body, m["stop_operands"], get)


def ledger(path, m):
    rows, intents, receipts = guard.paired(path)
    equal(rows[-1][1:], ["note", "STAGE1_DONE", "-"], "stage1 not last")
    need(not any(r[1] in ("reload", "note") for r in rows[1:-1]), "unexpected stage marker")
    equal(set(intents), set(receipts), "unmatched intent")
    if path == recovery.RECOVERY_LEDGER:
        release_parent = ROOT / "releases"
        need(all(k == "path" and (Path(n) == release_parent or release_parent / recovery.REL in Path(n).parents
                                 or Path(n) == release_parent / recovery.REL) for k, n in intents),
             "recovery journal claims non-release path")
        kept_ops, kept_receipts = recovery.retained(guard, restored_release=True)
        need(not set(kept_ops) & intents.keys(), "recovery journal claims retained objects")
        # Bind retained receipts for verification only, not as recovery-owned writes.
        intents = {**kept_ops, **intents}
        receipts = {**kept_receipts, **receipts}
    account_keys = {(kind, n) for kind, names in (("user", params.CREATE_USERS), ("group", params.CREATE_GROUPS))
                    for n in names}
    equal({k for k in receipts if k[0] != "path"}, account_keys, "required identities")
    reused = recovery.reused_identities(guard, params.REUSED_USERS) if params.REUSED_USERS else {}
    observed = [("user" if db == "passwd" else "group", fields) for db, fields in guard.ids()]
    equal(sorted((kind, ":".join(fields)) for kind, fields in observed),
          sorted([(kind, receipts[kind, n]) for kind, n in account_keys] + [(k[0], v) for k, v in reused.items()]),
          "current account records")
    for kind in ("user", "group"):
        nums = [int(fields[2]) for k, fields in observed if k == kind]
        need(len(nums) == len(set(nums)), "shared numeric identity")
    for name in params.CREATE_USERS:
        equal(receipts["user", name].split(":")[3], receipts["group", name].split(":")[2], "primary gid")

    release, state = (ROOT / d / m["release"] for d in ("releases", "state"))
    guard.safe_parent(release)
    guard.safe_parent(state)
    expected = {}

    def check(p, op):
        key = ("path", str(p))
        equal(intents.get(key), op, str(p))
        mode = p.lstat().st_mode
        need((stat.S_ISDIR if op in ("venv", "mkdir", "copy-dir") else stat.S_ISREG)(mode), str(p))
        equal((guard.tree if op == "venv" else guard.fingerprint)(p), receipts[key], str(p))
        expected[key] = op

    if params.KIND == "smoke24":
        # D4 option B: the smoke root and its two parents were created by the drill's Stage 1 and are not this
        # release's writes; they must still match the drill's receipts, and the drill state must be root-only.
        recovery.drill_tree_protected(guard)
        _, drill_ops, drill_receipts = recovery.proven_stage1(guard)
        for p in (ROOT, release.parent, state.parent):
            equal(drill_ops.get(("path", str(p))), "mkdir", str(p))
            equal(guard.fingerprint(p), drill_receipts["path", str(p)], str(p))
    else:
        for p in (ROOT, release.parent, state.parent):
            check(p, "mkdir")
    check(release, "mkdir")
    venv = release / ".venv"
    check(venv, "venv")
    need((venv / "pyvenv.cfg").is_file() and (venv / "bin/python").is_file(), "incomplete venv")
    files = []
    modes = []
    def copied(directory):
        for p in directory.iterdir():
            if p == venv:
                continue
            is_dir = stat.S_ISDIR(p.lstat().st_mode)
            check(p, "copy-dir" if is_dir else "copy-file")
            perm = stat.S_IMODE(p.lstat().st_mode)
            need(perm == 0o755 or (not is_dir and perm == 0o644), "noncanonical release mode")
            rel = os.fsencode(str(p.relative_to(release)))
            modes.append((rel, b"040000" if is_dir else b"100755" if perm == 0o755 else b"100644"))
            if is_dir:
                copied(p)
            else:
                name = os.fsencode("./" + str(p.relative_to(release)))
                need(not any(c in name for c in (b"\\", b"\n", b"\r")), "unsupported release filename")
                with p.open("rb") as f:
                    h = hashlib.sha256()
                    for block in iter(lambda: f.read(1048576), b""):
                        h.update(block)
                files.append((name, h.hexdigest().encode()))
    copied(release)
    equal(hashlib.sha256(b"".join(mode + b" " + n + b"\0" for n, mode in sorted(modes))).hexdigest(),
          LAYOUT_HASH, "pinned release layout")
    equal(hashlib.sha256(b"".join(h + b"  " + n + b"\n" for n, h in sorted(files))).hexdigest(),
          RELEASE_HASH, "pinned release bytes and paths")

    a = state / "breakout-default-btc"
    rt = a / "runtime"
    pub = state / "support/publisher/runtime"
    profile = rt / "config/user.yaml"
    seed = a / "data/position_state.sqlite"
    lock = state / "support/rules_refresh.flock"
    layout = {p: "mkdir" for p in (state, a, rt, rt / "config", a / "data", pub.parent.parent,
              pub.parent, pub, pub / "snapshots", pub / "locks",
              *(rt / n for n in ("flags", "locks", "logs", "health", "snapshots", "status")))}
    layout.update({profile: "file", seed: "seed", lock: "file"})
    for p, op in layout.items():
        check(p, op)
    equal(set(guard.walk(state)), set(layout) - {state}, "unexpected state objects")
    equal(hashlib.sha256(profile.read_bytes()).hexdigest(), PROFILE_HASH, "pinned profile")
    with seed.open("rb") as f:
        equal(f.read(16), b"SQLite format 3\0", "seed database header")
    equal({k for k in intents if k[0] == "path"}, set(expected), "stage1 path set")


def main():
    mode, manifest, *args = sys.argv[1:]
    raw = Path(manifest).read_bytes()
    equal(hashlib.sha256(raw).hexdigest(), params.MANIFEST_SHA, "manifest")
    m = json.loads(raw)
    if mode == "ledger":
        ledger(Path(args[0]), m)
    elif mode == "retained" and params.KIND == "smoke24":
        # After a smoke24 rollback: the drill's tree is still protected and the reused accounts are unchanged.
        need(not args and m["release"] == params.REL, "retained manifest scope")
        recovery.drill_tree_protected(guard)
        recovery.reused_identities(guard, params.REUSED_USERS)
        print("Drill state protected; reused accounts equal the drill Stage 1 receipts.")
    elif mode == "retained":
        need(not args and m["release"] == recovery.REL, "retained manifest scope")
        recovery.retained(guard)
        print("Original Stage 1 receipts, locked identities, and flat paper state match.")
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
        for f in m["files"] + [{"path": args[0], "sha256": params.RULE_SHA}]:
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
