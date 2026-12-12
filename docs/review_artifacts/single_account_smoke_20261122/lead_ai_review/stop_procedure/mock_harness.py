"""Claude mocked check of SMOKE_STOP_AND_SUPERVISION.md code blocks (verbatim) against a mock systemctl. Offline."""
import json, os, subprocess, sys, tempfile
M = "/opt/mock"; REL = "smoke001"; P = f"cbp-smoke-{REL}"
NAMES = [f"{P}.target", f"{P}-rules-refresh.timer", f"{P}-rules-refresh.service",
         f"{P}-breakout-default-btc-strategy.service", f"{P}-breakout-default-btc-paper.service", f"{P}-publisher.service"]
sys.path.insert(0, "/opt/sp")
from services.control.group_a_smoke_units import render_smoke
rendered = set(render_smoke(REL, service_user="cbp-ga-paper"))
B = [open(f"{M}/block{i}.sh").read() for i in range(5)]

def state(active="inactive", **over):
    units = {n: {"LoadState": "loaded", "ActiveState": active, "SubState": "dead", "Result": "success", "NRestarts": "0"} for n in NAMES}
    for n, d in over.pop("unit_over", {}).items(): units[n].update(d)
    return {"units": units, **over}

def run(script, st, release=REL, timeout=120):
    with tempfile.TemporaryDirectory() as t:
        sf, lf = f"{t}/state.json", f"{t}/log"; json.dump(st, open(sf, "w")); open(lf, "w").close()
        env = {**os.environ, "PATH": f"{M}/bin:" + os.environ["PATH"], "FAKE_STATE": sf, "FAKE_LOG": lf, "RELEASE": release}
        r = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr, open(lf).read()

rc, out, err, _ = run(B[0], state())
print("1 names printed == renderer's six units:", set(out.split()) == rendered, "| count", len(out.split()))
for bad in ("smoke-01", "SMOKE001", "short", "a" * 41, "smoke001;rm", "*"):
    rc, out, _, log = run(B[0] + "\necho REACHED", state(), release=bad)
    print(f"1 RELEASE={bad!r}: exit {rc}, continued={'REACHED' in out}")
quiet = B[0] + "\n" + B[3] + "\necho RC=$?"
cases = {
    "all loaded+inactive, no jobs": state(),
    "all inactive, legacy 'No jobs running.' text": state(legacy_no_jobs_text=True),
    "strategy crashed earlier (ActiveState=failed, Restart=no)": state(unit_over={NAMES[3]: {"ActiveState": "failed", "Result": "exit-code"}}),
    "last refresh run exited 1 (oneshot failed)": state(unit_over={NAMES[2]: {"ActiveState": "failed", "Result": "exit-code"}}),
    "publisher still deactivating": state(unit_over={NAMES[5]: {"ActiveState": "deactivating"}}),
    "one unit not-found (wrong release / unit files removed)": state(unit_over={NAMES[4]: {"LoadState": "not-found"}}),
    "pending stop job on paper": state(jobs=[[NAMES[4], "stop", "running"]]),
    "pending start job for refresh (timer fired)": state(jobs=[[NAMES[2], "start", "waiting"]]),
    "job on an unrelated full-group unit only": state(jobs=[["cbp-group-a-smoke001.target", "stop", "running"]]),
    "manager unreachable (loss of access / bus down)": state(dbus_down=True),
}
for name, st in cases.items():
    rc, out, err, log = run(quiet, st)
    print(f"2 smoke_quiet [{name}]: {out.strip().splitlines()[-1] if out.strip() else 'no output'}")
stop = B[0] + "\n" + B[2] + "\necho STOP_RC=$?"
for name, st in {"normal stop": state("active"), "manager hangs 70 s": state("active", stop_sleep=70), "stop denied rc 4": state("active", stop_rc=4)}.items():
    rc, out, err, log = run(stop, st, timeout=150)
    print(f"3 stop [{name}]: {out.strip().splitlines()[-1]} | systemctl argv: {log.strip().splitlines()[0][:80]}... ({len(log.strip().splitlines()[0].split())-3} unit args)")
rc, out, err, log = run(B[0] + "\n" + B[1], state("active"))
print("4 monitoring block: rc", rc, "| one show call naming", len(log.split()) - 2, "args | props:", log.split()[2] if len(log.split()) > 2 else log)
rc, out, err, log = run(B[0] + "\nSTART_UTC='2026-11-23 01:00:00'; STOP_UTC='2026-11-24 01:00:00'\njournalctl() { printf '%s\\n' \"$@\"; }\n" + B[4], state())
print("5 journal argv:", " ".join(out.split()))
