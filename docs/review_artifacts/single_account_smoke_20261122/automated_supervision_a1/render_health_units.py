#!/usr/bin/env python3
"""Render the four A1 units for one release from the INSTALLED reviewed cutoff service. Prints JSON {path: text}.
  cbp-health-<rel>.service/.timer          read-only check every 5 min (user cbp-smoke-health)
  cbp-health-<rel>-critical-stop.path      watches the stop-request folder
  cbp-health-<rel>-critical-stop.service   stops exactly the cutoff's six units as cbp-smoke-stop (existing stop-only grant)"""
import hashlib, json, re, sys
rel = sys.argv[1]; units_dir = sys.argv[2] if len(sys.argv) > 2 else "/etc/systemd/system"
assert re.fullmatch(r"[a-z0-9]{8,40}", rel)
p = f"cbp-smoke-{rel}"; base = f"/srv/cryptkeep/smoke-health/{rel}"; R = f"/srv/cryptkeep/releases/{rel}"
cut = open(f"{units_dir}/{p}-cutoff.service").read()
stop = re.search(r"^ExecStart=(/usr/bin/systemctl --system --no-ask-password stop -- .+)$", cut, re.M).group(1)
assert len(stop.split(" -- ", 1)[1].split()) == 6
rs = "cbp-rs-" + hashlib.sha256(rel.encode()).hexdigest()[:20]
hard = ("NoNewPrivileges=yes\nProtectSystem=strict\nProtectHome=yes\nPrivateTmp=yes\nPrivateDevices=yes\n"
        "ProtectKernelTunables=yes\nProtectKernelModules=yes\nProtectControlGroups=yes\nCapabilityBoundingSet=\n"
        "AmbientCapabilities=\nRestrictSUIDSGID=yes\nUMask=0077\nRestart=no\nStandardOutput=journal\nStandardError=journal\n")
health = (f"[Unit]\nDescription=Read-only health check for paper smoke {rel} (amendment A1)\n\n[Service]\nType=oneshot\n"
          f"User=cbp-smoke-health\nGroup=cbp-smoke-health\nSupplementaryGroups={rs}\nWorkingDirectory={R}\n"
          f"ExecStart=/usr/bin/env -i PATH=/usr/bin:/bin {R}/.venv/bin/python -I -B {base}/bin/smoke_health.py check {rel}\n"
          f"LoadCredentialEncrypted=slack-webhook:/etc/cryptkeep/smoke/{rel}/slack-webhook.cred\n"
          f"RestrictAddressFamilies=AF_UNIX AF_INET AF_INET6\nReadWritePaths={base}/log {base}/stop-request\nTimeoutStartSec=60s\n" + hard)
timer = (f"[Unit]\nDescription=Every 5 minutes: read-only health check for paper smoke {rel}\n\n[Timer]\nOnActiveSec=0\n"
         f"OnUnitActiveSec=5min\nAccuracySec=10s\nUnit=cbp-health-{rel}.service\n")
path = (f"[Unit]\nDescription=Critical-stop request watcher for paper smoke {rel} (amendment A1)\n\n[Path]\n"
        f"DirectoryNotEmpty={base}/stop-request\nUnit=cbp-health-{rel}-critical-stop.service\n")
# Stop as the existing stop-only identity; then root moves the processed requests out so the watcher can fire again.
crit = (f"[Unit]\nDescription=Critical automatic stop of paper smoke {rel} (stop only; never starts anything)\n\n[Service]\n"
        f"Type=oneshot\nUser=cbp-smoke-stop\nExecStart={stop}\n"
        f"ExecStopPost=+/usr/bin/find {base}/stop-request -maxdepth 1 -type f -name REQUEST-* -exec /usr/bin/mv -t {base}/stop-done -- {{}} +\n"
        f"RestrictAddressFamilies=AF_UNIX\nTimeoutStartSec=75s\n" + hard)
out = {f"/etc/systemd/system/cbp-health-{rel}.service": health, f"/etc/systemd/system/cbp-health-{rel}.timer": timer,
       f"/etc/systemd/system/cbp-health-{rel}-critical-stop.path": path,
       f"/etc/systemd/system/cbp-health-{rel}-critical-stop.service": crit}
print(json.dumps(out, indent=1))
