# A1 item E correction R2 for the paper-only drill

Bot relation: BOT_RULES; runtime configuration and host not inspected.
Offline candidate, READY_FOR_INDEPENDENT_REVIEW. Do not install or invoke it
on the host without separate authorization. Supersedes only the proposed
emergency_stop.sh from A1 bundle 92112885...a7a if accepted. The original
bundle and the six frozen stop operands are unchanged.

The command calls only the frozen six-unit stop, with a bounded timeout.
It then requires two quiescence samples, separated by a five-second wait,
covering unit state, release jobs, zero service main PIDs and the kernel's
recursive cgroup-v2 population flag. A removed cgroup is accepted only if
the manager no longer advertises it and the expected entry is absent from
a successful listing of system.slice. A query or evidence error does not
clear a restart. The record is created exclusively under protected /var/log,
not in the monitor's writable tree. If the record is unavailable, the stop
is still attempted.

Only exit 0 together with QUIESCENT_CLEAN clears item E for restart under
the approved drill procedure. If either sample observes a failed unit, even
when all cgroups are empty, the script reports STOPPED_AFTER_FAILURE and exits
1. This corrects the only blocker from the independent R1 review. The R1
bundle is preserved. This tool does not restart anything.

Verification: shasum -a 256 -c SHA256SUMS; bash -n emergency_stop.sh;
python3 -B -m unittest -q. The fixtures fake the manager and kernel files.
Real systemd output, cgroup v2 and the protected log destination on the
intended host remain unverified. No 24-hour A1 automation changes are included.

What do I know that could change the owner's decision that I have not yet said?
No automatic-supervision blocker is closed by this item E correction.
