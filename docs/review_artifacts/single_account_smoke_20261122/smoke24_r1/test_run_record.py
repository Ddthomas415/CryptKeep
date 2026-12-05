"""Tests for run_record.py (24 h assignment item 5).
1. The drill record, read through the pinned hash, derives exactly the literals that the accepted R4 packet hard-codes
   (release, accounts, reader group, prefixes, rule destination and temp prefix, ledger and receipt, staging cutoff,
   pre-arm windows, cutoff, baseline/watch/outer offsets, journal start, manifest and rule hashes, OnCalendar).
2. A mismatched, malformed or inconsistent record stops before anything else.
Run: python3 -B test_run_record.py [R4_PACKET_DIR]"""
import copy, hashlib, importlib.util, json, re, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
R4 = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else HERE.parent / "drill_sm261129d01_inactive_recovery_r4"
spec = importlib.util.spec_from_file_location("run_record", HERE / "a1" / "run_record.py")   # one canonical copy
rr = importlib.util.module_from_spec(spec); spec.loader.exec_module(rr)
REC = HERE / "run_record_sm261129d01.json"
SHA = hashlib.sha256(REC.read_bytes()).hexdigest()
results = []


def check(name, ok, detail=""):
    results.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


def lit(file, pattern):
    m = re.search(pattern, (R4 / file).read_text(), re.M)
    return m.group(1) if m else None


rec = rr.load(REC, SHA); i = rec["inputs"]; d = rec["derived"]; t = i["times"]
lib = (R4 / "drill_lib.sh").read_text()
check("release = drill_lib REL", i["release"] == lit("drill_lib.sh", r"^REL=(\S+)$"))
check("accounts and reader group = drill_lib", lit("drill_lib.sh", r"^PAPER=(\S+);") == i["accounts"]["paper"]
      and lit("drill_lib.sh", r"STOPU=(\S+);") == i["accounts"]["stop"] and lit("drill_lib.sh", r"RS=(\S+)$") == d["reader_group"])
check("r2_guard NAMES and PREFIX", lit("r2_guard.py", r'^NAMES = \("([^"]+)"') == i["accounts"]["paper"]
      and f'"{d["reader_group"]}"' in lit("r2_guard.py", r"^NAMES = (.+)$")
      and lit("r2_guard.py", r'^PREFIX = \((.+)\)$') == ", ".join(f'"{x}"' for x in d["prefixes"]))
check("smoke root = drill_lib SMOKE_ROOT", i["smoke_root"] == lit("drill_lib.sh", r"^SMOKE_ROOT=(\S+)$"))
check("rule destination = drill_lib RULE_DEST and publish_rule DEST",
      lit("drill_lib.sh", r"^RULE_DEST=(\S+)$").replace("$REL", i["release"]) == d["rule_dest"] ==
      lit("publish_rule.py", r'^DEST = Path\("([^"]+)"\)'))
check("rule temp prefix = publish_rule TEMP_PREFIX", lit("publish_rule.py", r'^TEMP_PREFIX = "([^"]+)"') == d["rule_temp_prefix"])
check("ledger and receipt = drill_lib", lit("drill_lib.sh", r"^LEDGER=(\S+)$").replace("$REL", i["release"]) == i["journal"]["ledger"]
      and lit("drill_lib.sh", r"^RECEIPT=(\S+)$").replace("$REL", i["release"]) == i["journal"]["receipt"])
check("staging cutoff = drill_lib STAGING_CUTOFF", int(lit("drill_lib.sh", r"STAGING_CUTOFF=(\d+)")) == t["staging_cutoff"])
check("cutoff = cutoff_proof FIRE_REALTIME", int(lit("cutoff_proof.py", r"^FIRE_REALTIME = (\d+)$")) == t["cutoff"])
check("cutoff_proof prefix", lit("cutoff_proof.py", r'^P = "([^"]+)"$') == d["prefix"] == lit("stage2_verify.py", r'^PREFIX = "([^"]+)"$'))
cp = (R4 / "cutoff_proof.py").read_text()
check("baseline window offsets = cutoff_proof", "FIRE_REALTIME-1200 <= b()[\"realtime\"] <= FIRE_REALTIME-1080" in cp
      and d["baseline_window"] == [t["cutoff"] - 1200, t["cutoff"] - 1080])
check("watch window offsets = cutoff_proof", "FIRE_REALTIME-123 <= now <= FIRE_REALTIME-117" in cp
      and d["watch_window"] == [t["cutoff"] - 123, t["cutoff"] - 117])
check("outer = cutoff_proof OUTER", "OUTER = FIRE_REALTIME + 120" in cp and d["outer"] == t["cutoff"] + 120)
check("journal start = cutoff_proof --since", f'"--since", "{d["journal_since"]}"' in cp)
pa = (R4 / "stage3_prearm.sh").read_text() if (R4 / "stage3_prearm.sh").exists() else ""
if pa:
    check("pre-arm windows = stage3_prearm", f"date -u -d '{rr.utc(t['prearm_check_from'])}'" in pa
          and f"date -u -d '{rr.utc(t['arm_from'])}'" in pa and f"date -u -d '{d['cutoff_calendar']}'" in pa
          and '"$((fire-600))"' in pa and t["arm_until"] == t["cutoff"] - 600)
sums = dict(reversed(l.split("  ", 1)) for l in (R4 / "SHA256SUMS").read_text().splitlines() if "  " in l)
check("manifest and rule hashes = R4 SHA256SUMS", sums.get(i["artifacts"]["manifest"]["file"]) == i["artifacts"]["manifest"]["sha256"]
      and sums.get(i["artifacts"]["rule"]["file"]) == i["artifacts"]["rule"]["sha256"])
check("manifest and rule bytes match the record", all(
    hashlib.sha256((R4 / a["file"]).read_bytes()).hexdigest() == a["sha256"] for a in i["artifacts"].values()))
check("manifest's cutoff timer uses the derived OnCalendar", f"OnCalendar={d['cutoff_calendar']}" in (R4 / i["artifacts"]["manifest"]["file"]).read_text())
check("rule names exactly the derived six units", all(u in (R4 / i["artifacts"]["rule"]["file"]).read_text() for u in d["six"]))
man = json.loads((R4 / i["artifacts"]["manifest"]["file"]).read_text())
man = json.loads((R4 / i["artifacts"]["manifest"]["file"]).read_text())
check("manifest anchor, cutoff, outer limit, users and stop operands = record",
      man["anchor_utc"] == d["anchor_utc"] and man["cutoff_utc"] == d["cutoff_utc"] and man["outer_limit_utc"] == d["outer_limit_utc"]
      and man["service_user"] == i["accounts"]["paper"] and man["stop_user"] == i["accounts"]["stop"]
      and man["stop_operands"] == d["six"] and man["release"] == i["release"], {k: man.get(k) for k in ("anchor_utc", "cutoff_utc", "outer_limit_utc")})
check("manifest's unit set covers the derived six, cutoff timer and service",
      all(u in json.dumps(man) for u in [*d["six"], d["cutoff_timer"], d["cutoff_service"]]))


def refused(name, mutate=None, raw=None, sha=None):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "r.json"
        if raw is None:
            obj = json.loads(REC.read_text()); mutate(obj); raw = (json.dumps(obj, indent=1, sort_keys=True) + "\n").encode()
        p.write_bytes(raw)
        try:
            rr.load(p, sha or hashlib.sha256(raw).hexdigest()); check(name, False, "accepted")
        except rr.RecordError as e:
            check(name, True); return str(e)


refused("wrong pinned hash", raw=REC.read_bytes(), sha="0" * 64)
refused("record changed after pinning", raw=REC.read_bytes() + b" ", sha=SHA)
refused("extra key", lambda o: o.update(extra=1))
refused("missing key", lambda o: o["times"].pop("anchor"))
refused("bool where an int is required", lambda o: o["times"].update(cutoff=True))
refused("duplicate key", raw=b'{"schema": "a", "schema": "b"}')
assert b'"anchor": 1795953600' in REC.read_bytes()
refused("NaN", raw=REC.read_bytes().replace(b'"anchor": 1795953600', b'"anchor": NaN'))
refused("drill record relabelled smoke24 (armed after its anchor)", lambda o: o.update(kind="smoke24"))
refused("cutoff not anchor + 23 h 58 min", lambda o: o["times"].update(anchor=o["times"]["anchor"] + 60))
refused("arm window reaching the last 600 s", lambda o: o["times"].update(arm_until=o["times"]["cutoff"] - 599))
refused("pre-arm before the staging cutoff", lambda o: o["times"].update(prearm_check_from=o["times"]["staging_cutoff"] - 1))
refused("legacy /srv/cryptkeep layout", lambda o: o.update(smoke_root="/srv/cryptkeep"))
refused("two accounts the same", lambda o: o["accounts"].update(health="cbp-smoke-stop"))
refused("ledger equal to receipt", lambda o: o["journal"].update(receipt=o["journal"]["ledger"]))
refused("ledger outside /root", lambda o: o["journal"].update(ledger="/tmp/x.tsv"))
refused("artifact path with a directory", lambda o: o["artifacts"]["rule"].update(file="../x.rules"))
refused("release with shell characters", lambda o: o.update(release="sm2611$(id)"))


def smoke24(o):
    a = 1797000000
    o.update(kind="smoke24", release="sm261207s01")
    o["times"] = {"staging_cutoff": a - 7200, "prearm_check_from": a - 1800, "arm_from": a - 900, "arm_until": a - 60,
                  "anchor": a, "cutoff": a + 86280}


with tempfile.TemporaryDirectory() as td:
    o = json.loads(REC.read_text()); smoke24(o); raw = (json.dumps(o, indent=1, sort_keys=True) + "\n").encode()
    p = Path(td) / "s.json"; p.write_bytes(raw)
    r2 = rr.load(p, hashlib.sha256(raw).hexdigest())
    check("a consistent smoke24 record (cutoff = anchor + 23 h 58 min) is accepted",
          r2["derived"]["cutoff_calendar"] == rr.utc(1797000000 + 86280) and r2["derived"]["reader_group"].startswith("cbp-rs-"))
refused("smoke24 arming after the anchor", lambda o: (smoke24(o), o["times"].update(arm_until=o["times"]["anchor"] + 1)))

import subprocess
out = subprocess.run([sys.executable, "-I", "-B", str(HERE / "a1" / "run_record.py"), "shell", str(REC), SHA], capture_output=True, text=True)
env = dict(l.split("=", 1) for l in out.stdout.splitlines())
check("shell output: one quoted assignment per name, validated values", out.returncode == 0 and env["REL"] == "sm261129d01"
      and env["FIRE"] == "1796039880" and env["RS"] == "cbp-rs-a4653e91113030a802ec" and len(env) == len(rr.SHELL))
bad = subprocess.run([sys.executable, "-I", "-B", str(HERE / "a1" / "run_record.py"), "shell", str(REC), "1" * 64], capture_output=True, text=True)
check("shell output refuses a mismatched hash with exit 3 and prints nothing", bad.returncode == 3 and bad.stdout == "")
print(f"{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)
