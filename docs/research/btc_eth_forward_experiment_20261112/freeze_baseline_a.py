"""Assemble and reconcile a pre-execution A baseline from captured tracker records.
Read-only inputs; --json creates a new artifact, never freezes or replaces one.
"""
import argparse
import datetime as dt
from decimal import Decimal
import importlib.util
from pathlib import Path
import sys

# Load the reviewed sibling source directly, not an ambient module or bytecode cache.
_path = Path(__file__).with_name("classify_weeks.py")
_spec = importlib.util.spec_from_file_location("_tracker_support_validation", _path)
support = importlib.util.module_from_spec(_spec)
exec(compile(_path.read_bytes(), str(_path), "exec"), support.__dict__)

ACCOUNTS = support.ACCOUNTS

def source_view(row):
    common = ("ledger", "account", "recorded_utc", "recorded_lag_hours", "reconstructed")
    fields = common+{
        "marks": ("day", "nav_usd"),
        "decisions": ("decision_day", "target"),
        "executions": ("decision_day", "exec_day", "cash_after", "units_after", "cost_usd", "open_prices"),
    }[row["ledger"]]
    return {key:row[key] for key in fields if key in row}

def build(captured, a, now):
    sources = support.source_identities()
    rows = support.validate(captured, now)
    date = (a-support.DAY).date().isoformat()
    decisions = {(r["account"],r["decision_day"]):r for r in rows["decisions"]}
    marks = {r["account"]:r for r in rows["marks"] if r["day"] == date}
    absent = []
    # The rule's dated decision already archives the two closes used for A's mark.
    price_row = decisions.get(("rule", date))
    prices = {}
    if price_row is not None:
        try:
            prices = {s:support.number(price_row["inputs"][s]["close"]) for s in support.ASSETS}
            if any(p <= 0 for p in prices.values()): raise ValueError()
        except (KeyError, TypeError, ValueError):
            absent.append("dated_rule_close_prices")
            prices = {}
    else:
        absent.append("dated_rule_close_prices")
    for r in rows["executions"]:
        if (r["account"],r["decision_day"]) not in decisions:
            raise ValueError("execution_without_source_decision")
    executed = {(r["account"],r["decision_day"]) for r in rows["executions"]}
    for key, decision in decisions.items():
        if support.day(decision["decision_day"])+support.DAY < a.date() and key not in executed:
            absent.append(decision["account"]+".missing_execution_for_"+decision["decision_day"])
    hold = [r for r in rows["executions"] if r["account"] == "hold_btc" and support.day(r["exec_day"]) < a.date()]
    if len(hold) > 1:
        raise ValueError("fixed_BTC_control_reentered")
    accounts = {}
    for name in ACCOUNTS:
        mark = marks.get(name)
        candidates = [r for r in rows["executions"] if r["account"] == name and support.day(r["exec_day"]) < a.date()]
        previous = max(candidates, key=lambda r:r["exec_day"], default=None)
        target = decisions.get((name,date)) if name in support.REQUIRED else None
        wallet = None
        if name == "cash":
            if any(support.number(r["nav_usd"]) != 1000 for r in rows["marks"] if r["account"] == "cash"):
                raise ValueError("cash_control_not_constant")
            wallet = {"cash_after":1000,"units_after":{},"exec_day":None,
                "source":"frozen_cash_control_initialization_and_unchanged_marks",
                "source_sha256":sources["docs/research/paper_btc_eth_trend_v2_20261012/tracker.py"]}
        elif previous is not None:
            wallet = {**source_view(previous),"source_file_sha256":captured["files"]["executions.jsonl"]["sha256"]}
            if name == "hold_btc" and (support.number(wallet["units_after"].get("BTC",0)) <= 0 or support.number(wallet["units_after"].get("ETH",0))):
                raise ValueError("fixed_BTC_wallet_invalid")
        else:
            absent.append(name+".wallet_carried_into_A")
        if mark is None: absent.append(name+".mark_at_A")
        if name in support.REQUIRED and target is None: absent.append(name+".pending_targets_for_decision_day")
        if target is not None:
            weights = support.mapping(target["target"],weights=True)
            if name == "mix_25_25_50" and weights != {"BTC":Decimal(".25"),"ETH":Decimal(".25")}:
                raise ValueError("fixed_mix_targets_changed")
            if name == "rule_band10":
                primary = decisions.get(("rule",date))
                if primary is None or target["target"] != primary["target"]:
                    raise ValueError("band_target_not_primary_rule")
        residual = None
        if mark is not None and wallet is not None and prices:
            expected = support.number(wallet["cash_after"])+sum(
                (q*prices[s] for s,q in support.mapping(wallet["units_after"]).items()),Decimal(0))
            nav = support.number(mark["nav_usd"])
            residual = nav-expected
            # Producer stores cash/NAV to 6dp and units to 12dp, not a percentage tolerance.
            bound = Decimal(".000001")+sum((p*Decimal(".0000000000005") for p in prices.values()),Decimal(0))
            if not nav or abs(residual) > bound:
                absent.append(name+".valuation_not_reconciled")
        accounts[name] = {"mark_at_A":source_view(mark) if mark else None,"wallet_carried_into_A":wallet,
            "pending_targets_for_decision_day":[source_view(target)] if target else None,
            "valuation_residual_usd":float(residual) if residual is not None else None}
    return {"schema":"tracker-baseline-record-v2","baseline_A":a.isoformat(),"mark_day":date,
        "decision_day":date,"generated_utc":dt.datetime.now(support.UTC).isoformat(),"checked_as_of":now.isoformat(),
        "state_dir":captured["state_dir"],"ledger_files":captured["files"],"capture":captured["capture"],
        "source_identities":sources,"prices_at_A":{s:float(p) for s,p in prices.items()},
        "price_source":{"ledger":"decisions","account":"rule","decision_day":date,
            "sha256":captured["files"]["decisions.jsonl"]["sha256"] if captured["files"]["decisions.jsonl"] else None},
        "accounts":accounts,"absent":absent,"complete":not absent,"status":"COMPLETE" if not absent else "INCOMPLETE",
        "frozen":False,"qualification":"VALIDATED_LEDGER_BASELINE_NOT_STRATEGY_REPLAY_OR_SOURCE_AUTHENTICATION",
        "note":"Pre-A wallets exclude A-open executions even if already recorded. No account is reset. An exported record is not owner freeze/activation or verified actual fills."}

def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("state");parser.add_argument("baseline")
    parser.add_argument("--now",help="Explicit as-of time for reproducible diagnostics, not an observed collection time")
    parser.add_argument("--json")
    args = parser.parse_args(argv)
    a = support.baseline(args.baseline)
    now = support.utc(args.now) if args.now else dt.datetime.now(support.UTC)
    report = build(support.snapshot(args.state),a,now)
    support.write_report(report,args.json,args.state)
    print(support.json.dumps(report,indent=2,allow_nan=False))
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
