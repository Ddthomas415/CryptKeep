import json, hashlib, sys, shlex
from datetime import datetime, timezone
tree, out = sys.argv[1], sys.argv[2]
sys.path.insert(0, tree)
from services.control.group_a_smoke_units import render_smoke
from services.control.group_a_smoke_cutoff import render_cutoff
REL, USER, STOP = "sm261129d01", "cbp-ga-paper", "cbp-smoke-stop"
anchor = datetime(2026, 11, 29, 12, 0, 0, tzinfo=timezone.utc)
base = render_smoke(REL, service_user=USER); over = render_cutoff(REL, service_user=USER, anchor=anchor)
files = {}
for k, v in list(base.items()) + list(over.items()):
    p = "/etc/systemd/system/" + k; assert p not in files; files[p] = v
cut = f"/etc/systemd/system/cbp-smoke-{REL}-cutoff.service"
assert files[cut].count(f"User={USER}\n") == 1
files[cut] = files[cut].replace(f"User={USER}\n", f"User={STOP}\n")   # accepted delta 418efdbe, same single-line change
six = sorted(base)
argv = shlex.split([l for l in files[cut].splitlines() if l.startswith("ExecStart=")][0][10:])
assert argv[:5] == ["/usr/bin/systemctl", "--system", "--no-ask-password", "stop", "--"] and sorted(argv[5:]) == six
assert f"OnCalendar=2026-11-30 11:58:00 UTC\n" in files[f"/etc/systemd/system/cbp-smoke-{REL}-cutoff.timer"]
users = {l for v in files.values() for l in v.splitlines() if l.startswith("User=")}
assert users == {f"User={USER}", f"User={STOP}"}
assert [p for p, v in files.items() if f"User={STOP}" in v] == [cut]
m = {"status": "OFFLINE_DRILL_CANDIDATE_NOT_AUTHORIZED_FOR_INSTALL_OR_START",
     "base_commit": "109177b0d4f223bcf0fb91dd045df376b135a5c9",
     "patches": {"smoke.patch": "f4ef67d57637e180662a60a04666c3bb904ea174b66f3f332784f3b6bfb68023",
                 "cutoff.patch": "2b871457e7cb2b7a86ce52edc03d694ee239627e37efcfda81c710706e3d2f2f"},
     "identity_delta": "same one-line cutoff User change as supervised_cutoff_candidate.json 418efdbeec70facd1897f8a41d1a24e9235126336338b87e10c51fc105bced67",
     "release": REL, "service_user": USER, "stop_user": STOP,
     "anchor_utc": "2026-11-29T12:00:00Z", "cutoff_utc": "2026-11-30T11:58:00Z", "outer_limit_utc": "2026-11-30T12:00:00Z",
     "stop_operands": argv[5:],
     "files": [{"path": p, "owner": "root:root", "mode": "0644", "sha256": hashlib.sha256(v.encode()).hexdigest(), "utf8": v} for p, v in sorted(files.items())],
     "dropin_directories": sorted({p.rsplit("/", 1)[0] for p in files if ".d/" in p})}
json.dump(m, open(out + "/drill_unit_manifest_sm261129d01.json", "w"), indent=2, sort_keys=False); open(out + "/drill_unit_manifest_sm261129d01.json", "a").write("\n")
for p, v in files.items():
    q = out + "/units/" + p.split("/etc/systemd/system/")[1]
    import os; os.makedirs(os.path.dirname(q), exist_ok=True); open(q, "w").write(v)
print("files", len(files), "dropin dirs", len(m["dropin_directories"]), "users", sorted(users))
print("operands", " ".join(argv[5:]))
