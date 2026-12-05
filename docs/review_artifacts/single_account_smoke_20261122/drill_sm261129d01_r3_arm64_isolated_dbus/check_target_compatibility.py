"""Read-only compatibility gate for the R3 ARM64 staging workflow."""
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import sys


HOST = "ubuntu-4gb-nbg1-3"
RELEASE = "sm261129d01"
ARCH = "aarch64"
PYTHON = "3.12.3"
GLIBC_MIN = (2, 34)


def target(architecture, python_version, libc):
    if architecture != ARCH:
        raise ValueError(f"target architecture {architecture!r} is not {ARCH}")
    if python_version != PYTHON:
        raise ValueError(f"target Python {python_version!r} is not the checked {PYTHON} build")
    matched = re.fullmatch(r"glibc ([0-9]+)\.([0-9]+)", libc or "")
    if not matched or tuple(map(int, matched.groups())) < GLIBC_MIN:
        raise ValueError(f"target libc {libc!r} is not glibc >= 2.34")


def check_receipt(raw):
    row = json.loads(raw)
    if (row["host"], row["release"], row["source"]) != (HOST, RELEASE, "strict SSH read-only preflight"):
        raise ValueError("host, release or evidence source does not match this packet")
    datetime.strptime(row["observed_utc"], "%Y-%m-%dT%H:%M:%SZ")
    target(row["architecture"], row["python_version"], row["libc"])


def check_live():
    if platform.system() != "Linux" or platform.python_implementation() != "CPython":
        raise ValueError("target must run Linux CPython")
    if platform.node().partition(".")[0] != HOST:
        raise ValueError("live target hostname does not match this packet")
    target(platform.machine(), platform.python_version(), os.confstr("CS_GNU_LIBC_VERSION"))


def main(args):
    try:
        if len(args) == 2 and args[0] == "receipt":
            raw = Path(args[1]).read_bytes()
            check_receipt(raw)
            print("Target receipt compatible, SHA-256:", hashlib.sha256(raw).hexdigest())
        elif args == ["live"]:
            check_live()
            print("Local target compatible: Linux ARM64, CPython 3.12.3, glibc >= 2.34")
        else:
            raise ValueError("usage: check_target_compatibility.py receipt FILE | live")
    except (ValueError, OSError, TypeError, KeyError) as exc:
        print(f"STOP: {exc}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
