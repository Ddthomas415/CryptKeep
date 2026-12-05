"""Review counterexamples on disposable invented ledgers, not a tracker run or a repair."""
import contextlib
import datetime as dt
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import socket
import sqlite3
import subprocess
import tempfile
import urllib.request

ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / "docs/research/btc_eth_forward_experiment_20261112"
REAL = ROOT / "docs/research/paper_btc_eth_trend_v2_20261012/state"
A = dt.datetime(2026, 11, 16, tzinfo=dt.timezone.utc)
UTC = dt.timezone.utc
REQUIRED = ("rule", "rule_band10", "mix_25_25_50")
ACCOUNTS = REQUIRED + ("hold_btc", "cash")


def forbidden(*args, **kwargs):
    raise AssertionError("review attempted external work")


def load(name):
    spec = importlib.util.spec_from_file_location("review_"+name, TOOLS/(name+".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def put_rows(directory, name, rows):
    (directory/(name+".jsonl")).write_text("".join(json.dumps(r)+"\n" for r in rows))


def decisions(lag=1, count=26):
    rows = []
    for i in range(count):
        boundary = A + dt.timedelta(weeks=i)
        for account in REQUIRED:
            rows.append({"ledger": "decisions", "account": account,
                "decision_day": (boundary-dt.timedelta(days=1)).date().isoformat(),
                "target": {}, "recorded_utc": (boundary+dt.timedelta(hours=lag)).isoformat(),
                "recorded_lag_hours": lag, "reconstructed": lag > 24})
    return rows


def invoke(module, argv, output):
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            module.main(argv)
        return {"return": "ok", "report": json.loads(output.read_text()) if output.exists() else None}
    except (Exception, SystemExit) as error:
        return {"return": "error", "type": type(error).__name__}


def main():
    checked = [REAL/n for n in ("decisions.jsonl", "marks.jsonl", "executions.jsonl", "state.json")]
    checked += [TOOLS/(n+".py") for n in ("classify_weeks", "freeze_baseline_a")]
    checked += [TOOLS/"CRITERIA_DRAFT_V3_3.md", ROOT/"docs/research/paper_btc_eth_trend_v2_20261012/tracker.py"]
    hashes = lambda: {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in checked}
    before = hashes()
    for name in ("socket", "create_connection", "getaddrinfo"):
        setattr(socket, name, forbidden)
    subprocess.Popen = forbidden
    sqlite3.connect = forbidden
    urllib.request.urlopen = forbidden
    classifier, baseline = load("classify_weeks"), load("freeze_baseline_a")
    results = []
    with tempfile.TemporaryDirectory(prefix="cryptkeep-support-review-") as tmp:
        directory, output = Path(tmp), Path(tmp)/"report.json"
        def classify(name, rows, now, expected, first=True):
            put_rows(directory, "decisions", rows)
            output.unlink(missing_ok=True)
            run = invoke(classifier, [str(directory), A.isoformat(), now.isoformat(), "--json", str(output)], output)
            value = (run["report"]["weeks"][0]["status"] if first else run["report"]["first_window_data_quality"]) if run["return"] == "ok" else "REJECTED"
            results.append({"case": name, "expected": expected, "actual": value, "conforms": value == expected})
        classify("T1_future", [], A-dt.timedelta(seconds=1), "FUTURE")
        classify("T1_pending", [], A+dt.timedelta(hours=24), "PENDING")
        classify("T1_missing_at_48h", [], A+dt.timedelta(hours=48), "MISSING")
        classify("T1_lag_24h", decisions(24, 1), A+dt.timedelta(hours=24), "ON_TIME")
        classify("T1_lag_48h", decisions(48, 1), A+dt.timedelta(hours=48), "RECONSTRUCTED")
        classify("T1_late_49h", decisions(49, 1), A+dt.timedelta(hours=50), "MISSING")
        final = A+dt.timedelta(weeks=26, days=1)
        for count in (3, 4):
            rows = decisions()
            for row in rows[:count*3]:
                boundary = dt.datetime.fromisoformat(row["recorded_utc"])-dt.timedelta(hours=1)
                row.update(recorded_lag_hours=40, recorded_utc=(boundary+dt.timedelta(hours=40)).isoformat())
            classify("T1_reconstructed_"+str(count), rows, final, "VALID_DATA_QUALITY" if count == 3 else "INVALID", False)
        rows = decisions(40, 1)
        for row in rows:
            row["recorded_lag_hours"] = 1
        classify("T2_reported_lag_disagrees_with_timestamp", rows, A+dt.timedelta(hours=41), "RECONSTRUCTED")
        rows = decisions()
        for row in rows:
            del row["recorded_utc"]
        classify("T2_missing_recording_identity", rows, final, "REJECTED", False)
        rows = decisions()
        rows.insert(0, {**rows[0], "recorded_utc": (A+dt.timedelta(hours=72)).isoformat(), "recorded_lag_hours": 72})
        classify("T2_duplicate_identity_last_wins", rows, final, "REJECTED", False)
        classify("T2_future_receipt_used_as_of_now", decisions(20, 1), A+dt.timedelta(hours=1), "REJECTED")
        rows = decisions(1, 1)
        rows[1]["recorded_lag_hours"] = float("nan")
        classify("T2_nonfinite_lag_rejected", rows, A+dt.timedelta(hours=1), "REJECTED")
        rows = decisions()
        for row in rows:
            row["ledger"] = "marks"
        classify("T2_wrong_ledger_identity_rejected", rows, final, "REJECTED", False)
        (directory/"decisions.jsonl").write_text("{torn fixture\n")
        output.unlink(missing_ok=True)
        torn = invoke(classifier, [str(directory), A.isoformat(), final.isoformat(), "--json", str(output)], output)
        results.append({"case": "T2_malformed_json_refused", "expected": "error", "actual": torn["return"], "conforms": torn["return"] == "error"})
        put_rows(directory, "decisions", [])
        output.unlink(missing_ok=True)
        cli = invoke(classifier, [str(directory), A.isoformat(), "--json", str(output)], output)
        results.append({"case": "T2_documented_json_without_now", "expected": "ok", "actual": cli["return"], "error": cli.get("type"), "conforms": cli["return"] == "ok"})

        mark_day = (A-dt.timedelta(days=1)).date().isoformat()
        def base_fixture():
            marks = [{"ledger": "marks", "account": n, "day": mark_day, "nav_usd": 1000,
                "recorded_utc": (A+dt.timedelta(hours=1)).isoformat(), "recorded_lag_hours": 1} for n in ACCOUNTS]
            executions = [{"ledger": "executions", "account": n, "exec_day": "2026-11-09",
                "cash_after": 1000, "units_after": {}, "recorded_utc": "2026-11-10T01:00:00Z"} for n in ACCOUNTS if n != "cash"]
            put_rows(directory, "decisions", decisions(1, 1))
            return marks, executions
        for case in ("valid_shape", "missing_hold_wallet", "null_financial_values", "contradictory_cash_nav"):
            marks, executions = base_fixture()
            if case == "missing_hold_wallet":
                executions = [r for r in executions if r["account"] != "hold_btc"]
            if case == "null_financial_values":
                for row in marks:
                    row["nav_usd"] = None
                for row in executions:
                    row.update(cash_after=None, units_after=None)
                put_rows(directory, "decisions", [{**r, "target": None} for r in decisions(1, 1)])
            if case == "contradictory_cash_nav":
                marks[0]["nav_usd"] = 2000
            put_rows(directory, "marks", marks)
            put_rows(directory, "executions", executions)
            output.unlink(missing_ok=True)
            run = invoke(baseline, [str(directory), A.isoformat(), "--json", str(output)], output)
            value = run["report"]["complete"] if run["return"] == "ok" else False
            expected = case == "valid_shape"
            results.append({"case": "T3_"+case, "expected": expected, "actual": value, "conforms": value == expected,
                            "scope": "field-presence control only, not financial acceptance" if case == "valid_shape" else "counterexample"})
        marks, executions = base_fixture()
        put_rows(directory, "marks", marks)
        put_rows(directory, "executions", executions)
        collision = directory/"decisions.jsonl"
        old = collision.read_bytes()
        invoke(baseline, [str(directory), A.isoformat(), "--json", str(collision)], collision)
        preserved = collision.read_bytes() == old
        results.append({"case": "T4_output_collision_preserves_primary", "expected": True, "actual": preserved, "conforms": preserved})

        put_rows(directory, "decisions", decisions())
        old = collision.read_bytes()
        invoke(classifier, [str(directory), A.isoformat(), final.isoformat(), "--json", str(collision)], collision)
        preserved = collision.read_bytes() == old
        results.append({"case": "T4_classifier_output_collision_preserves_primary", "expected": True, "actual": preserved, "conforms": preserved})

        marks, executions = base_fixture()
        put_rows(directory, "marks", marks)
        put_rows(directory, "executions", executions)
        output.unlink(missing_ok=True)
        offset = invoke(baseline, [str(directory), "2026-11-16T00:00:00-05:00", "--json", str(output)], output)
        rejected = offset["return"] == "error"
        results.append({"case": "T1_non_UTC_midnight_not_UTC_baseline", "expected": True, "actual": rejected, "conforms": rejected})

        for label, module, changed, replacement, argv in (
                ("classifier", classifier, "decisions", decisions(), [str(directory), A.isoformat(), final.isoformat()]),
                ("baseline", baseline, "marks", marks, [str(directory), A.isoformat()])):
            base_marks, base_executions = base_fixture()
            put_rows(directory, "marks", base_marks)
            put_rows(directory, "executions", base_executions)
            put_rows(directory, changed, [])
            output.unlink(missing_ok=True)
            original_read = Path.read_text
            injected = []
            def change_after_hash(path, *args, **kwargs):
                if path == directory/(changed+".jsonl") and not injected:
                    injected.append(True)
                    put_rows(directory, changed, replacement)
                return original_read(path, *args, **kwargs)
            Path.read_text = change_after_hash
            try:
                run = invoke(module, argv+["--json", str(output)], output)
            finally:
                Path.read_text = original_read
            body = run.get("report") or {}
            file_map = body.get("files", body.get("ledger_files", {}))
            actual_hash = hashlib.sha256((directory/(changed+".jsonl")).read_bytes()).hexdigest()
            bound = file_map.get(changed+".jsonl", {}).get("sha256") == actual_hash
            results.append({"case": "T4_"+label+"_hash_matches_parsed_bytes", "expected": True,
                "actual": bound, "conforms": bound, "injected_write_only_in_owned_fixture": bool(injected)})

        for name, module, argv in (("T5_saved_october_baseline", baseline, [str(REAL), "2026-10-26T00:00:00Z"]),
                ("T5_saved_october_timeliness", classifier, [str(REAL), "2026-10-19T00:00:00Z", "2026-11-15T12:34:45Z"])):
            output.unlink(missing_ok=True)
            run = invoke(module, argv+["--json", str(output)], output)
            if name.endswith("baseline"):
                actual = run["report"]["complete"] if run["return"] == "ok" else None
                expected = True
            else:
                actual = [(w["decision_day"], w["status"]) for w in run["report"]["weeks"][:4]] if run["return"] == "ok" else None
                expected = [("2026-10-18", "MISSING"), ("2026-10-25", "ON_TIME"), ("2026-11-01", "MISSING"), ("2026-11-08", "MISSING")]
            results.append({"case": name, "expected": expected, "actual": actual, "conforms": actual == expected})
    after = hashes()
    assert before == after, "review changed protected inputs"
    print(json.dumps({"scope": "independent_read_only_synthetic_review_not_fixes", "results": results,
        "conforming_cases": sum(r["conforms"] for r in results), "total_cases": len(results),
        "protected_inputs_unchanged": True, "before_after_sha256": before}, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
