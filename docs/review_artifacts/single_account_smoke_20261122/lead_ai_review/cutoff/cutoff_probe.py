"""Claude probe (smoke cutoff review). Run from the patched tree. Offline: renders text only."""
import os, shlex, sys
from datetime import datetime, timedelta, timezone
sys.path.insert(0, ".")
from services.control.group_a_smoke_units import render_smoke
from services.control.group_a_smoke_cutoff import render_cutoff
REL = "smoke001"; user = "cbp-ga-paper"
smoke = render_smoke(REL, service_user=user)
anchor = datetime(2026, 11, 24, 12, 0, 0, tzinfo=timezone.utc)
cut = render_cutoff(REL, service_user=user, anchor=anchor)
timer, action = f"cbp-smoke-{REL}-cutoff.timer", f"cbp-smoke-{REL}-cutoff.service"
cmd = [l.split("=", 1)[1] for l in cut[action].splitlines() if l.startswith("ExecStart=")][0]
argv = shlex.split(cmd)
print("stop argv head:", argv[:5]); print("stop targets == the six smoke units:", sorted(argv[5:]) == sorted(smoke), "| count", len(argv[5:]))
print("cutoff timer/service in stop list:", timer in argv or action in argv)
dropins = {k for k in cut if k.endswith(".d/80-cutoff.conf")}
print("drop-ins cover exactly the six:", {d[:-len('.d/80-cutoff.conf')] for d in dropins} == set(smoke))
print("timer:", repr(cut[timer])); print("action:", repr(cut[action]))
print("cutoff units have PartOf/Requisite/WantedBy/Install:", [k for k in (timer, action) if any(x in cut[k] for x in ("PartOf", "Requisite", "WantedBy", "[Install]"))])
for a in (datetime(2026, 11, 24, 12, 0, 0, tzinfo=timezone.utc), datetime(2028, 2, 28, 0, 1, 7, tzinfo=timezone.utc),
          datetime(2026, 12, 31, 23, 59, 59, tzinfo=timezone.utc), datetime(2026, 3, 29, 1, 30, tzinfo=timezone.utc)):
    t = render_cutoff(REL, service_user=user, anchor=a)[timer]
    oc = [l for l in t.splitlines() if l.startswith("OnCalendar=")][0]
    print(f"anchor {a.isoformat()} -> {oc} (expected {(a + timedelta(hours=23, minutes=58)):%Y-%m-%d %H:%M:%S} UTC)")
from zoneinfo import ZoneInfo
for name, a in (("ZoneInfo('UTC')", datetime(2026, 11, 24, 12, tzinfo=ZoneInfo("UTC"))), ("timezone(timedelta(0))", datetime(2026, 11, 24, 12, tzinfo=timezone(timedelta(0)))),
                ("past anchor 2020", datetime(2020, 1, 1, tzinfo=timezone.utc))):
    try: render_cutoff(REL, service_user=user, anchor=a); print(f"{name}: ACCEPTED")
    except ValueError as e: print(f"{name}: refused ({e})")
out = sys.argv[1]
for name, text in {**smoke, **cut}.items():
    path = os.path.join(out, name); os.makedirs(os.path.dirname(path), exist_ok=True); open(path, "w").write(text)
print("wrote", len(smoke) + len(cut), "files to", out)
