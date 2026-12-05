"""O-215: publish the exact stop rule of the release in the pinned run record without exposing a partial or unreadable watched name.

Port of the publication step in drill_sm261129d01_atomic_rule_only/rule_only.py (reviewed 2026-11-29),
which loaded on the host at 2026-11-29T15:30:10Z. The rule is written as a hidden same-directory
file whose name does not end in .rules, set and verified root:root 0644 with the exact bytes, then
published with one hard link that never replaces a name. The temporary name is then removed, so the
published file has one link. A file found under the watched name is never removed or replaced here;
the caller's ledger intent and rollback decide its fate. No unit, policy or service command.
"""
import hashlib
import os
import stat
import sys
import tempfile
from pathlib import Path

import importlib.util as _ilu
_spec = _ilu.spec_from_file_location("release_params", Path(__file__).with_name("release_params.py"))
params = _ilu.module_from_spec(_spec); _spec.loader.exec_module(params)   # pinned run record (item 5); beside this file
RULE_HASH = params.RULE_SHA
DEST = params.RULE_DEST
TEMP_PREFIX = params.RULE_TEMP_PREFIX


class Stop(Exception):
    pass


def require(ok, why):
    if not ok:
        raise Stop(why)


def ready(fd, data, owner):
    st = os.fstat(fd)
    return (stat.S_ISREG(st.st_mode) and (st.st_uid, st.st_gid) == owner
            and stat.S_IMODE(st.st_mode) == 0o644 and st.st_size == len(data)
            and os.pread(fd, len(data), 0) == data)


def publish(src, dest, owner=(0, 0), expected=RULE_HASH):
    data = Path(src).read_bytes()
    require(hashlib.sha256(data).hexdigest() == expected, "wrong rule bytes")
    require(not os.path.lexists(dest), "watched rule already exists")
    fd, name = tempfile.mkstemp(prefix=TEMP_PREFIX, suffix=".tmp", dir=dest.parent)
    temp = Path(name)
    owned = (os.fstat(fd).st_dev, os.fstat(fd).st_ino)
    try:
        view = memoryview(data)
        while view:
            view = view[os.write(fd, view):]
        os.fsync(fd)
        os.fchown(fd, *owner)
        os.fchmod(fd, 0o644)
        st = temp.lstat()
        require(ready(fd, data, owner) and (st.st_dev, st.st_ino) == owned and st.st_nlink == 1,
                "temporary rule failed final verification")
        os.link(temp, dest, follow_symlinks=False)  # atomic; FileExistsError instead of replacing
    finally:
        try:
            st = temp.lstat()
            if (st.st_dev, st.st_ino) == owned:
                temp.unlink()
            else:
                print(f"PRESERVED unowned temporary name {temp.name}", file=sys.stderr)
        except FileNotFoundError:
            pass
        finally:
            final_ok = False
            try:
                st = dest.lstat()
                final_ok = ((st.st_dev, st.st_ino) == owned and st.st_nlink == 1 and ready(fd, data, owner)
                            and not os.path.lexists(temp))
            except FileNotFoundError:
                pass
            os.close(fd)
    require(final_ok, "published rule identity, bytes, mode or link count not verified; preserved for rollback")
    print(f"RULE_PUBLISHED_ATOMIC {dest} sha256={expected} mode=0644 links=1")


if __name__ == "__main__":
    try:
        require(len(sys.argv) == 3 and Path(sys.argv[2]) == DEST and os.geteuid() == 0, "usage or identity")
        publish(Path(sys.argv[1]), DEST)
    except (Stop, OSError) as exc:
        print(f"STOP: rule publication: {type(exc).__name__}: {exc}", file=sys.stderr)
        sys.exit(3)
