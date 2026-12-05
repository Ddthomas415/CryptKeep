"""Run the single bounded forward command and check its OS process group."""

import os
import subprocess
import sys


def run(command, wait_seconds, lock_fd):
    try:
        proc = subprocess.Popen(command, start_new_session=True, pass_fds=(lock_fd,))
    except OSError as exc:
        print(f"STAGING_GROUP UNKNOWN: {type(exc).__name__}", file=sys.stderr)
        return 125
    try:
        rc = proc.wait(timeout=wait_seconds)
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"STAGING_GROUP {proc.pid} UNKNOWN: {type(exc).__name__}", file=sys.stderr)
        return 125
    try:
        os.killpg(proc.pid, 0)
    except ProcessLookupError:
        if 0 <= rc < 124:
            return rc
        print(f"STAGING_GROUP {proc.pid}: interrupted forward exit={rc}; preserve", file=sys.stderr)
    except OSError as exc:
        print(f"STAGING_GROUP {proc.pid} UNKNOWN: {type(exc).__name__}", file=sys.stderr)
    else:
        print(f"STAGING_GROUP {proc.pid} STILL_PRESENT", file=sys.stderr)
    return 125


if __name__ == "__main__":
    sys.exit(run(sys.argv[2:], int(sys.argv[1]) + 8, 9))
