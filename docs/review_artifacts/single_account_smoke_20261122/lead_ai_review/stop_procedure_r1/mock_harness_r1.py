"""Claude mocked delta check of SMOKE_STOP_AND_SUPERVISION_R1.md smoke_quiet (verbatim) vs the original. Offline mock only."""
import json, os, subprocess, tempfile
M = "/opt/mock"; REL = "smoke001"; P = f"cbp-smoke-{REL}"
N = [f"{P}.target", f"{P}-rules-refresh.timer", f"{P}-rules-refresh.service",
     f"{P}-breakout-default-btc-strategy.service", f"{P}-breakout-default-btc-paper.service", f"{P}-publisher.service"]
def state(**over):
    u = {n: {"LoadState": "loaded", "ActiveState": "inactive", "SubState": "dead", "Result": "success", "NRestarts": "0"} for n in N}
    for n, d in over.pop("unit_over", {}).items(): u[n].update(d)
    return {"units": u, **over}
def run(script, st):
    with tempfile.TemporaryDirectory() as t:
        sf, lf = f"{t}/s.json", f"{t}/log"; json.dump(st, open(sf, "w")); open(lf, "w").close()
        env = {**os.environ, "PATH": f"{M}/bin:" + os.environ["PATH"], "FAKE_STATE": sf, "FAKE_LOG": lf, "RELEASE": REL}
        r = subprocess.run(["bash", "-c", script], env=env, capture_output=True, text=True, timeout=60)
        return r.stdout.strip().splitlines(), r.stderr.strip().splitlines()
F = {"ActiveState": "failed", "Result": "exit-code"}
cases = [
    ("clean: all six inactive, no jobs", state()),
    ("crashed strategy (failed), no jobs", state(unit_over={N[3]: F})),
    ("last refresh exited 1 (failed), no jobs", state(unit_over={N[2]: F})),
    ("two failed units", state(unit_over={N[3]: F, N[4]: F})),
    ("failed strategy + pending stop job on it", state(unit_over={N[3]: F}, jobs=[[N[3], "stop", "running"]])),
    ("failed strategy + pending start job on refresh", state(unit_over={N[3]: F}, jobs=[[N[2], "start", "waiting"]])),
    ("inactive + pending stop job", state(jobs=[[N[4], "stop", "running"]])),
    ("failed strategy, publisher deactivating", state(unit_over={N[3]: F, N[5]: {"ActiveState": "deactivating"}})),
    ("failed target unit, rest inactive", state(unit_over={N[0]: F})),
    ("one unit not-found", state(unit_over={N[4]: {"LoadState": "not-found"}})),
    ("manager unreachable", state(dbus_down=True)),
    ("unrelated full-group job only", state(jobs=[["cbp-group-a-smoke001.target", "stop", "running"]])),
]
for ver in ("orig", "r1"):
    B0, B3 = (open(f"{M}/{ver}/block{i}.sh").read() for i in (0, 3))
    script = B0 + "\n" + B3 + "\necho RC=$?"
    print(f"== {ver}")
    for name, st in cases:
        out, err = run(script, st)
        rc = [l for l in out if l.startswith("RC=")][-1]
        token = [l for l in out if l in ("ALL_INACTIVE", "FAILED_PRESENT")]
        failed = [e.split(": ", 1)[1].replace(P, "<p>") for e in err if e.startswith("failed: ")]
        print(f"  [{name}] {rc} token={token or '-'} stderr_failed={failed or '-'}")
