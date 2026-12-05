"""Pin stage1's release namespace independently of the file-content digest."""
import hashlib
import os
import stat
import sys


# git ls-tree -rtz 109177b0d4f223bcf0fb91dd045df376b135a5c9, plus
# four 100644 additions from build_release.sh's pinned smoke/cutoff patches.
# Hash sorted raw relative paths as: six-digit git mode, space, path, NUL.
EXPECTED = "35ace193941573159acce95ce2d6780434d611988ab9413e9205442aaf830478"


def inventory(root, *, staged=False):
    root = os.fsencode(root)
    root_mode = os.lstat(root).st_mode
    if not stat.S_ISDIR(root_mode):
        raise ValueError("release root is not a directory")
    if staged and stat.S_IMODE(root_mode) != 0o755:
        raise ValueError("noncanonical staged root permissions")
    pending = [b""]
    entries = {}
    while pending:
        parent = pending.pop()
        with os.scandir(os.path.join(root, parent)) as children:
            for child in children:
                path = os.path.join(parent, child.name)
                mode = child.stat(follow_symlinks=False).st_mode
                execute = mode & 0o111
                if stat.S_ISDIR(mode) and execute == 0o111:
                    entries[path] = b"040000"
                    pending.append(path)
                elif stat.S_ISREG(mode) and execute in (0, 0o111):
                    entries[path] = b"100755" if execute else b"100644"
                else:
                    raise ValueError(f"unexpected type or execute bits: {path!r}")
                if staged and stat.S_IMODE(mode) != (0o755 if execute else 0o644):
                    raise ValueError(f"noncanonical staged permissions: {path!r}")
    digest = hashlib.sha256()
    for path in sorted(entries):
        digest.update(entries[path] + b" " + path + b"\0")
    return digest.hexdigest()


def verify(root, expected=EXPECTED, *, staged=False):
    actual = inventory(root, staged=staged)
    if actual != expected:
        raise ValueError(f"release layout mismatch: {actual} != {expected}")


if __name__ == "__main__":
    try:
        if len(sys.argv) != 3 or sys.argv[1] not in ("source", "staged"):
            sys.exit("usage: release_layout.py source|staged ROOT")
        verify(sys.argv[2], staged=sys.argv[1] == "staged")
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
