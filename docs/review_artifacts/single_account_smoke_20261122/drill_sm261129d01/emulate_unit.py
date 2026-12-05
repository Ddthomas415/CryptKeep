"""Rehearsal only: start one rendered unit's ExecStart under an approximation of its systemd sandbox
(ProtectSystem=strict via read-only /, ReadWritePaths/ReadOnlyPaths/BindReadOnlyPaths binds, PrivateTmp tmpfs,
User=, NoNewPrivileges, env -i from ExecStart) inside a NEW EMPTY NETWORK NAMESPACE (no market-data calls possible).
Checks Assert* first. Not a systemd test: no cgroups, KillMode, timeouts, journald or dependency semantics."""
import shlex, subprocess, sys, os
unit, seconds = sys.argv[1], int(sys.argv[2])
kv = []
for line in open(unit):
    line = line.rstrip("\n")
    if "=" in line and not line.startswith(("[", "#")):
        k, v = line.split("=", 1); kv.append((k, v))
get = lambda k: [v for kk, v in kv if kk == k]
for p in get("AssertPathIsDirectory"):
    assert os.path.isdir(p), ("AssertPathIsDirectory", p)
for p in get("AssertPathExists"):
    assert os.path.exists(p), ("AssertPathExists", p)
user = get("User")[0]; wd = get("WorkingDirectory")[0]; argv = shlex.split(get("ExecStart")[0])
rw = [p for v in get("ReadWritePaths") for p in v.split()]
ro = [p for v in get("ReadOnlyPaths") for p in v.split()]
binds = [v.split(":")[:2] for v in get("BindReadOnlyPaths")]
for p in rw + ro:
    assert os.path.exists(p), ("path for ReadWritePaths/ReadOnlyPaths missing; systemd would fail namespace setup", p)
sh = ["set -e", "mount --make-rprivate /", "mount -o remount,bind,ro / || mount --bind -o ro / /",
      "mount --bind /srv /srv", "mount -o remount,bind,ro /srv"]
for p in rw: sh += [f"mount --bind {shlex.quote(p)} {shlex.quote(p)}", f"mount -o remount,bind,rw {shlex.quote(p)}"]
for p in ro: sh += [f"mount --bind {shlex.quote(p)} {shlex.quote(p)}", f"mount -o remount,bind,ro {shlex.quote(p)}"]
for s, d in binds: sh += [f"mount --bind {shlex.quote(s)} {shlex.quote(d)}", f"mount -o remount,bind,ro {shlex.quote(d)}"]
sh += ["mount -t tmpfs -o mode=1777 tmpfs /tmp", f"cd {shlex.quote(wd)}",
       f"umask {(get('UMask') or ['022'])[0]}; exec timeout -s TERM -k 5 {seconds} setpriv --reuid={user} --regid={user} --init-groups --no-new-privs " + " ".join(map(shlex.quote, argv))]
r = subprocess.run(["unshare", "-m", "-n", "sh", "-c", "\n".join(sh)], capture_output=True, text=True)
print(f"unit={os.path.basename(unit)} rc={r.returncode}")
print("stdout:", r.stdout[-1500:]); print("stderr:", r.stderr[-2500:])
