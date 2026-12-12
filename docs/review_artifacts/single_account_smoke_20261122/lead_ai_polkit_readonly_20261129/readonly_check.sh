# Read-only polkit query for sm261129d01 (Claude, 2026-11-29). Run as root on the host via: bash -s
# No rule install, no file writes, no unit/stop/start/reload, no authentication (pkcheck without -u).
# Spawns two short-lived `sleep` subjects as the existing service users, then kills them.
set -u
export LC_ALL=C TZ=UTC PATH=/usr/sbin:/usr/bin:/sbin:/bin
REL=sm261129d01; P=cbp-smoke-$REL
echo "host=$(hostname) utc=$(date -u +%FT%TZ) euid=$(id -u)"
if [ "$(hostname)" != ubuntu-4gb-nbg1-3 ] || [ "$(id -u)" != 0 ]; then echo STOP_wrong_host_or_user; exit 3; fi
if [ "$(date +%s)" -ge 1796036400 ]; then echo STOP_staging_window_closed; exit 3; fi
echo "polkitd=$(dpkg-query -W -f='${Version}' polkitd 2>/dev/null)"
for d in /etc/polkit-1/rules.d /usr/share/polkit-1/rules.d; do
  if [ -e "$d/49-$P-stop.rules" ] || [ -L "$d/49-$P-stop.rules" ]; then echo "STOP_rule_present=$d"; exit 3; fi
done
echo "rule_absent=yes"
echo "smoke_units=$(systemctl list-units --all --no-legend --plain | grep -c -- "$P") smoke_unit_files=$(systemctl list-unit-files --no-legend | grep -c -- "$P") smoke_jobs=$(systemctl list-jobs --no-legend | grep -c -- "$P")"
PK=/root/cbp-drill-$REL-recovery-r3-incoming/packet
echo "r3_sums=$(sha256sum "$PK/SHA256SUMS" 2>/dev/null | cut -c1-64)"
if (cd "$PK" && sha256sum --strict --status -c SHA256SUMS); then echo r3_files=ok; else echo r3_files=BAD; fi
echo "lock_dir=$(stat -c '%U:%G:%a' /root/cbp-drill-$REL-arm64-isolated-incoming 2>&1)"
UNITS="$P-breakout-default-btc-paper.service $P-breakout-default-btc-strategy.service $P-publisher.service $P-rules-refresh.service $P-rules-refresh.timer $P.target"
probe() {
  local user=$1; shift; local uid gid pid st rc u
  uid=$(id -u "$user") || { echo "no_user=$user"; return; }; gid=$(id -g "$user")
  setpriv --reuid="$uid" --regid="$gid" --groups="$gid" -- sleep 30 & pid=$!
  sleep 0.5
  st=$(awk '{print $22}' "/proc/$pid/stat")
  echo "subject user=$user uid=$uid uids=$(awk '/^Uid:/{print $2,$3,$4,$5}' /proc/$pid/status)"
  for u in "$@"; do
    pkcheck --action-id org.freedesktop.systemd1.manage-units --process "$pid,$st,$uid" --detail unit "$u" --detail verb stop >/dev/null 2>&1; rc=$?
    echo "probe user=$user unit=$u verb=stop rc=$rc"
  done
  kill "$pid" 2>/dev/null; wait "$pid" 2>/dev/null
  if [ -e "/proc/$pid" ]; then echo "subject_still_present=$pid"; fi
}
probe cbp-ga-paper $UNITS
probe cbp-smoke-stop "$P-breakout-default-btc-paper.service"
echo "DONE utc=$(date -u +%FT%TZ)"
