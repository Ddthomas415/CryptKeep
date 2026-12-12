"""Claude probe (T1-T4 integration review). Usage: python probe.py <integrated_tree> <t1_tree> <t2_tree> <t3_tree>.
Each tree is rendered in its own subprocess so modules never mix."""
import json, subprocess, sys
RENDER = r'''
import json, sys; sys.path.insert(0, ".")
from services.control.group_a_systemd_policy import render_group_a_policy
from services.control.group_a_unit_composition import ENTRYPOINTS, compose_group_a_units
p = render_group_a_policy("frozen42")
c = compose_group_a_units("frozen42", service_user="cbp-ga-paper", alert_user="cbp-ga-alert", runtime_sources={e: "a"*64 for e in ENTRYPOINTS})
print(json.dumps({"policy": dict(p.files), "compose": dict(c.files), "stop_argv": list(p.stop_argv), "services": list(p.services), "target": p.target}))
'''
def render(tree):
    return json.loads(subprocess.run([sys.executable, "-B", "-c", RENDER], cwd=tree, capture_output=True, text=True, check=True).stdout)
I, T1, T2, T3 = (render(t) for t in sys.argv[1:5])
pre = "cbp-group-a-frozen42"
def expected_from_t1(name, text):
    text = text.replace("JobTimeoutSec=50s", "JobTimeoutSec=40s").replace("\n[Install]\nWantedBy=multi-user.target\n", "")
    if name in (f"{pre}-publisher.service.d/50-group-a-lifecycle.conf", f"{pre}-watcher.service.d/50-group-a-lifecycle.conf"):
        text += "LogRateLimitIntervalSec=30s\nLogRateLimitBurst=50\n"
    return text
for kind in ("policy", "compose"):
    mism = [n for n in set(I[kind]) | set(T1[kind]) if I[kind].get(n) != (expected_from_t1(n, T1[kind][n]) if n in T1[kind] else None)]
    print(f"{kind}: {len(I[kind])} files; integrated == T1 render + T2 timeouts/no-Install + T3 log lines: {'ALL' if not mism else 'MISMATCH ' + str(sorted(mism))}")
    missing_vs = {k: sorted(set(R[kind]) - set(I[kind])) for k, R in (("T2", T2), ("T3", T3))}
    print(f"  files present in T2/T3 render but absent from integrated: {missing_vs}")
# Every T2 and T3 change present?
for n, t in I["policy"].items():
    if "[Install]" in t or "WantedBy" in t: print("INSTALL FOUND in", n)
for n, t in I["compose"].items():
    if "[Install]" in t or "WantedBy" in t: print("INSTALL FOUND in compose", n)
# Stop budget per drop-in: JobTimeoutSec + TimeoutStopSec (inherited 20s where only in [Service])
import re
budgets = {}
for n, t in I["policy"].items():
    j = re.search(r"JobTimeoutSec=(\d+)s", t); s = re.search(r"TimeoutStopSec=(\d+)s", t)
    if j: budgets[n] = int(j.group(1)) + (int(s.group(1)) if s else 0)
print("max JobTimeoutSec+TimeoutStopSec over drop-ins:", max(budgets.values()), "; any over 60:", [n for n, b in budgets.items() if b > 60])
print("refresh drop-in:", repr(I["policy"][f"{pre}-rules-refresh.service.d/50-group-a-lifecycle.conf"]))
print("timer:", repr(I["policy"][f"{pre}-rules-refresh.timer"]))
print("target:", repr(I["policy"][f"{pre}.target"]))
log_units = sorted(n for n, t in I["policy"].items() if "LogRateLimit" in t)
sec_ok = all(t.split("LogRateLimitIntervalSec")[0].rfind("[Service]") > t.split("LogRateLimitIntervalSec")[0].rfind("[Unit]") for n, t in I["policy"].items() if "LogRateLimit" in t)
print("LogRateLimit units:", log_units, "in [Service]:", sec_ok)
print("stop_argv units:", len(I["stop_argv"]) - 4, "unique:", len(set(I["stop_argv"][4:])), "timer in stop_argv:", f"{pre}-rules-refresh.timer" in I["stop_argv"], "services:", len(I["services"]))
