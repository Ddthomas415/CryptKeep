"""Read-only section-6 decision timing; not full study or profitability qualification."""
import argparse
import datetime as dt
from decimal import Decimal
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
import sys

UTC = dt.timezone.utc
DAY = dt.timedelta(days=1)
REQUIRED = ("rule", "rule_band10", "mix_25_25_50")
ACCOUNTS = REQUIRED + ("hold_btc", "cash")
ASSETS = {"BTC", "ETH"}
FILES = ("decisions.jsonl", "marks.jsonl", "executions.jsonl", "state.json")
SOURCE_PINS = {
    "docs/research/paper_btc_eth_trend_v2_20261012/tracker.py": "572118ad9e829e3df7f508814ee79697d273e3b988e571a33eef87ed9761e0e2",
    "scripts/research/corrected_research_math.py": "d07ae7171e2293cbe60d15ae9bc0973d3ef8bd31b9c7b99105f928c029e29047",
    "docs/research/btc_eth_forward_experiment_20261112/CRITERIA_DRAFT_V3_3.md": "8414bbcf00883f74e1cfa49c4c3161e4a742e19282b28235dc48a4a2ac1aaad6",
}

def utc(value):
    try:
        result = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        if result.tzinfo is None or result.utcoffset() is None:
            raise ValueError()
        return result.astimezone(UTC)
    except (TypeError, AttributeError, ValueError):
        raise ValueError("aware_timestamp_required") from None

def baseline(value):
    result = utc(value)
    if result.weekday() != 0 or result.time() != dt.time():
        raise ValueError("baseline_must_be_UTC_Monday_midnight")
    return result

def number(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("finite_nonnegative_JSON_number_required")
    return Decimal(str(value))

def mapping(value, *, weights=False):
    if not isinstance(value, dict) or set(value)-ASSETS:
        raise ValueError("explicit_asset_mapping_required")
    values = {s: number(v) for s,v in value.items()}
    if weights and sum(values.values(), Decimal(0)) > 1:
        raise ValueError("invalid_target_weights")
    return values

def day(value):
    try:
        result = dt.date.fromisoformat(value)
        if result.isoformat() != value:
            raise ValueError()
        return result
    except (TypeError, ValueError):
        raise ValueError("canonical_date_required") from None

def _pairs(items):
    result = {}
    for key,value in items:
        if key in result:
            raise ValueError("duplicate_JSON_key")
        result[key] = value
    return result

def _constant(value):
    raise ValueError("nonfinite_JSON_constant")

def decode(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_constant)

def signature(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("regular_snapshot_file_required")
    return (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)

def _read_once(path, expected):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(fd)
        actual = (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns)
        if actual != expected or info.st_size > 64*1024*1024:
            raise ValueError("snapshot_changed_or_oversized")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(64*1024*1024+1)
        if len(raw) != info.st_size:
            raise ValueError("snapshot_read_size_changed")
        return raw
    finally:
        os.close(fd)

def snapshot(state):
    """Cooperative tracker lock if present; otherwise stable immutable-copy capture."""
    state = Path(state).resolve(strict=True)
    if not state.is_dir():
        raise ValueError("snapshot_directory_required")
    lock, lock_sig = None, signature(state/".lock")
    try:
        if lock_sig is not None:
            lock = os.open(state/".lock", os.O_RDONLY | os.O_NOFOLLOW)
            if os.fstat(lock).st_ino != lock_sig[1] or os.fstat(lock).st_dev != lock_sig[0]:
                raise ValueError("tracker_lock_changed")
            try:
                fcntl.flock(lock, fcntl.LOCK_SH | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError("tracker_writer_active_no_snapshot") from None
        before = {name: signature(state/name) for name in FILES}
        raw = {name: _read_once(state/name, sig) for name,sig in before.items() if sig is not None}
        if before != {name: signature(state/name) for name in FILES}:
            raise ValueError("snapshot_changed_during_capture")
        current_lock = signature(state/".lock")
        if (lock_sig is None) != (current_lock is None) or (lock_sig is not None and current_lock[:2] != lock_sig[:2]):
            raise ValueError("tracker_lock_changed")
        files = {name: ({"sha256":hashlib.sha256(raw[name]).hexdigest(), "bytes":len(raw[name]),
            "mtime_utc":dt.datetime.fromtimestamp(sig[3]/1e9,UTC).isoformat()} if sig is not None else None)
            for name,sig in before.items()}
        rows = {name[:-6]: [decode(line) for line in raw.get(name,b"").splitlines() if line.strip()]
                for name in FILES if name.endswith(".jsonl")}
        if "state.json" in raw:
            decode(raw["state.json"])  # Derived, not used as wallet authority.
        return {"state_dir":str(state), "files":files, "rows":rows,
                "capture":"shared_tracker_lock" if lock is not None else "stable_copy_no_lock"}
    finally:
        if lock is not None:
            fcntl.flock(lock, fcntl.LOCK_UN)
            os.close(lock)

def record_time(row, date, now):
    end = dt.datetime.combine(date+DAY, dt.time(), UTC)
    received = utc(row.get("recorded_utc"))
    precision = re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.(\d{1,6}))?(?:Z|[+-]\d{2}:\d{2})", row["recorded_utc"])
    if precision is None:
        raise ValueError("recording_timestamp_precision_required")
    delta = received-end
    lag = (Decimal(delta.days*86400+delta.seconds)+Decimal(delta.microseconds)/1000000)/3600
    # The producer truncates ISO precision after rounding the float clock to microseconds.
    quantum = Decimal(10) ** -len(precision.group(1) or "")
    lower = lag-Decimal(".000001")/3600
    upper = lag+(quantum+Decimal(".000001"))/3600
    reported = number(row.get("recorded_lag_hours"))
    if upper < 0 or received > now or reported+Decimal(".005") < lower or reported-Decimal(".005") > upper:
        raise ValueError("contradictory_or_future_recording_time")
    if "reconstructed" in row:
        flag = row["reconstructed"]
        if type(flag) is not bool or (flag and upper <= 24) or (not flag and lower > 24):
            raise ValueError("contradictory_reconstruction_flag")
    return received, lag, lower, upper

def decision_lag(row, date, now):
    _, lag, lower, upper = record_time(row, date, now)
    if any(lower <= threshold <= upper for threshold in (24,48)):
        raise ValueError("ambiguous_deadline_timestamp_precision")
    return lag

def validate(captured, now):
    result = {}
    for kind, rows in captured["rows"].items():
        seen = set()
        for row in rows:
            if not isinstance(row,dict) or row.get("ledger") != kind or row.get("account") not in ACCOUNTS:
                raise ValueError("canonical_ledger_identity_required")
            key_field = "day" if kind == "marks" else "decision_day"
            date = day(row.get(key_field))
            key = (row["account"], row[key_field])
            if key in seen:
                raise ValueError("duplicate_ledger_identity")
            seen.add(key)
            event_date = date
            if kind != "marks" and date.weekday() != 6:
                raise ValueError("Sunday_decision_required")
            if kind == "decisions":
                if row["account"] == "cash":
                    raise ValueError("cash_has_no_decisions")
                mapping(row.get("target"), weights=True)
            elif kind == "executions":
                event_date = day(row.get("exec_day"))
                if event_date != date+DAY or row["account"] == "cash":
                    raise ValueError("execution_lineage_mismatch")
                number(row.get("cash_after")); mapping(row.get("units_after"))
                prices = mapping(row.get("open_prices"))
                if set(prices) != ASSETS or any(p <= 0 for p in prices.values()):
                    raise ValueError("execution_prices_required")
                number(row.get("cost_usd"))
                if row.get("observed_fill") is not False or row.get("execution_basis") != "modelled_next_open_from_public_daily_candle":
                    raise ValueError("model_execution_identity_required")
            else:
                number(row.get("nav_usd"))
            record_time(row, event_date, now)
        result[kind] = rows
    return result

def source_identities():
    root = Path(__file__).resolve().parents[3]
    current = {p: hashlib.sha256((root/p).read_bytes()).hexdigest() for p in SOURCE_PINS}
    if current != SOURCE_PINS:
        raise ValueError("frozen_source_identity_changed")
    return current

def write_report(report, output, state):
    """Exclusive new artifact, outside the input tree. Never replaces an existing name."""
    if output is None:
        return
    output = Path(output).absolute()
    parent = output.parent.resolve(strict=True)
    root = Path(state).resolve(strict=True)
    if parent == root or root in parent.parents:
        raise ValueError("output_inside_input_tree")
    body = (json.dumps(report, indent=2, allow_nan=False)+"\n").encode()
    expected = parent.stat()
    directory = os.open(parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        current = os.fstat(directory)
        if (current.st_dev,current.st_ino) != (expected.st_dev,expected.st_ino):
            raise ValueError("output_parent_changed")
        fd = os.open(output.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=directory)
        with os.fdopen(fd,"wb") as stream:
            stream.write(body); stream.flush(); os.fsync(stream.fileno())
    finally:
        os.close(directory)

def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state"); parser.add_argument("baseline")
    parser.add_argument("now", nargs="?"); parser.add_argument("--json")
    args = parser.parse_args(argv)
    a, now = baseline(args.baseline), utc(args.now) if args.now else dt.datetime.now(UTC)
    captured = snapshot(args.state)
    if captured["files"]["decisions.jsonl"] is None:
        raise ValueError("decisions_ledger_required")
    records = validate(captured, now)["decisions"]
    decisions = {(r["decision_day"],r["account"]):r for r in records}
    weeks = []
    counts = dict.fromkeys(("ON_TIME","RECONSTRUCTED","MISSING","PENDING","FUTURE"),0)
    for i in range(26):
        e = a+dt.timedelta(weeks=i)
        date = (e-DAY).date()
        rows = {n:decisions.get((date.isoformat(),n)) for n in REQUIRED}
        missing = [n for n,r in rows.items() if r is None]
        lag = max((decision_lag(r,date,now) for r in rows.values() if r is not None), default=None)
        if now < e: status = "FUTURE"
        elif not missing: status = "ON_TIME" if lag <= 24 else "RECONSTRUCTED" if lag <= 48 else "MISSING"
        else: status = "MISSING" if now >= e+dt.timedelta(hours=48) else "PENDING"
        counts[status] += 1
        weeks.append({"n":i+1,"decision_day":date.isoformat(),"execution_boundary":e.isoformat(),
            "deadline_48h":(e+dt.timedelta(hours=48)).isoformat(),"status":status,
            "worst_lag_hours":float(lag) if lag is not None else None,
            "missing_accounts":missing if status != "FUTURE" else None,
            "recorded_utc":{n:r.get("recorded_utc") if r else None for n,r in rows.items()} if status != "FUTURE" else None})
    verdict = "INVALID" if counts["MISSING"] or counts["RECONSTRUCTED"] > 3 else "OPEN" if counts["FUTURE"] or counts["PENDING"] else "VALID_DATA_QUALITY"
    report = {"schema":"tracker-decision-timeliness-v2","baseline_A":a.isoformat(),"checked_at":now.isoformat(),
        "state_dir":captured["state_dir"],"files":captured["files"],"capture":captured["capture"],"counts":counts,
        "first_window_data_quality":verdict,"weeks":weeks,"source_identities":source_identities(),
        "scope":"section6_decision_timeliness_only","overall_study_validity":None,
        "note":"Not baseline/marks/execution qualification, Q1/Q2 pass, actual scheduler or profitability proof."}
    write_report(report,args.json,args.state)
    print(json.dumps(report,indent=2,allow_nan=False))
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
