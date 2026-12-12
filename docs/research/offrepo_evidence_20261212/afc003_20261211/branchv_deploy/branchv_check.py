"""Branch V integrity check and gap report. Read-only over the collector output; never fetches or backfills.
For every UTC date from the first collected date to yesterday: a day is COMPLETE if it has a run whose manifest lists
no failures, PARTIAL if it has runs but every run has failures, MISSING if it has no run. Every stored file listed in a
manifest is re-hashed and decompressed and parsed as JSON. New MISSING/PARTIAL days are appended once to
registers/gaps.jsonl (append-only). Writes check_status.json; on Mondays also reports/weekly_gap_<date>.json.
Exit: 0 yesterday COMPLETE and no integrity errors; 1 otherwise (the systemd unit then shows as failed)."""
import gzip, hashlib, json, os, sys, glob, datetime as dt

root = sys.argv[sys.argv.index("--root") + 1] if "--root" in sys.argv else "/var/lib/cryptkeep-branchv"
today = dt.datetime.now(dt.timezone.utc).date(); yday = today - dt.timedelta(days=1)
days = sorted(os.path.basename(p) for p in glob.glob(os.path.join(root, "raw", "????-??-??")))
status = {}; integrity = []
if days:
    d = dt.date.fromisoformat(days[0])
    while d <= today:
        ds = d.isoformat(); runs = sorted(glob.glob(os.path.join(root, "raw", ds, "run_*Z")))
        best = "MISSING"
        for r in runs:
            mp = os.path.join(r, "manifest.json")
            if not os.path.exists(mp): integrity.append(f"{r}: no manifest (run interrupted)"); continue
            m = json.load(open(mp))
            for e in m["entries"]:
                if not e.get("file"): continue
                p = os.path.join(r, e["file"])
                try:
                    data = open(p, "rb").read()
                    if hashlib.sha256(data).hexdigest() != e["file_sha256"]: integrity.append(f"{p}: stored hash mismatch")
                    raw = gzip.decompress(data)
                    if hashlib.sha256(raw).hexdigest() != e["raw_sha256"]: integrity.append(f"{p}: raw hash mismatch")
                    json.loads(raw)
                except Exception as ex:
                    integrity.append(f"{p}: {type(ex).__name__}")
            best = "COMPLETE" if m["n_failed"] == 0 else ("PARTIAL" if best != "COMPLETE" else best)
        status[ds] = {"status": best, "runs": [os.path.basename(r) for r in runs]}
        d += dt.timedelta(days=1)
reg = os.path.join(root, "registers", "gaps.jsonl"); os.makedirs(os.path.dirname(reg), exist_ok=True)
known = set()
if os.path.exists(reg):
    for line in open(reg):
        g = json.loads(line); known.add((g["date"], g["status"]))
with open(reg, "a") as f:
    for ds, s in status.items():
        if ds >= today.isoformat(): continue                         # today may still be running
        if s["status"] != "COMPLETE" and (ds, s["status"]) not in known:
            f.write(json.dumps({"date": ds, "status": s["status"], "detected_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
                                "note": "recorded as missing/partial; never backfilled"}) + "\n")
last7 = {ds: s["status"] for ds, s in status.items() if dt.date.fromisoformat(ds) >= today - dt.timedelta(days=7)}
out = {"checked_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "first_day": days[0] if days else None,
       "yesterday": yday.isoformat(),
       "yesterday_status": ("NOT_STARTED" if not days or days[0] > yday.isoformat() else status.get(yday.isoformat(), {}).get("status", "MISSING")),
       "last_7_days": last7, "n_days": len(status), "n_complete": sum(s["status"] == "COMPLETE" for s in status.values()),
       "integrity_errors": integrity[:100], "n_integrity_errors": len(integrity)}
json.dump(out, open(os.path.join(root, "check_status.json"), "w"), indent=1)
if today.weekday() == 0:
    os.makedirs(os.path.join(root, "reports"), exist_ok=True)
    json.dump(out, open(os.path.join(root, "reports", f"weekly_gap_{today.isoformat()}.json"), "w"), indent=1)
print(json.dumps({k: out[k] for k in ("yesterday", "yesterday_status", "n_days", "n_complete", "n_integrity_errors")}))
sys.exit(0 if out["yesterday_status"] in ("COMPLETE", "NOT_STARTED") and not integrity else 1)
