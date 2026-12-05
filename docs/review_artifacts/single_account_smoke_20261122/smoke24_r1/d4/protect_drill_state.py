#!/usr/bin/env python3
"""Protect the historical drill state before the 24 h release reuses its accounts (item 6, D4 option B).

Owner, 2026-11-29: mode 0700 alone is not enough while the reused paper account owns the directory. The drill state
directory becomes root:root 0700, so no non-root account, including the reused cbp-ga-paper, can traverse it. Contents
are not changed; files below keep their ownership and modes. Before the change a complete metadata manifest (path,
type, owner, group, mode, size, mtime, SHA-256 of every regular file, symlink targets) is recorded; after it, the
tree is re-scanned and must be identical except the top directory's owner, group and mode.

  protect_drill_state.py plan  RECORD SHA256 OUT_DIR   read-only: write OUT_DIR/before.json (exclusive)
  protect_drill_state.py apply RECORD SHA256 OUT_DIR   needs before.json equal to a fresh scan; changes only the top
                                                       directory; writes after.json and verdict.json
Root only. Refuses while any of the release's six units is not inactive/failed. RECORD is the drill's run record."""
import hashlib, json, os, stat, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "a1"))   # the one canonical run_record.py
import run_record

REHEARSAL = os.environ.get("PROTECT_REHEARSAL_ROOT")      # tests only: a scratch tree replaces the record's state dir
if REHEARSAL and os.path.isdir("/run/systemd/system"):
    print("STOP: rehearsal mode is refused on a host running systemd", file=sys.stderr); sys.exit(3)


def die(msg):
    print(f"STOP: {msg}", file=sys.stderr); sys.exit(3)


def sha_file(path):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    h = hashlib.sha256()
    with os.fdopen(fd, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def entry(path, top):
    st = os.lstat(path)
    kind = ("dir" if stat.S_ISDIR(st.st_mode) else "file" if stat.S_ISREG(st.st_mode) else
            "symlink" if stat.S_ISLNK(st.st_mode) else "other")
    e = {"path": os.path.relpath(path, top), "type": kind, "uid": st.st_uid, "gid": st.st_gid,
         "mode": stat.S_IMODE(st.st_mode), "size": st.st_size, "mtime_ns": st.st_mtime_ns, "dev": st.st_dev}
    if kind == "file":
        e["sha256"] = sha_file(path)
    elif kind == "symlink":
        e["target"] = os.readlink(path)
    return e


def scan(top):
    out = [entry(top, top)]
    if out[0]["type"] != "dir":
        die(f"{top} is not a directory")
    for dirpath, dirnames, filenames in os.walk(top, followlinks=False):
        dirnames.sort()
        for name in sorted(dirnames) + sorted(filenames):
            out.append(entry(os.path.join(dirpath, name), top))
    if len({e["dev"] for e in out}) != 1:
        die("the tree spans more than one filesystem")
    return out


def units_quiet(six):
    if REHEARSAL:
        return True
    r = subprocess.run(["/usr/bin/systemctl", "show", "-p", "Id", "-p", "ActiveState", *six], capture_output=True, text=True, timeout=20)
    states = [l.split("=", 1)[1] for l in r.stdout.splitlines() if l.startswith("ActiveState=")]
    return r.returncode == 0 and len(states) == len(six) and all(s in ("inactive", "failed") for s in states)


def write_new(path, obj):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True); f.write("\n"); f.flush(); os.fsync(f.fileno())


def main(argv):
    if len(argv) != 5 or argv[1] not in ("plan", "apply"):
        print(__doc__, file=sys.stderr); return 2
    if os.geteuid() != 0:
        die("root required")
    try:
        rec = run_record.load(argv[2], argv[3])
    except (OSError, run_record.RecordError) as e:
        die(f"run record: {e}")
    top = REHEARSAL or rec["derived"]["state_dir"]
    out = Path(argv[4])
    if not out.is_dir() or out.is_symlink() or out.stat().st_uid != 0 or stat.S_IMODE(out.stat().st_mode) & 0o077:
        die("OUT_DIR must be an existing root-owned directory with no group/other access")
    if os.path.commonpath([os.path.realpath(out), os.path.realpath(top)]) == os.path.realpath(top):
        die("OUT_DIR must be outside the protected tree")
    if not units_quiet(rec["derived"]["six"]):
        die("a unit of the release is still active; the drill state is in use")
    if argv[1] == "plan":
        before = {"release": rec["inputs"]["release"], "record_sha256": rec["sha256"], "top": top, "entries": scan(top)}
        write_new(out / "before.json", before)
        print(f"planned: {len(before['entries'])} entries recorded in {out / 'before.json'}"); return 0
    before = json.loads((out / "before.json").read_text())
    if before.get("record_sha256") != rec["sha256"] or before.get("top") != top:
        die("before.json belongs to another record or tree")
    now = scan(top)
    if now != before["entries"]:
        die("the tree changed since the plan; re-plan before applying")
    t0 = before["entries"][0]
    if (t0["uid"], t0["gid"], t0["mode"]) == (0, 0, 0o700):
        die("top directory already root:root 0700")
    fd = os.open(top, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)   # change exactly the scanned directory
    try:
        st = os.fstat(fd)
        if (st.st_dev, st.st_ino) != (os.lstat(top).st_dev, os.lstat(top).st_ino):
            die("top directory replaced during apply")
        os.fchown(fd, 0, 0); os.fchmod(fd, 0o700)
    finally:
        os.close(fd)
    after = scan(top)
    changed = [a["path"] for a, b in zip(after, before["entries"]) if a != b]
    expect_top = dict(t0, uid=0, gid=0, mode=0o700)
    ok = (len(after) == len(before["entries"]) and changed == ["."] and
          {k: v for k, v in after[0].items() if k != "mtime_ns"} == {k: v for k, v in expect_top.items() if k != "mtime_ns"} and
          all(a == b for a, b in zip(after[1:], before["entries"][1:])))
    write_new(out / "after.json", {"release": before["release"], "record_sha256": rec["sha256"], "top": top, "entries": after})
    verdict = {"verdict": "PROTECTED" if ok else "MISMATCH", "entries": len(after), "changed": changed,
               "top_before": {k: t0[k] for k in ("uid", "gid", "mode")}, "top_after": {k: after[0][k] for k in ("uid", "gid", "mode")},
               "files_hashed": sum(1 for e in after if e["type"] == "file")}
    write_new(out / "verdict.json", verdict)
    print(json.dumps(verdict)); return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
