"""Start-A baseline record for the frozen BTC+ETH forward test (criteria v3.3, section 2). Read-only.

Usage: python3 -I freeze_baseline_a.py <state dir> <baseline A, Monday 00:00Z> [--json out]

Section 2: "Freeze the A baseline's wallet, units, mark, pending November 15 targets and supporting ledger identities
when those records become available." This script assembles, per account, the latest execution's cash and units (the
wallet carried into A), the mark on the day before A (NAV at A's close of the prior candle), the pending decision rows
for the decision day before A (targets), and the SHA256/size/mtime of every ledger file. It reports what is present and
what is absent; it never fabricates a value. Nothing is written unless --json is given.
Claude (Cowork), 2026-11-15. Research tooling for docs/research/btc_eth_forward_experiment_20261112/.
"""
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

ACCOUNTS = ("rule", "rule_band10", "hold_btc", "mix_25_25_50", "cash")


def rows(path):
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    out_json = argv[argv.index("--json") + 1] if "--json" in argv else None
    state = Path(args[0])
    a = dt.datetime.fromisoformat(args[1].replace("Z", "+00:00"))
    if a.weekday() != 0 or a.time() != dt.time(0, 0):
        raise SystemExit("baseline A must be a Monday 00:00 UTC")
    mark_day = (a - dt.timedelta(days=1)).date().isoformat()       # Sunday close = A
    decision_day = mark_day
    files = {}
    for name in ("decisions.jsonl", "marks.jsonl", "executions.jsonl", "state.json"):
        p = state / name
        files[name] = ({"sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size,
                        "mtime_utc": dt.datetime.fromtimestamp(p.stat().st_mtime, dt.timezone.utc).isoformat()}
                       if p.exists() else None)
    marks = rows(state / "marks.jsonl")
    execs = rows(state / "executions.jsonl")
    decisions = rows(state / "decisions.jsonl")
    record = {"baseline_A": a.isoformat(), "mark_day": mark_day, "decision_day": decision_day,
              "generated_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "state_dir": str(state),
              "ledger_files": files, "accounts": {}, "absent": []}
    for acct in ACCOUNTS:
        mark = [m for m in marks if m.get("account") == acct and m.get("day") == mark_day]
        last_exec = [e for e in execs if e.get("account") == acct and e.get("exec_day", "") <= mark_day]
        last_exec = max(last_exec, key=lambda e: e["exec_day"]) if last_exec else None
        pend = [d for d in decisions if d.get("account") == acct and d.get("decision_day") == decision_day]
        entry = {
            "mark_at_A": ({"nav_usd": mark[-1].get("nav_usd"), "recorded_utc": mark[-1].get("recorded_utc"),
                           "recorded_lag_hours": mark[-1].get("recorded_lag_hours"),
                           "reconstructed": mark[-1].get("reconstructed")} if mark else None),
            "wallet_carried_into_A": ({"exec_day": last_exec["exec_day"], "cash_after": last_exec.get("cash_after"),
                                       "units_after": last_exec.get("units_after"),
                                       "reconstructed": last_exec.get("reconstructed")} if last_exec else None),
            "pending_targets_for_decision_day": ([{"target": d.get("target"), "recorded_utc": d.get("recorded_utc"),
                                                   "recorded_lag_hours": d.get("recorded_lag_hours"),
                                                   "reconstructed": d.get("reconstructed")} for d in pend] or None),
        }
        for k, v in entry.items():
            if v is None and not (acct in ("cash", "hold_btc") and k in ("pending_targets_for_decision_day", "wallet_carried_into_A")):
                record["absent"].append(f"{acct}.{k}")
        record["accounts"][acct] = entry
    record["complete"] = not record["absent"]
    record["note"] = ("A baseline is frozen only when complete is true and the recorded_utc values precede any later edit; "
                      "absent items are reported, never inferred. hold_btc keeps its original purchase (no weekly target); "
                      "cash has no wallet rows by design.")
    print(json.dumps({k: record[k] for k in ("baseline_A", "mark_day", "complete", "absent")}, indent=1))
    for acct, e in record["accounts"].items():
        print(acct, "mark", (e["mark_at_A"] or {}).get("nav_usd"), "| wallet", e["wallet_carried_into_A"] and e["wallet_carried_into_A"]["exec_day"],
              "| targets", e["pending_targets_for_decision_day"] and e["pending_targets_for_decision_day"][0]["target"])
    if out_json:
        Path(out_json).write_text(json.dumps(record, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
