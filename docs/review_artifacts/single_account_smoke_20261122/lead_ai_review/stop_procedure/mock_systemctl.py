#!/usr/bin/env python3
# Mock systemctl driven by $FAKE_STATE (JSON). Records every invocation to $FAKE_LOG. Offline only.
import json, os, sys, time
st = json.load(open(os.environ["FAKE_STATE"])); open(os.environ["FAKE_LOG"], "a").write(" ".join(sys.argv[1:]) + "\n")
if st.get("dbus_down"): print("Failed to connect to bus: No such file or directory", file=sys.stderr); sys.exit(1)
args = [a for a in sys.argv[1:] if a not in ("--system", "--no-pager", "--plain", "--full", "--no-legend", "--")]
cmd = args[0]; rest = args[1:]
units = st["units"]
def unit(u): return units.get(u, {"LoadState": "not-found", "ActiveState": "inactive", "SubState": "dead", "Result": "success", "NRestarts": "0"})
if cmd == "show":
    props, value, names = None, False, []
    i = 0
    while i < len(rest):
        a = rest[i]
        if a.startswith("--property="): props = a.split("=", 1)[1].split(",")
        elif a == "-p": props = rest[i + 1].split(","); i += 1
        elif a == "--value": value = True
        else: names.append(a)
        i += 1
    out = []
    for n in names:
        d = {"Id": n, **unit(n)}
        out.append("\n".join((d.get(p, "") if value else f"{p}={d.get(p, '')}") for p in props))
    print("\n\n".join(out)); sys.exit(0)
if cmd == "list-jobs":
    jobs = st.get("jobs", [])
    if not jobs: print("No jobs running." if st.get("legacy_no_jobs_text") else "", end="")
    for j, (u, typ, state) in enumerate(jobs, 1): print(f"{100+j} {u} {typ} {state}")
    sys.exit(0)
if cmd == "stop":
    time.sleep(st.get("stop_sleep", 0))
    for n in rest:
        if n in units and units[n]["ActiveState"] in ("active", "activating"): units[n]["ActiveState"] = "inactive"
    json.dump(st, open(os.environ["FAKE_STATE"], "w")); sys.exit(st.get("stop_rc", 0))
print("mock: unsupported", cmd, file=sys.stderr); sys.exit(2)
