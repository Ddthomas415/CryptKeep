#!/bin/bash
# E1 v5 Step 2 install (owner-approved 2026-12-01), run as root from stdin only after a passing precheck.
# Installs four hashed files and reloads systemd. Does NOT enable or start the timer (Step 3 is not authorized).
# Placeholders: __PKG_B64__ (base64 tar of the four files) and __EXPECTED__ (their sha256sum lines).
set -euo pipefail
umask 022
export LC_ALL=C
die(){ echo "STOP: $*"; exit 3; }
echo "install_start_utc=$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)"
for p in /opt/cryptkeep-e1 /etc/systemd/system/cryptkeep-e1-collector.service /etc/systemd/system/cryptkeep-e1-collector.timer; do
  [ ! -e "$p" ] && [ ! -L "$p" ] || die "exists $p"
done
[ "$(systemctl list-jobs --no-legend --plain --no-pager | wc -l)" = 0 ] || die "jobs queued"
IN=$(mktemp -d /root/cryptkeep-e1-incoming.XXXXXX)
printf '%s' '__PKG_B64__' | base64 -d | tar -x -C "$IN" --no-same-owner --no-same-permissions
cat > "$IN/expected.sha256" <<'SUMS'
__EXPECTED__
SUMS
(cd "$IN" && sha256sum -c --quiet expected.sha256) || die "incoming hash mismatch"
[ "$(ls "$IN" | wc -l)" = 5 ] || die "unexpected incoming files"
install -d -o root -g root -m 0755 /opt/cryptkeep-e1
install -o root -g root -m 0644 "$IN/e1_collector.py" "$IN/e1_eval.py" /opt/cryptkeep-e1/
install -o root -g root -m 0644 "$IN/cryptkeep-e1-collector.service" "$IN/cryptkeep-e1-collector.timer" /etc/systemd/system/
sed -e 's#  e1_#  /opt/cryptkeep-e1/e1_#' -e 's#  cryptkeep-e1-#  /etc/systemd/system/cryptkeep-e1-#' "$IN/expected.sha256" > "$IN/dest.sha256"
sha256sum -c "$IN/dest.sha256" || die "installed hash mismatch"
stat -c '%A %U:%G %n' /opt/cryptkeep-e1 /opt/cryptkeep-e1/* /etc/systemd/system/cryptkeep-e1-collector.*
systemd-analyze verify /etc/systemd/system/cryptkeep-e1-collector.service /etc/systemd/system/cryptkeep-e1-collector.timer \
  && echo "verify_rc=0" || die "systemd-analyze verify failed"
systemctl daemon-reload
echo "timer enabled=$(systemctl is-enabled cryptkeep-e1-collector.timer 2>&1) active=$(systemctl is-active cryptkeep-e1-collector.timer 2>&1)"
echo "service loadstate=$(systemctl show -p LoadState --value cryptkeep-e1-collector.service) active=$(systemctl is-active cryptkeep-e1-collector.service 2>&1)"
echo "jobs_queued=$(systemctl list-jobs --no-legend --plain --no-pager | wc -l)"
echo "state_dir=$( [ -e /var/lib/private/cryptkeep-e1 ] && echo present || echo absent)"
rm -rf -- "$IN"
echo "install_end_utc=$(date -u +%Y-%m-%dT%H:%M:%S.%NZ)"
