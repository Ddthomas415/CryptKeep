import os, sys, time, json
sys.path.insert(0, "/opt/t1r"); os.chdir("/opt/t1r")
from pathlib import Path
from services.alerts.group_a_observations import observe_group_a_status
release = sys.argv[1]; root = Path("/srv/cryptkeep/state")/release
r = observe_group_a_status(release, root, now_ms=int(time.time()*1000)+1)
codes = lambda xs: sorted({f.code for f in xs if f.code.startswith("rules_refresh")})
print("ALERTS", codes(r.alerts), "| failing scopes:", sum(f.code=="rules_refresh_failing" for f in r.alerts),
      "| UNKNOWN", codes(r.missing), sum(f.code.startswith("rules_refresh") for f in r.missing))
