"""One coalescing stop-failure episode per paper release, never an instruction to stop."""
from contextlib import ExitStack, contextmanager
import fcntl
import os
import re
import secrets
import stat

from services.alerts.group_a_observations import _directory
from services.control.group_a_systemd_policy import render_group_a_policy


@contextmanager
def release_inbox(release):
    render_group_a_policy(release)
    with ExitStack() as stack:
        directory = None
        for name in ("/", "var", "lib", "cryptkeep", "stop-inbox", release):
            directory = stack.enter_context(_directory((name,), parent=directory))
            info = os.fstat(directory)
            if info.st_uid != 0 or info.st_mode & 0o022:
                raise ValueError("unsafe_stop_inbox")
        yield directory


def _slot(parent, write):
    flags = os.O_RDWR if write else os.O_RDONLY
    fd = os.open("stop_failed.slot", flags | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=parent)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o640
                or info.st_nlink != 1 or info.st_size != 32 or (write and info.st_uid != os.geteuid())):
            raise ValueError("unsafe_stop_slot")
        fcntl.flock(fd, (fcntl.LOCK_EX if write else fcntl.LOCK_SH) | fcntl.LOCK_NB)
        if write:
            token = secrets.token_hex(16)
            if os.pwrite(fd, token.encode("ascii"), 0) != 32:
                raise OSError("short_stop_slot_write")
            os.fsync(fd)
            return token
        raw = os.pread(fd, 32, 0)
        if not re.fullmatch(b"[0-9a-f]{32}", raw):
            raise ValueError("invalid_stop_slot")
        return None if raw == b"0" * 32 else raw.decode("ascii")
    finally:
        os.close(fd)


def mark(parent):
    return _slot(parent, True)


def read(parent):
    return _slot(parent, False)


def acknowledged(directory):
    try:
        fd = os.open("stop_failed.ack", os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=directory)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid()
                or info.st_nlink != 1 or stat.S_IMODE(info.st_mode) != 0o600):
            raise ValueError("unsafe_stop_ack")
        raw = stream.read(33)
        if not re.fullmatch(b"[0-9a-f]{32}", raw):
            raise ValueError("invalid_stop_ack")
        return raw.decode("ascii")


def acknowledge(directory, token):
    temp = ".stop_ack_" + secrets.token_hex(8)
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(token.encode("ascii"))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, "stop_failed.ack", src_dir_fd=directory, dst_dir_fd=directory)
        os.fsync(directory)
    finally:
        try:
            os.unlink(temp, dir_fd=directory)
        except FileNotFoundError:
            pass
