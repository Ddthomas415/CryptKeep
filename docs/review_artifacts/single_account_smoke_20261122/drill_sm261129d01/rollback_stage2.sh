#!/bin/bash
# Undo stage 2 only if every drill unit is inactive. Removes only files whose bytes still match the manifest.
# Keeps journals, release, state and accounts (removing those is a separate owner decision).
set -euo pipefail
REL=sm261129d01; MAN=$1; NO_SYSTEMD=${NO_SYSTEMD:-0}
if [ "$NO_SYSTEMD" != 1 ]; then
  for u in $(systemctl list-units --all --no-legend --plain "cbp-smoke-$REL*" | awk '{print $1}'); do
    [ "$(systemctl show -P ActiveState $u)" = inactive ] || { echo "STOP: $u not inactive; do not remove anything"; exit 3; }
  done
fi
rm -f /etc/polkit-1/rules.d/49-cbp-smoke-$REL-stop.rules
python3 - "$MAN" <<'PY'
import json, hashlib, os, sys
m = json.load(open(sys.argv[1]))
for f in m["files"]:
    p = f["path"]
    if os.path.lexists(p):
        if hashlib.sha256(open(p, "rb").read()).hexdigest() == f["sha256"]: os.unlink(p); print("removed", p)
        else: print("KEPT (changed since install):", p)
for d in m["dropin_directories"]:
    try: os.rmdir(d); print("removed dir", d)
    except OSError as e: print("KEPT dir", d, e)
PY
[ "$NO_SYSTEMD" = 1 ] || systemctl daemon-reload
echo "stage 2 rolled back; compare against the stage-1 receipt baseline"
