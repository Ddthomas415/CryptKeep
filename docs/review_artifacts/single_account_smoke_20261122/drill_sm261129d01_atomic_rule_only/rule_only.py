"""Temporary proof of the unchanged sm261129d01 stop rule. No unit operations."""

from contextlib import ExitStack, contextmanager
import fcntl
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import pwd
import re
import signal
import socket
import stat
import subprocess as sp
import tempfile
import time
import sys


REL = "sm261129d01"
PREFIX = f"cbp-smoke-{REL}"
NAME = f"49-{PREFIX}-stop.rules"
RULE_HASH = "8bcfbbee6458ab6732cde3a705c4ff65611cc6dc3007ce551de74a7b5495c42a"
R3_HASH = "7a83d8047c31a1695055bcb74bb9693f8301b237989cc15c375283fff06fc8fa"
LOCK = Path(f"/root/cbp-drill-{REL}-arm64-isolated-incoming")
PACKET = Path(f"/root/cbp-drill-{REL}-recovery-r3-incoming/packet")
RULES = Path("/etc/polkit-1/rules.d")
SHARED = Path("/usr/share/polkit-1/rules.d")
ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C", "TZ": "UTC"}
PK = "org.freedesktop.PolicyKit1"
BUS = ["/usr/bin/busctl", "--system", "--no-pager", "--auto-start=no",
       "--allow-interactive-authorization=no"]
INTERRUPTED = False


def emit(event, **fields):
    try:
        print(json.dumps(dict(event=event, **fields), sort_keys=True), flush=True)
    except BrokenPipeError:
        on_signal(None, None)  # Losing the transcript must not interrupt owned cleanup.


class Stop(Exception):
    pass


def require(ok, why):
    if not ok:
        raise Stop(why)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def secure_dir(path):
    for part in (*reversed(path.parents), path):
        st = part.lstat()
        require(stat.S_ISDIR(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o022,
                f"unsafe directory: {part}")


def present(path):
    try:
        path.lstat()
    except FileNotFoundError:
        return False
    return True


def inode(st):
    return st.st_dev, st.st_ino


def ready_file(fd, expected, owner):
    st = os.fstat(fd)
    return (stat.S_ISREG(st.st_mode) and (st.st_uid, st.st_gid) == owner
            and stat.S_IMODE(st.st_mode) == 0o644
            and st.st_size == len(expected) and os.pread(fd, len(expected), 0) == expected)


@contextmanager
def publish_rule(dest, data, expected_hash, before_link, owner=(0, 0)):
    """Keep the owned inode open across publish and owned-only removal."""
    require(digest(data) == expected_hash, "wrong rule bytes")
    require(not present(dest), "watched rule already exists")
    fd, name = tempfile.mkstemp(prefix=f".{PREFIX}-", suffix=".tmp", dir=dest.parent)
    temp = Path(name)
    owned = inode(os.fstat(fd))
    linked = False
    try:
        with os.fdopen(os.dup(fd), "wb") as writer:
            writer.write(data)
        os.fchown(fd, *owner)
        os.fchmod(fd, 0o644)
        before_link()
        require(ready_file(fd, data, owner) and inode(temp.lstat()) == owned
                and os.fstat(fd).st_nlink == 1, "temporary rule failed final verification")
        os.link(temp, dest, follow_symlinks=False)  # Atomic and never replaces a path.
        linked = True
        def still_owned():
            require(inode(dest.lstat()) == owned and ready_file(fd, data, owner),
                    "published rule identity or bytes changed")
        still_owned()
        emit("RULE_PUBLISHED", filename=dest.name, sha256=expected_hash)
        yield still_owned
    finally:
        clean = True
        try:
            for path in ((dest, temp) if linked else (temp,)):
                try:
                    st = path.lstat()
                    same = inode(st) == owned
                    if same and (path != dest or ready_file(fd, data, owner)):
                        path.unlink()
                    else:
                        clean = False
                        emit("PRESERVED_UNOWNED_OR_CHANGED", filename=path.name)
                except FileNotFoundError:
                    clean = False
                    emit("CLEANUP_PATH_DISAPPEARED", filename=path.name)
                except OSError as exc:
                    clean = False
                    emit("CLEANUP_ERROR", filename=path.name, errno=exc.errno)
            clean = clean and not present(dest) and not present(temp)
        finally:
            os.close(fd)
        emit("RULE_CLEANUP", clean=clean, watched_path_present=present(dest))
        require(clean, "cleanup unverified; preserve and report")


def on_signal(signum, frame):
    global INTERRUPTED
    INTERRUPTED = True


def check_time(deadline, cleanup=False):
    require(cleanup or not INTERRUPTED, "interrupted")
    seconds = deadline - time.monotonic()
    require(seconds > 0, "diagnostic deadline")
    return seconds


def command(argv, deadline, cleanup=False):
    return sp.run(argv, capture_output=True, text=True, errors="replace", env=ENV,
                  timeout=min(4, check_time(deadline, cleanup)))


def read(argv, deadline, cleanup=False):
    record = command(argv, deadline, cleanup)
    require(record.returncode == 0 and not record.stderr, f"read failed: {Path(argv[0]).name}")
    return record.stdout.strip()


def authority(deadline, cleanup=False):
    result = read([*BUS, "call", "org.freedesktop.DBus",
                   "/org/freedesktop/DBus", "org.freedesktop.DBus", "GetNameOwner",
                   "s", PK], deadline, cleanup)
    match = re.fullmatch(r's "(:\d+\.\d+)"', result)
    require(match is not None, "polkit authority unavailable")
    return match[1]


def namespace_clear(deadline):
    prefixes = (PREFIX, f"cbp-group-a-{REL}")
    for cmd in ("list-units", "list-unit-files", "list-jobs"):
        flags = ["--all"] if cmd != "list-jobs" else []
        result = read(["/usr/bin/systemctl", "--system", "--no-pager", "--no-legend",
                       "--plain", "--full", cmd, *flags], deadline)
        require(not any(prefix in result for prefix in prefixes), "smoke namespace in use")


def rule_signature():
    paths = [p for d in (RULES, SHARED) for p in sorted(d.glob("*.rules"))
             if p != RULES / NAME and not p.name.startswith((".", "#"))]
    require(len(paths) <= 32, "unexpected number of ambient rules")
    signature = []
    for path in paths:
        st = path.lstat()
        require(stat.S_ISREG(st.st_mode) and st.st_uid == 0 and not st.st_mode & 0o022
                and st.st_size <= 262144, "unsafe ambient rule")
        signature.append((str(path), digest(path.read_bytes())))
    return tuple(signature)


def load_r3(deadline):
    secure_dir(PACKET)
    require(digest((PACKET / "SHA256SUMS").read_bytes()) == R3_HASH, "not accepted R3")
    record = command(["/usr/bin/sha256sum", "--strict", "--status", "-c", "SHA256SUMS"], deadline)
    require(record.returncode == 0 and not record.stderr, "accepted R3 hash check failed")
    spec = importlib.util.spec_from_file_location("stage2_verify", PACKET / "stage2_verify.py")
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    return base


def safe_output(stream, text):
    lines = text.splitlines()
    keep = []
    for line in lines[:8]:
        if stream == "stdout":
            try:
                record = json.loads(line)
                (payload,) = record["data"]
                allowed = (record["type"] == "(bba{ss})" and
                           all(type(x) is bool for x in payload[:2]) and isinstance(payload[2], dict))
            except (ValueError, TypeError, KeyError, IndexError):
                allowed = False
            if allowed:
                details = {k: v for k, v in payload[2].items()
                           if k in ("polkit.retains_authorization_after_challenge", "polkit.dismissed")
                           and v in ("true", "false")}
                line = json.dumps({"type": "(bba{ss})", "data": [payload[:2] + [details]],
                                   "redacted_fields": len(payload[2]) - len(details)})
        else:
            allowed = line in ("Not authorized.", "Authorization requires authentication and -u wasn't passed.",
                               "Authorization requires authentication but no agent is available.",
                               "Authentication request was dismissed.")
        keep.append(line if allowed else "[redacted diagnostic line]")
    if len(lines) > 8:
        keep.append("[remaining lines omitted]")
    return keep


def result_status(record):
    if record.returncode or record.stderr:
        return 127
    try:
        obj = json.loads(record.stdout)
        (allowed, challenge, details), = obj["data"]
        if obj["type"] == "(bba{ss})" and type(allowed) is bool and type(challenge) is bool and isinstance(details, dict):
            if not (allowed and challenge) and details.get("polkit.dismissed") != "true":
                return 0 if allowed else 2 if challenge else 1
    except (ValueError, KeyError, TypeError):
        pass
    return 127


def probe(base, subjects, owner, row, deadline, phase, expected=None, cleanup=False):
    role, unit, verb, want = row
    proc, uid, token = subjects[role]
    require(base.subject(proc.pid, uid) == token, "probe subject changed")
    pid, ticks, user = token.split(",")
    details = [(k, v) for k, v in (("unit", unit), ("verb", verb)) if v is not None]
    # Same pkcheck process triple, action and details, addressed to the existing
    # unique owner to prevent D-Bus from activating a vanished authority.
    args = [*BUS, "--json=short", "call", owner, "/org/freedesktop/PolicyKit1/Authority",
            PK + ".Authority", "CheckAuthorization", "(sa{sv})sa{ss}us",
            "unix-process", "3", "pid", "u", pid, "start-time", "t", ticks, "uid", "i", user,
            base.BUS + ".manage-units", str(len(details)), *(v for pair in details for v in pair), "0", ""]
    try:
        result = command(args, deadline, cleanup)
    except sp.TimeoutExpired as exc:
        emit("AUTH_CHECK_TIMEOUT", phase=phase, role=role, unit=unit, verb=verb,
             stdout=safe_output("stdout", (exc.stdout or b"").decode(errors="replace")),
             stderr=safe_output("stderr", (exc.stderr or b"").decode(errors="replace")))
        raise Stop("authorization check did not finish")
    want = expected if expected is not None else ((0,) if want == "allow" else (1,))
    status = result_status(result)
    ok = status in want
    fields = {} if ok else {"stdout": safe_output("stdout", result.stdout),
                            "stderr": safe_output("stderr", result.stderr)}
    emit("AUTH_CHECK", phase=phase, role=role, unit=unit, verb=verb, expected=want,
         status=status, client_rc=result.returncode, matched=ok, **fields)
    require(base.subject(proc.pid, uid) == token, "probe subject changed")
    return status, ok


def validation():
    require(os.geteuid() == 0 and socket.gethostname().split(".")[0] == "ubuntu-4gb-nbg1-3",
            "wrong host or diagnostic identity")
    require(time.time() + 95 < 1796036400, "outside existing staging window")
    start = time.monotonic()
    forward, finish = start + 70, start + 88
    for p in (LOCK, RULES, SHARED):
        secure_dir(p)
    with ExitStack() as stack:
        lock = os.open(LOCK, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        stack.callback(os.close, lock)
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(inode(os.fstat(lock)) == inode(LOCK.lstat()), "recovery lock moved")
        dest = RULES / NAME
        require(not present(dest) and not present(SHARED / NAME), "existing policy path")
        namespace_clear(forward)
        os.chdir(PACKET)
        base = load_r3(forward)
        manifest = json.loads((PACKET / f"drill_unit_manifest_{REL}.json").read_bytes())
        cases = list(base.matrix(manifest["stop_operands"]))
        require(len(cases) == 42 and sum(row[3] == "allow" for row in cases) == 6,
                "unexpected accepted permission matrix")
        require(manifest["stop_user"] == "cbp-smoke-stop" and manifest["service_user"] == "cbp-ga-paper",
                "unexpected service identities")
        subjects = {}
        for role, name in (("stop", manifest["stop_user"]), ("paper", manifest["service_user"])):
            pw = pwd.getpwnam(name)
            require(pw.pw_uid > 0 and set(os.getgrouplist(name, pw.pw_gid)) == {pw.pw_gid}, "unexpected probe identity")
            proc = stack.enter_context(sp.Popen(["/usr/bin/sleep", "100"], user=pw.pw_uid, group=pw.pw_gid,
                                                extra_groups=[pw.pw_gid], env=ENV, stdin=sp.DEVNULL))
            stack.callback(proc.kill)
            subjects[role] = proc, pw.pw_uid, base.subject(proc.pid, pw.pw_uid)
        require(subjects["stop"][1] != subjects["paper"][1], "shared UID")
        original_authority = authority(forward)
        others = rule_signature()
        control = cases[0]
        baseline, ok = probe(base, subjects, original_authority, control, forward, "baseline", (1, 2))
        require(ok, "without-rule control unexpectedly allowed or indeterminate")

        def before_link():
            namespace_clear(forward)
            require(authority(forward) == original_authority and rule_signature() == others,
                    "authority or other rules changed before publication")
            check_time(forward)

        matched = 0
        loaded = False
        published = False
        failure = None
        try:
            with publish_rule(dest, (PACKET / NAME).read_bytes(), RULE_HASH, before_link) as owned:
                published = True
                for delay in (0.25, 0.5, 1.0, 1.0):
                    time.sleep(delay)
                    owned()
                    require(authority(forward) == original_authority, "polkit authority changed")
                    rc, loaded = probe(base, subjects, original_authority, control, forward, "load")
                    if loaded:
                        break
                    require(rc in (1, 2), "rule load check indeterminate")
                require(loaded, "readable rule never produced the expected allow")
                emit("RULE_LOAD_VERIFIED", evidence="same subject and request changes from nonallow to allow")
                for row in cases:
                    owned()
                    require(authority(forward) == original_authority, "polkit authority changed")
                    _, passed = probe(base, subjects, original_authority, row, forward, "matrix")
                    matched += passed
                emit("MATRIX_RESULT", matched=matched, total=len(cases))
        except (Stop, OSError, ValueError, sp.TimeoutExpired) as exc:
            failure = exc
        if published and not present(dest) and not present(SHARED / NAME):
            restored = False
            for delay in (0.25, 0.5, 1.0, 1.0):
                time.sleep(delay)
                require(authority(finish, True) == original_authority and rule_signature() == others,
                        "authority or other rules changed during proof")
                _, restored = probe(base, subjects, original_authority, control, finish, "after_cleanup", (baseline,), cleanup=True)
                if restored:
                    break
            require(restored, "rule removal did not restore baseline authorization")
            emit("RULE_UNLOAD_VERIFIED")
        if failure is not None:
            raise failure
        require(not INTERRUPTED and loaded and matched == len(cases), "permission matrix did not pass")
        emit("RULE_ONLY_PASS", installed_test_rule=False, matched=matched)


if __name__ == "__main__":
    for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT):
        signal.signal(sig, on_signal)
    try:
        require(len(sys.argv) == 1, "unexpected arguments")
        validation()
    except Stop as exc:
        emit("RULE_ONLY_STOP", reason=str(exc))
        sys.exit(1)
    except (OSError, KeyError, ValueError, sp.TimeoutExpired) as exc:
        emit("RULE_ONLY_STOP", reason=type(exc).__name__, errno=getattr(exc, "errno", None))
        sys.exit(1)
