#!/usr/bin/env python3
"""Render the four A1 units for one release from the pinned run record and the INSTALLED reviewed cutoff service.
Prints JSON {path: text}.
  cbp-health-<rel>.service/.timer          read-only check every 5 min (the record's health account)
  cbp-health-<rel>-critical-stop.path      watches the stop-request folder
  cbp-health-<rel>-critical-stop.service   stops exactly the cutoff's six units as the record's stop account
Usage: render_health_units.py RECORD SHA256 [UNITS_DIR]
Every name and path comes from the run record (items 4 and 5); the installed checker is pointed at the copy of the
record installed beside it ({health_base}/bin/run_record.json), pinned by the same SHA256."""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_record

rec = run_record.load(sys.argv[1], sys.argv[2]); units_dir = sys.argv[3] if len(sys.argv) > 3 else "/etc/systemd/system"
i, d = rec["inputs"], rec["derived"]; sha = rec["sha256"]
base = d["health_base"]; R = d["release_dir"]; hu = d["health_units"]
cut = open(f"{units_dir}/{d['cutoff_service']}").read()
stop = re.search(r"^ExecStart=(/usr/bin/systemctl --system --no-ask-password stop -- .+)$", cut, re.M).group(1)
assert stop.split(" -- ", 1)[1].split() == d["six"], "installed cutoff stop list differs from the run record"
hard = ("NoNewPrivileges=yes\nProtectSystem=strict\nProtectHome=yes\nPrivateTmp=yes\nPrivateDevices=yes\n"
        "ProtectKernelTunables=yes\nProtectKernelModules=yes\nProtectControlGroups=yes\nCapabilityBoundingSet=\n"
        "AmbientCapabilities=\nRestrictSUIDSGID=yes\nUMask=0077\nRestart=no\nStandardOutput=journal\nStandardError=journal\n")
health = (f"[Unit]\nDescription=Read-only health check for paper smoke {i['release']} (amendment A1)\n\n[Service]\nType=oneshot\n"
          f"User={i['accounts']['health']}\nGroup={i['accounts']['health']}\nSupplementaryGroups={d['reader_group']}\nWorkingDirectory={R}\n"
          f"ExecStart=/usr/bin/env -i PATH=/usr/bin:/bin {R}/.venv/bin/python -I -B {base}/bin/smoke_health.py check "
          f"{base}/bin/run_record.json {sha}\n"
          f"LoadCredentialEncrypted=slack-webhook:{d['slack_credential']}\n"
          f"RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6\nReadWritePaths={base}/log {base}/stop-request\nTimeoutStartSec=60s\n" + hard)
timer = (f"[Unit]\nDescription=Every 5 minutes: read-only health check for paper smoke {i['release']}\n\n[Timer]\nOnActiveSec=0\n"
         f"OnUnitActiveSec=5min\nAccuracySec=10s\nUnit={hu['service']}\n")
path = (f"[Unit]\nDescription=Critical-stop request watcher for paper smoke {i['release']} (amendment A1)\n\n[Path]\n"
        f"DirectoryNotEmpty={base}/stop-request\nUnit={hu['critical_service']}\n")
# Stop as the existing stop-only identity; then root moves the processed requests out so the watcher can fire again.
crit = (f"[Unit]\nDescription=Critical automatic stop of paper smoke {i['release']} (stop only; never starts anything)\n\n[Service]\n"
        f"Type=oneshot\nUser={i['accounts']['stop']}\nExecStart={stop}\n"
        f"ExecStopPost=+/usr/bin/find {base}/stop-request -maxdepth 1 -type f -name REQUEST-* -exec /usr/bin/mv -t {base}/stop-done -- {{}} +\n"
        f"RestrictAddressFamilies=AF_UNIX\nTimeoutStartSec=75s\n" + hard)
out = {f"/etc/systemd/system/{hu['service']}": health, f"/etc/systemd/system/{hu['timer']}": timer,
       f"/etc/systemd/system/{hu['path']}": path, f"/etc/systemd/system/{hu['critical_service']}": crit}
print(json.dumps(out, indent=1))
