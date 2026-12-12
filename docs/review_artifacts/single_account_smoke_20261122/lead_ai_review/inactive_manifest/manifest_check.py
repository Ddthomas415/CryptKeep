import json, hashlib, sys, shlex
from datetime import datetime, timezone
tree, man = sys.argv[1], sys.argv[2]
sys.path.insert(0, tree)
from services.control.group_a_smoke_units import render_smoke
from services.control.group_a_smoke_cutoff import render_cutoff
m = json.load(open(man))
rel, user = m["release"], m["service_user_candidate"]
anchor = datetime.fromisoformat(m["earliest_start_utc"]).astimezone(timezone.utc).replace(tzinfo=timezone.utc)
base = render_smoke(rel, service_user=user)
over = render_cutoff(rel, service_user=user, anchor=anchor)
gen = {}
for k, v in list(base.items()) + list(over.items()):
    p = "/etc/systemd/system/" + k
    assert p not in gen, ("collision", p); gen[p] = v
mf = {f["path"]: f for f in m["files"]}
res = []
def chk(name, ok, detail=""): res.append((name, ok)); print(("PASS " if ok else "FAIL ") + name + (" | " + detail if detail else ""))
chk("manifest has 14 entries, unique paths", len(m["files"]) == 14 and len(mf) == 14, f"{len(m['files'])} entries, {len(mf)} unique")
chk("generated set == manifest set", set(gen) == set(mf), f"gen {len(gen)}; only-gen {sorted(set(gen)-set(mf))}; only-manifest {sorted(set(mf)-set(gen))}")
byte_bad = [p for p in gen if p in mf and mf[p]["utf8"].encode() != gen[p].encode()]
chk("manifest bytes == rendered bytes (all 14)", not byte_bad, str(byte_bad))
sha_bad = [p for p in mf if hashlib.sha256(mf[p]["utf8"].encode()).hexdigest() != mf[p]["sha256"]]
chk("stored sha256 == sha256(stored bytes)", not sha_bad, str(sha_bad))
sha_gen_bad = [p for p in gen if p in mf and hashlib.sha256(gen[p].encode()).hexdigest() != mf[p]["sha256"]]
chk("stored sha256 == sha256(rendered bytes)", not sha_gen_bad)
six = sorted(base)
chk("base roster: 6 units", len(base) == 6, " ".join(six))
svc = gen[f"/etc/systemd/system/cbp-smoke-{rel}-cutoff.service"]
ex = [l for l in svc.splitlines() if l.startswith("ExecStart=")][0][len("ExecStart="):]
argv = shlex.split(ex)
chk("stop argv head", argv[:5] == ["/usr/bin/systemctl", "--system", "--no-ask-password", "stop", "--"], str(argv[:5]))
chk("stop operands == the six base units, nothing else", sorted(argv[5:]) == six and len(argv[5:]) == 6, " ".join(argv[5:]))
tmr = gen[f"/etc/systemd/system/cbp-smoke-{rel}-cutoff.timer"]
cal = [l for l in tmr.splitlines() if l.startswith("OnCalendar=")]
chk("timer OnCalendar == manifest cutoff_utc", cal == ["OnCalendar=" + m["cutoff_utc"].replace("T", " ").replace("Z", "") + " UTC"], f"{cal} vs cutoff_utc {m['cutoff_utc']}")
chk("cutoff == earliest_start + 23h58m", (datetime.fromisoformat(m["cutoff_utc"].replace("Z","+00:00")) - anchor).total_seconds() == 23*3600+58*60)
chk("outer_limit == earliest_start + 24h", (datetime.fromisoformat(m["outer_limit_utc"].replace("Z","+00:00")) - anchor).total_seconds() == 86400)
users = sorted({l for v in gen.values() for l in v.splitlines() if l.startswith("User=")})
chk("identity in rendered units", users == [f"User={user}"], str(users))
drop = sorted(p for p in gen if p.endswith(".d/80-cutoff.conf"))
chk("drop-ins on exactly the six", sorted(p.split("/")[-2][:-2] for p in drop) == six)
meta = sorted({(f["owner"], f["mode"]) for f in m["files"]})
chk("proposed metadata uniform root:root 0644 (proposal, not renderer output)", meta == [("root:root", "0644")], str(meta))
chk("all paths under /etc/systemd/system with release prefix", all(p.startswith(f"/etc/systemd/system/cbp-smoke-{rel}") for p in mf))
chk("release name in manifest == every path", all(rel in p for p in mf))
print("RESULT", "PASS" if all(ok for _, ok in res) else "FAIL", f"{sum(ok for _,ok in res)}/{len(res)}")
