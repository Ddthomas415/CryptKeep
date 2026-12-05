"""Weekly decision classification for the frozen BTC+ETH forward test (criteria v3.3, section 6). Read-only.

Usage: python3 -I classify_weeks.py <state dir> <baseline A, e.g. 2026-11-16T00:00:00Z> [<now, ISO UTC>] [--json out]

For each included decision day (Sundays from the day before A, i.e. A - 1 day, through the 26th decision), the
classification uses the worst recorded_lag_hours among the required accounts rule, rule_band10 and mix_25_25_50
(hold_btc is not required after its initial purchase). ON_TIME: lag <= 24 h; RECONSTRUCTED: 24 < lag <= 48 h;
MISSING: any required row absent, or lag > 48 h, or the row absent while now is past E + 48 h where E is the
Monday 00:00Z after the decision day. PENDING: decision day reached but E + 48 h not yet passed and no row yet.
FUTURE: decision day not yet reached. Section 6 rule: more than three RECONSTRUCTED or any MISSING in the first
26 decisions makes the window INVALID. The tool reports; it decides nothing and writes nothing unless --json is given.
Claude (Cowork), 2026-11-15. Research tooling for docs/research/btc_eth_forward_experiment_20261112/.
"""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

REQUIRED = ("rule", "rule_band10", "mix_25_25_50")
DAY = dt.timedelta(days=1)


def parse(ts):
    return dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    out_json = argv[argv.index("--json") + 1] if "--json" in argv else None
    state = Path(args[0])
    a = parse(args[1])
    now = parse(args[2]) if len(args) > 2 else dt.datetime.now(dt.timezone.utc)
    if a.weekday() != 0 or a.time() != dt.time(0, 0):
        raise SystemExit("baseline A must be a Monday 00:00 UTC")
    first_decision = (a - DAY).date()                      # the Sunday close before A
    decisions = {}
    files = {}
    for name in ("decisions.jsonl", "marks.jsonl", "executions.jsonl", "state.json"):
        p = state / name
        if p.exists():
            files[name] = {"sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size,
                           "mtime_utc": dt.datetime.fromtimestamp(p.stat().st_mtime, dt.timezone.utc).isoformat()}
    for line in (state / "decisions.jsonl").read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        decisions.setdefault(row["decision_day"], {})[row["account"]] = row
    weeks = []
    counts = {"ON_TIME": 0, "RECONSTRUCTED": 0, "MISSING": 0, "PENDING": 0, "FUTURE": 0}
    for i in range(26):
        day = first_decision + i * 7 * DAY
        e = dt.datetime.combine(day + DAY, dt.time(0, 0), dt.timezone.utc)   # Monday 00:00Z execution boundary
        deadline = e + dt.timedelta(hours=48)
        rows = decisions.get(day.isoformat(), {})
        present = {k: rows.get(k) for k in REQUIRED}
        if now < e:
            status, lag = "FUTURE", None
        elif all(present.values()):
            lag = max(float(present[k].get("recorded_lag_hours", float("inf"))) for k in REQUIRED)
            recorded = max((parse(present[k]["recorded_utc"]) for k in REQUIRED if present[k].get("recorded_utc")), default=None)
            if recorded is not None and recorded > deadline:
                status = "MISSING"          # appended after E + 48 h
            elif lag <= 24:
                status = "ON_TIME"
            elif lag <= 48:
                status = "RECONSTRUCTED"
            else:
                status = "MISSING"
        elif now >= deadline:
            status, lag = "MISSING", None
        else:
            status, lag = "PENDING", None
        counts[status] += 1
        weeks.append({"n": i + 1, "decision_day": day.isoformat(), "execution_boundary": e.isoformat(),
                      "deadline_48h": deadline.isoformat(), "status": status, "worst_lag_hours": lag,
                      "missing_accounts": [k for k in REQUIRED if not present[k]] if status != "FUTURE" else None,
                      "recorded_utc": {k: (present[k] or {}).get("recorded_utc") for k in REQUIRED} if status not in ("FUTURE",) else None})
    verdict = "INVALID" if counts["MISSING"] or counts["RECONSTRUCTED"] > 3 else ("OPEN" if counts["FUTURE"] or counts["PENDING"] else "VALID_DATA_QUALITY")
    report = {"baseline_A": a.isoformat(), "checked_at": now.isoformat(), "state_dir": str(state), "files": files,
              "counts": counts, "first_window_data_quality": verdict, "weeks": weeks,
              "note": "Section 6 classification only; says nothing about Q1/Q2 PASS or FAIL. hold_btc not required."}
    print(json.dumps({k: report[k] for k in ("baseline_A", "checked_at", "counts", "first_window_data_quality")}, indent=1))
    for w in weeks[:4]:
        print(w["n"], w["decision_day"], w["status"], w["worst_lag_hours"], w["missing_accounts"])
    if out_json:
        Path(out_json).write_text(json.dumps(report, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
