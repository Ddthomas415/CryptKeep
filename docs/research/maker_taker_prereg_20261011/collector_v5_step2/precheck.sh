#!/bin/bash
# E1 v5 Step 2 precheck (owner-approved 2026-12-01). Runs as root on the server from stdin. Writes nothing persistent:
# two transient units (--collect) with the collector service's exact sandbox. No HTTP request is sent anywhere.
# Placeholder __COLLECTOR_B64__ is replaced by the base64 of the hashed e1_collector.py before sending.
set -u
export LC_ALL=C
echo "precheck_start_utc=$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)"
echo "host=$(hostname) arch=$(uname -m) kernel=$(uname -r)"
echo "python3=$(/usr/bin/python3 --version 2>&1)"
echo "systemd=$(systemctl --version | head -1)"
echo "ca_bundle=$( [ -s /etc/ssl/certs/ca-certificates.crt ] && echo present || echo MISSING)"
echo "var_avail_bytes=$(df -B1 --output=avail /var | tail -1 | tr -d ' ')"
for p in /opt/cryptkeep-e1 /etc/systemd/system/cryptkeep-e1-collector.service /etc/systemd/system/cryptkeep-e1-collector.timer \
         /var/lib/cryptkeep-e1 /var/lib/private/cryptkeep-e1; do
  if [ -e "$p" ] || [ -L "$p" ]; then echo "path_exists=$p"; else echo "path_absent=$p"; fi
done
for u in cryptkeep-e1-collector.service cryptkeep-e1-collector.timer; do
  echo "loadstate $u=$(systemctl show -p LoadState --value "$u")"
done
echo "jobs_queued=$(systemctl list-jobs --no-legend --plain --no-pager | wc -l)"
echo "timedatectl_root NTPSynchronized=$(timedatectl show -p NTPSynchronized --value 2>&1) NTP=$(timedatectl show -p NTP --value 2>&1)"
for s in systemd-timesyncd chrony chronyd ntp ntpsec; do
  st=$(systemctl is-active "$s" 2>/dev/null); [ "$st" = active ] && echo "time_service_active=$s"
done
echo "timesyncd_flag=$( [ -e /run/systemd/timesync/synchronized ] && echo present || echo absent)"
echo "monday_observer_timer=$(systemctl is-active cryptkeep-monday-quote.timer) next=$(systemctl show -p NextElapseUSecRealtime --value cryptkeep-monday-quote.timer)"

SANDBOX=(-p DynamicUser=yes -p NoNewPrivileges=yes -p ProtectSystem=strict -p ProtectHome=yes -p PrivateTmp=yes
         -p PrivateDevices=yes -p ProtectKernelTunables=yes -p ProtectKernelModules=yes -p ProtectControlGroups=yes
         -p RestrictSUIDSGID=yes -p LockPersonality=yes -p CapabilityBoundingSet= -p UMask=0077
         -p "RestrictAddressFamilies=AF_INET AF_INET6 AF_UNIX" -p SystemCallArchitectures=native
         -p RuntimeMaxSec=60)

COLLECTOR_B64='__COLLECTOR_B64__'
echo "--- sandbox clock check (collector's own kernel_clock_state and timedatectl_state)"
printf '%s' "$COLLECTOR_B64" | base64 -d | systemd-run --quiet --wait --pipe --collect --unit=cryptkeep-e1-precheck-clock \
  "${SANDBOX[@]}" /usr/bin/python3 -I -B -c '
import sys, json, hashlib
src = sys.stdin.buffer.read()
ns = {"__name__": "e1_precheck", "__file__": "/dev/null"}
exec(compile(src, "e1_collector.py", "exec"), ns)
print(json.dumps({"collector_sha256": hashlib.sha256(src).hexdigest(), "uid": __import__("os").getuid(),
                  "kernel": ns["kernel_clock_state"](), "timedatectl": ns["timedatectl_state"]()}, sort_keys=True))'
echo "clock_check_rc=$?"

echo "--- sandbox DNS + TLS handshake check (no HTTP request sent)"
systemd-run --quiet --wait --pipe --collect --unit=cryptkeep-e1-precheck-net "${SANDBOX[@]}" /usr/bin/python3 -I -B -c '
import json, socket, ssl, time
ctx = ssl.create_default_context(cafile="/etc/ssl/certs/ca-certificates.crt")
out = {}
for host in ("api.coinbase.com", "api.exchange.coinbase.com"):
    rec = {}
    t = time.time()
    try:
        addrs = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
        rec["dns_addresses"] = len({a[4][0] for a in addrs})
        with socket.create_connection((host, 443), timeout=5) as raw:
            with ctx.wrap_socket(raw, server_hostname=host) as tls:
                rec["tls_version"] = tls.version()
                rec["hostname_verified"] = True
                cert = tls.getpeercert()
                rec["cert_not_after"] = cert.get("notAfter")
        rec["ok"] = True
    except Exception as exc:
        rec["ok"] = False
        rec["error"] = type(exc).__name__ + ":" + str(exc)[:200]
    rec["seconds"] = round(time.time() - t, 3)
    out[host] = rec
print(json.dumps(out, sort_keys=True))'
echo "net_check_rc=$?"
for u in cryptkeep-e1-precheck-clock cryptkeep-e1-precheck-net; do
  echo "transient_left $u=$(systemctl show -p LoadState --value "$u.service")"
done
echo "jobs_queued_after=$(systemctl list-jobs --no-legend --plain --no-pager | wc -l)"
echo "precheck_end_utc=$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)"
