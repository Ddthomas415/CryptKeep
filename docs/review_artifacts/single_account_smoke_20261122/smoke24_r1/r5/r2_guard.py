"""Offline-testable R2 receipt and inventory primitives (Linux for host use)."""
import hashlib
import json
import os
import re
from pathlib import Path
import socket
import struct
import stat
import subprocess
import sys
import shutil
import time

import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("release_params", Path(__file__).with_name("release_params.py"))
params = _ilu.module_from_spec(_spec); _spec.loader.exec_module(params)   # pinned run record (item 5); beside this file
PREFIX = params.PREFIXES
NAMES = params.IDENTITIES   # drill: (paper, stop, reader group), as in R4
ACCOUNT_DB = Path("/etc")
USERDB = Path("/run/systemd/userdb")
DYNAMIC = "io.systemd.DynamicUser"
DROPINS = tuple(map(Path, ("/etc/userdb", "/run/userdb", "/run/host/userdb",
                           "/usr/local/lib/userdb", "/usr/lib/userdb")))


def _sibling(name):
    spec = _ilu.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = _ilu.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def record(ledger, kind, path, value):
    require(not any(c in field for c in "\t\n\r" for field in (kind, path, value)), path)
    with open(ledger, "a") as f:
        utc = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        f.write(f"{utc}\t{kind}\t{path}\t{value}\n")
        f.flush()
        os.fsync(f.fileno())


def copy_release(src, root, ledger):
    for p in walk(src):
        dest = root / p.relative_to(src)
        mode = p.lstat().st_mode
        require(not mode & 0o7000, str(p))
        record(ledger, "intent", str(dest), "copy-dir" if stat.S_ISDIR(mode) else "copy-file")
        if stat.S_ISDIR(mode):
            dest.mkdir(mode=0o755)
            kind = "dir"
        else:
            require(stat.S_ISREG(mode), str(p))
            with p.open("rb") as f, dest.open("xb") as out:
                shutil.copyfileobj(f, out)
            dest.chmod(mode & 0o755)
            kind = "file"
        record(ledger, kind, str(dest), fingerprint(dest))


def fingerprint(path):
    s = path.lstat()
    meta = [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
            getattr(s, "st_flags", 0)]
    if hasattr(os, "listxattr"):
        meta.append({k: os.getxattr(path, k, follow_symlinks=False).hex()
                     for k in os.listxattr(path, follow_symlinks=False)})
    if stat.S_ISREG(s.st_mode):
        with path.open("rb") as f:
            require(os.path.samestat(s, os.fstat(f.fileno())), str(path))
            h = hashlib.sha256()
            for block in iter(lambda: f.read(1024 * 1024), b""):
                h.update(block)
        meta += [s.st_nlink, s.st_ctime_ns, s.st_mtime_ns, h.hexdigest()]
    elif stat.S_ISLNK(s.st_mode):
        meta += [s.st_ctime_ns, os.readlink(path)]
    else:
        require(stat.S_ISDIR(s.st_mode), f"unexpected object: {path}")
    return "r2:" + digest(meta)


def walk(root):
    for p in sorted(root.iterdir()):
        yield p
        if stat.S_ISDIR(p.lstat().st_mode):
            yield from walk(p)


def entries(root):
    require(stat.S_ISDIR(root.lstat().st_mode), str(root))
    return [(str(p.relative_to(root)), fingerprint(p)) for p in [root, *walk(root)]]


def tree(root):
    return "tree2:" + digest(entries(root))


def safe_parent(path):
    require(path.is_absolute() and ".." not in path.parts, str(path))
    for d in reversed(path.parents):
        s = d.lstat()
        require(stat.S_ISDIR(s.st_mode) and s.st_uid == 0 and not s.st_mode & 0o022,
                f"untrusted parent: {d}")


def undo_tree(root, expected):
    # Refuse nested mounts (including same-device bind mounts).
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        mount = line.split()[4]
        require(mount != str(root) and not mount.startswith(str(root) + "/"), mount)
    rows = entries(root)
    require("tree2:" + digest(rows) == expected, "tree drift; preserving " + str(root))
    for name, fp in reversed(rows[1:]):
        p = root / name
        require(fingerprint(p) == fp, str(p))
        if stat.S_ISDIR(p.lstat().st_mode):
            p.rmdir()
        else:
            p.unlink()


def read_optional(path):
    try:
        return path.lstat()
    except FileNotFoundError:
        return None


def command(*args, timeout=45):
    r = subprocess.run(args, capture_output=True, timeout=timeout, text=True,
                       env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"})
    require(r.returncode == 0 and not r.stderr, f"{args}: {r.returncode}: {r.stderr}")
    return r.stdout


def scan_units(roots):
    hits = []
    for root in roots:
        if read_optional(root) is None:
            continue
        for p in walk(root.resolve(strict=True)):
            if p.is_symlink() and p.is_dir():
                raise ValueError(f"uninspected directory alias {p}")
            target = p.resolve(strict=False) if p.is_symlink() else p
            names = list(p.parts + target.parts)
            hop = p
            seen = set()
            while hop.is_symlink():
                require(hop not in seen, f"alias cycle: {hop}")
                seen.add(hop)
                hop = hop.parent / os.readlink(hop)
                names.extend(hop.parts)
            if any(n.startswith(PREFIX) for n in names):
                hits.append(str(p))
    return hits


def local_nss(config):
    sources = []
    for db in ("passwd", "group"):
        rows = [line.partition("#")[0].partition(":") for line in config.splitlines()]
        found = [tuple(value.split()) for key, sep, value in rows if sep and key.strip() == db]
        require(found in [[("files",)], [("files", "systemd")]], f"{db}: unsupported NSS sources or actions")
        sources.append(found[0])
    require(sources[0] == sources[1], "passwd/group NSS profiles differ")
    return sources[0]


def dynamic_provider():
    path = USERDB / DYNAMIC
    safe_parent(path)
    require({p.name for p in USERDB.iterdir()} == {DYNAMIC}, "unexpected or missing userdb provider")
    info = path.lstat()
    require(stat.S_ISSOCK(info.st_mode) and info.st_uid == 0, "unsafe DynamicUser socket")
    return info.st_dev, info.st_ino


def remaining(deadline):
    left = deadline - time.monotonic()
    require(left > 0, "identity inventory deadline")
    return min(left, 3)


def unique_identity_object(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs), "duplicate DynamicUser reply keys")
    return result


def no_dynamic_record(db, key, deadline):
    user = db == "passwd"
    field = ("userName" if user else "groupName") if isinstance(key, str) else ("uid" if user else "gid")
    method = "GetUserRecord" if user else "GetGroupRecord"
    request = {"method": f"io.systemd.UserDatabase.{method}",
               "parameters": {"service": DYNAMIC, field: key}}
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as conn:
        conn.settimeout(remaining(deadline))
        conn.connect(str(USERDB / DYNAMIC))
        pid, uid, _ = struct.unpack("=iII", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))
        require((pid, uid) == (1, 0), "DynamicUser peer is not root PID 1")
        conn.settimeout(remaining(deadline))
        conn.sendall(json.dumps(request).encode("ascii") + b"\0")
        reply = bytearray()
        while b"\0" not in reply:
            conn.settimeout(remaining(deadline))
            block = conn.recv(4096)
            require(block, "incomplete DynamicUser reply")
            reply.extend(block)
            require(len(reply) <= 65536, "oversized DynamicUser reply")
    require(reply[-1] == 0 and reply.count(0) == 1, "extra DynamicUser data")
    result = json.loads(reply[:-1].decode("utf-8"), object_pairs_hook=unique_identity_object)
    no_record = {"error": "io.systemd.UserDatabase.NoRecordFound"}
    require(result in (no_record, dict(no_record, parameters={})),
            f"{db}: DynamicUser collision or unproven absence ({key})")


def assert_effective(db, key, expected, deadline):
    r = subprocess.run(("/usr/bin/getent", db, str(key)), capture_output=True, text=True,
                       timeout=remaining(deadline), env={"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LC_ALL": "C"})
    want = (2, "") if expected is None else (0, ":".join(expected) + "\n")
    require(not r.stderr and (r.returncode, r.stdout) == want, f"{db}: effective NSS disagreement ({key})")


def no_static_record(db, key):
    suffix = "user" if db == "passwd" else "group"
    for directory in DROPINS:
        if read_optional(directory) is None:
            continue
        path = directory / f"{key}.{suffix}"
        safe_parent(path)
        require(read_optional(path) is None, f"{db}: named or numeric userdb drop-in ({key})")


def read_public_identity(path, before, name_field, number_field):
    require(stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid() and
            before.st_mode & stat.S_IROTH and not before.st_mode & 0o022,
            "untrusted or non-public static userdb record")
    with os.fdopen(os.open(path, os.O_NONBLOCK | os.O_NOFOLLOW), "rb") as stream:
        def same():
            current = os.fstat(stream.fileno())
            return os.path.samestat(before, current) and (
                current.st_ctime_ns, current.st_size) == (before.st_ctime_ns, before.st_size)
        require(same(), "static userdb record changed before read")
        raw = stream.read(65537)
        require(len(raw) <= 65536 and same(), "oversized or changed static userdb record")
    row = json.loads(raw, object_pairs_hook=unique_identity_object)
    require(isinstance(row, dict) and not row.keys() & {"binding", "perMachine", "privileged", "secret"},
            "unsupported static userdb record sections")
    name, number = row.get(name_field), row.get(number_field)
    require(isinstance(name, str) and name and type(number) is int and 0 <= number < 2**32 - 1,
            "missing or invalid static userdb identity")
    return name, number


def static_identity_snapshot(deadline):
    # A valid primary record can be loaded by name even without a numeric symlink.
    kinds = {".user": ("passwd", "userName", "uid"), ".group": ("group", "groupName", "gid")}
    snapshot = set()
    for directory in DROPINS:
        if read_optional(directory) is None:
            continue
        safe_parent(directory / "inventory")
        primaries, links = {}, []
        for index, path in enumerate(directory.iterdir()):
            remaining(deadline)
            require(index < 256, "static userdb inventory limit")
            if path.suffix not in kinds:
                continue
            db, name_field, number_field = kinds[path.suffix]
            info = path.lstat()
            numeric = bool(re.fullmatch(r"[0-9]{1,10}", path.stem))
            if stat.S_ISLNK(info.st_mode):
                require(numeric and info.st_uid == os.geteuid(), "unsupported static userdb symlink")
                links.append((path, os.readlink(path)))
                continue
            name, number = read_public_identity(path, info, name_field, number_field)
            require(path.stem == (str(number) if numeric else name), "inconsistent static userdb record key")
            primaries[path] = number
            snapshot.add((str(path), db, name, number))
        for path, link in links:
            target = directory / link
            require(target.parent == directory and path.stem == str(primaries.get(target)) and
                    target.suffix == path.suffix, "inconsistent static userdb numeric index")
            snapshot.add((str(path), kinds[path.suffix][0], "", int(path.stem)))
    return frozenset(snapshot)


def ids():
    conf = ACCOUNT_DB / "nsswitch.conf"
    configuration = conf.read_text()
    with_systemd = local_nss(configuration) == ("files", "systemd")
    provider = dynamic_provider() if with_systemd else None
    deadline = time.monotonic() + 30
    static = static_identity_snapshot(deadline) if with_systemd else frozenset()
    records = []
    snapshots = {}
    checked_keys = []
    for db, width in (("passwd", 7), ("group", 4)):
        path = ACCOUNT_DB / db
        snapshots[path] = path.read_text()
        raw = snapshots[path].splitlines()
        if not with_systemd:
            require(raw and sorted(command("/usr/bin/getent", db).splitlines()) == sorted(raw),
                    f"incomplete {db} enumeration")
        rows = [x.split(":") for x in raw]
        require(all(len(x) == width and x[0] and not x[0].startswith(("+", "-"))
                    and re.fullmatch(r"[0-9]{1,10}", x[2]) and int(x[2]) < 2**32 - 1
                    for x in rows), f"invalid {db}")
        require(any(x[0] == "root" and x[2] == "0" for x in rows), db)
        for name in NAMES:
            matches = [x for x in rows if x[0] == name]
            require(len(matches) <= 1, f"duplicate {db} name: {name}")
            row = matches[0] if matches else None
            keys = [name]
            if row is not None:
                ident = int(row[2])
                require(ident not in (0, 65534, 65535) and sum(int(x[2]) == ident for x in rows) == 1,
                        f"shared {db} numeric identity: {name}")
                require(row[1] in ("x", "!", "*"), f"unexpected {db} password marker: {name}")
                keys.append(ident)
                records.append((db, row))
            if with_systemd:
                number = int(row[2]) if row is not None else None
                require(not any(kind == db and (static_name == name or static_id == number)
                                for _, kind, static_name, static_id in static),
                        f"{db}: static userdb name or numeric collision ({name})")
                for key in keys:
                    no_static_record(db, key)
                    no_dynamic_record(db, key, deadline)
                    assert_effective(db, key, row, deadline)
                    checked_keys.append((db, key))
    if with_systemd:
        require(static_identity_snapshot(deadline) == static, "static userdb identities changed during inventory")
        for db, key in checked_keys:
            no_static_record(db, key)
        require(dynamic_provider() == provider, "userdb provider changed during identity read")
    require(conf.read_text() == configuration and all(path.read_text() == data for path, data in snapshots.items()),
            "NSS policy or local identities changed during inventory")
    yield from records


def unit_identity(name, deadline):
    # D-Bus object labels escape bytes; preserve literal backslashes in the unit names.
    label = "".join(chr(b) if chr(b).isascii() and chr(b).isalnum() else f"_{b:02x}"
                    for b in name.encode("utf-8"))
    remaining = deadline - time.monotonic()
    require(remaining > 0, "manager property deadline")
    # Separate Get calls could pair stale aliases with a newer activity state.
    raw = command("/usr/bin/busctl", "--system", "--no-pager", "--json=short", "--timeout=3s",
                  "call", "org.freedesktop.systemd1", "/org/freedesktop/systemd1/unit/" + label,
                  "org.freedesktop.DBus.Properties", "GetAll", "s", "org.freedesktop.systemd1.Unit",
                  timeout=remaining)

    def unique_object(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), f"duplicate manager property key for {name}")
        return obj

    reply = json.loads(raw, object_pairs_hook=unique_object)
    require(isinstance(reply, dict) and set(reply) == {"type", "data"} and
            reply["type"] == "a{sv}", f"invalid manager reply for {name}")
    body = reply["data"]
    require(isinstance(body, list) and len(body) == 1 and isinstance(body[0], dict),
            f"invalid manager reply body for {name}")
    values = []
    for field, signature in (("Id", "s"), ("Names", "as"), ("ActiveState", "s")):
        row = body[0].get(field)
        require(isinstance(row, dict) and set(row) == {"type", "data"} and
                row["type"] == signature, f"invalid manager property {field} for {name}")
        values.append(row["data"])
    unit, aliases, state = values
    require(isinstance(unit, str) and bool(unit) and isinstance(aliases, list) and
            all(isinstance(alias, str) and bool(alias) and not any(c.isspace() for c in alias)
                for alias in aliases) and unit in aliases and name in aliases and
            isinstance(state, str) and bool(state.strip()), f"incomplete manager names for {name}")
    return aliases, state


def manager(mode):
    def ctl(*args):
        return command("/usr/bin/systemctl", "--system", "--no-pager", *args)
    require(not ctl("list-jobs", "--no-legend").strip(), "jobs pending")
    for verb in ("list-units", "list-unit-files"):
        rows = ctl(verb, "--all", "--plain", "--full", "--no-legend").splitlines()
        require(rows and all(len(x.split()) >= 2 for x in rows), "empty/malformed " + verb)
        if verb == "list-units":
            deadline = time.monotonic() + 45
            for row in rows:
                name = row.split()[0]
                aliases, state = unit_identity(name, deadline)
                if any(n.startswith(PREFIX) for n in aliases):
                    require(mode == "rollback" and state == "inactive", f"manager collision: {name}")
        for row in rows:
            name = row.split()[0]
            if name.startswith(PREFIX):
                require(mode == "rollback", row)
                require(ctl("show", "-P", "ActiveState", name).strip() == "inactive", name)


def idle(ledger, *, contents=None):
    uids = {r[2] for db, r in ids() if db == "passwd"}
    lines = Path(ledger).read_text() if contents is None else contents.decode("utf-8")
    for line in lines.splitlines():
        _, kind, name, value = line.split("\t")
        if kind == "user":
            row = value.split(":")
            require(len(row) == 7 and row[0] == name and row[2].isdigit(), "bad UID receipt")
            uids.add(row[2])
    for uid in uids:
        for option in ("-u", "-U"):
            r = subprocess.run(["/usr/bin/pgrep", option, uid], capture_output=True, timeout=10)
            require(r.returncode == 1 and not r.stdout and not r.stderr, f"process/unknown for {uid}")


def inventory(mode, dirs):
    manager(mode)
    paths = command("/usr/bin/systemd-analyze", "--system", "unit-paths").splitlines()
    require(paths and all(Path(x).is_absolute() for x in paths), "missing unit search paths")
    hits = scan_units(map(Path, set(paths + dirs)))
    if mode != "rollback":
        require(not hits, str(hits))
    for d in ("/etc/polkit-1/rules.d", "/usr/share/polkit-1/rules.d", "/etc/sudoers.d"):
        root = Path(d)
        if read_optional(root) is None:
            continue
        for p in walk(root):
            require(not p.is_dir() and p.is_file(), f"unexpected policy entry {p}")
            if any(n.encode() in p.read_bytes() for n in PREFIX + NAMES):
                hits.append(str(p))
    p = Path("/etc/sudoers")
    if read_optional(p) and any(n.encode() in p.read_bytes() for n in PREFIX + NAMES):
        hits.append(str(p))
    if params.KIND == "smoke24" and mode != "rollback":
        hits = without_pinned_drill_rule(hits)
    if mode != "rollback":
        require(not hits, str(hits))
    identity = list(ids())
    if mode in ("stage1", "final"):
        require(not identity, str(identity))
    if mode == "stage1b":
        require(params.KIND == "smoke24" and
                sorted((db, row[0]) for db, row in identity) ==
                sorted((db, n) for db in ("passwd", "group") for n in params.REUSED_USERS),
                f"stage1b identities: {identity}")
    for row in hits + [str(x) for x in identity]:
        print(row)


def without_pinned_drill_rule(hits):
    # D4 option B: the drill's stop rule stays installed until its removal is separately authorized. That exact file
    # (path and R4 bytes) is the only policy entry allowed to name a smoke24 release identity (the reused stop account).
    drill = _sibling("retained_stage1")
    rule = Path(drill.DRILL_RULE)
    if str(rule) in hits and rule.is_file() and not rule.is_symlink() and \
            hashlib.sha256(rule.read_bytes()).hexdigest() == drill.DRILL_RULE_SHA:
        return [h for h in hits if h != str(rule)]
    return hits


def undo_object(kind, path, fp):
    if kind == "tree":
        undo_tree(path, fp)
        path.rmdir()
        return
    mode = path.lstat().st_mode
    require((kind == "file" and stat.S_ISREG(mode)) or
            (kind == "dir" and stat.S_ISDIR(mode)), "type drift")
    require(fp.startswith("r2:") and fingerprint(path) == fp, "identity/metadata drift")
    if kind == "file":
        path.unlink()
    else:
        path.rmdir()


OPS = {"mkdir": "dir", "copy-dir": "dir", "copy-file": "file", "file": "file",
       "venv": "tree", "seed": "preserve", "group": "group", "user": "user"}


def paired(ledger, *, contents=None):
    raw = Path(ledger).read_bytes() if contents is None else contents
    require(raw.endswith(b"\n"), "incomplete ledger line")
    rows = [line.split("\t") for line in raw[:-1].decode().split("\n")]
    require(all(len(r) == 4 and all(r) for r in rows) and
            rows[0][1:] == ["ledger", str(ledger), "R3"], "invalid R3 header/row")
    intents, receipts, markers = {}, {}, []
    for _, kind, name, value in rows[1:]:
        if (kind, name, value) in (("note", "STAGE1_DONE", "-"), ("note", "STAGE2_DONE", "-"),
                                   ("reload", "daemon-reload", "-"), ("note", "ARMED", "-")):
            require(name not in markers, "duplicate marker")
            markers.append(name)
            continue
        target = OPS.get(value) if kind == "intent" else kind
        require(target in OPS.values(), "unknown operation")
        if target in ("group", "user"):
            require(name in (params.CREATE_GROUPS if target == "group" else params.CREATE_USERS), "unknown identity")
            key = (target, name)
        else:
            p = Path(name)
            require(p.is_absolute() and not name.startswith("//") and str(p) == name
                    and ".." not in p.parts, "noncanonical path")
            key = ("path", name)
        if kind == "intent":
            require(key not in intents, "duplicate intent: " + name)
            intents[key] = value
        else:
            require(key not in receipts and OPS.get(intents.get(key)) == kind,
                    "duplicate or unpaired receipt: " + name)
            if kind in ("group", "user"):
                fields = value.split(":")
                require(len(fields) == (4 if kind == "group" else 7) and fields[0] == name
                        and fields[2].isascii() and fields[2].isdigit() and int(fields[2]) > 0,
                        "bad identity receipt")
            else:
                require(re.fullmatch(("tree2:" if kind == "tree" else "r2:") + "[0-9a-f]{64}", value),
                        "bad fingerprint")
            receipts[key] = value
    return rows, intents, receipts


def verify_created_identities(ledger):
    _, _, receipts = paired(ledger)
    expected = {(kind, n) for kind, names in (("user", params.CREATE_USERS), ("group", params.CREATE_GROUPS)) for n in names}
    require({key for key in receipts if key[0] != "path"} == expected, "missing staged identity receipts")
    actual = {("user" if db == "passwd" else "group", row[0]): ":".join(row) for db, row in ids()}
    reused = {(kind, n) for kind in ("user", "group") for n in params.REUSED_USERS}
    require(set(actual) == expected | reused, "unexpected or missing identities")
    require({key: actual[key] for key in expected} == {key: receipts[key] for key in expected},
            "staged identity receipt mismatch")
    for n in params.CREATE_USERS:
        require(actual["user", n].split(":")[3] == actual["group", n].split(":")[2],
                f"staged primary GID mismatch: {n}")


def rollback(ledger, release, state, policy, manifest):
    raw = Path(manifest).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == params.MANIFEST_SHA, "manifest")
    m = json.loads(raw)
    allow = {Path(x["path"]) for x in m["files"]} | {Path(x) for x in m["dropin_directories"]}
    allow.update(map(Path, (policy, params.ROOT, params.ROOT / "releases", params.ROOT / "state")))
    release, state = Path(release), Path(state)
    unit_files = {x["path"]: x["sha256"] for x in m["files"]}
    unit_files[policy] = params.RULE_SHA
    rows, operations, _ = paired(ledger)
    dirs = {}
    intents = set()
    planned = []
    residual = False
    identity = {(db, x[0]): ":".join(x) for db, x in ids()}
    for _, kind, name, value in rows:
        if kind in ("ledger", "note", "reload"):
            continue
        if kind in ("user", "group") or (kind == "intent" and name in NAMES):
            require(name in NAMES, name)
            if kind != "intent":
                got = identity.get(("passwd" if kind == "user" else "group", name))
                print(f"retain {kind} {name}: " + ("receipt matches" if got == value else "identity differs/absent"))
            else:
                print("identity intent:", name, value)
            residual = True
            continue
        p = Path(name)
        require(str(p) == name and ".." not in p.parts and
                (p in allow or p in (state, release) or state in p.parents or release in p.parents),
                f"out-of-scope {p}")
        op = operations["path", name]
        if release in p.parents:
            venv = release / ".venv"
            require(op == "venv" if p == venv else
                    venv not in p.parents and op in ("copy-file", "copy-dir"), name)
        elif state in p.parents:
            require(op in ("mkdir", "file", "seed"), name)
        else:
            require(op == ("file" if p == Path(policy) or name in unit_files else "mkdir"), name)
        if kind == "intent":
            intents.add(p)
            continue
        require(kind in ("dir", "file", "tree", "preserve"), kind)
        if kind == "tree":
            require(p == release / ".venv", str(p))
        if kind == "dir":
            dirs[p] = value
        planned.append((kind, p, value))
        intents.discard(p)
    # Check all recorded directory identities before touching their descendants.
    changed = set()
    for d, value in dirs.items():
        try:
            require(fingerprint(d) == value, str(d))
        except (OSError, ValueError):
            changed.add(d)
    mounts = {x.split()[4] for x in Path("/proc/self/mountinfo").read_text().splitlines()}
    for kind, p, fp in reversed(planned):
        try:
            if state == p or state in p.parents or kind == "preserve":
                print("preserving paper state:", p)
                residual = True
                continue
            safe_parent(p)
            require(not any(d in changed for d in (p, *p.parents)), "directory drift")
            require(not any(str(d) in mounts for d in (p, *p.parents) if d in dirs or d == p),
                    "mount boundary")
            if read_optional(p) is not None:
                require(not any(d in intents for d in p.parents), "partial ancestor")
                if str(p) in unit_files:
                    require(stat.S_ISREG(p.lstat().st_mode) and
                            hashlib.sha256(p.read_bytes()).hexdigest() == unit_files[str(p)],
                            "partial or divergent payload")
                undo_object(kind, p, fp)
        except (OSError, ValueError) as exc:
            print(f"retained {p}: {exc}")
            residual = True
    for p in sorted(intents):
        if read_optional(p) is not None:
            print("partial/unattributed; retained:", p)
            residual = True
    return residual


if __name__ == "__main__":
    action, *args = sys.argv[1:]
    if action == "inventory":
        inventory(args[0], args[1:])
    elif action == "rollback":
        sys.exit(4 if rollback(*args) else 0)
    elif action == "record":
        record(*args)
    elif action == "idle":
        idle(args[0])
    elif action == "verify-created-identities":
        verify_created_identities(Path(args[0]))
    elif action == "copy":
        copy_release(Path(args[0]), Path(args[1]), args[2])
    elif action == "safe-parent":
        safe_parent(Path(args[0]))
    elif action == "source":
        for p in [Path(args[0]), *walk(Path(args[0]))]:
            s = p.lstat()
            require(stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode), str(p))
            require(not s.st_mode & 0o7000, str(p))
    else:
        print({"fp": fingerprint, "tree": tree}[action](Path(args[0])))
