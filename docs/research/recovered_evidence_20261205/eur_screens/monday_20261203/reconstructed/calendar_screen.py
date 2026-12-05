"""One offline Coinbase EUR calendar screen: Monday versus Wednesday."""

from argparse import ArgumentParser
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
from types import ModuleType, SimpleNamespace

BASE_PATH = Path("/private/tmp/cryptkeep-eur-breadth.6ZTqbnol/breadth_screen.py")
BASE_HASH = "08606dd42fb987b19142d3a83f01bd57c1ea836c3826df89711eb66a589b0c37"
RUN_DIR = Path("/private/tmp/cryptkeep-eur-calendar.Jl7iCrBc")
DAY = timedelta(days=1)
WEEK = 7 * DAY
FIRST, LAST, SPLIT = date(2022, 1, 3), date(2026, 11, 23), date(2024, 1, 1)
CAPITAL = 1000.0
FLOOR = 100000
SCENARIOS = {"gross": (0.0, 0.0), "base": (0.005, 0.0025), "stress": (0.009, 0.0025)}
ARMS = {"monday": timedelta(0), "wednesday": 2 * DAY}


def load_base():
    source = BASE_PATH.read_bytes()
    if sha256(source).hexdigest() != BASE_HASH:
        raise ValueError("pinned archive/cost helper differs from reviewed source")
    helper = ModuleType("reviewed_breadth_helper")
    exec(compile(source, str(BASE_PATH), "exec"), helper.__dict__)
    # Keep the manifest and provenance checks, but retain decimal prices for the strict gate.
    helper.json = SimpleNamespace(loads=lambda body: json.loads(body, parse_float=Decimal))
    helper.parse_row = parse_exact_candle
    return helper


def parse_exact_candle(row):
    ts, low, high, op, close, volume = row
    if (type(ts) is not int or ts % 86400 or any(type(v) not in (int, Decimal)
            or not Decimal(v).is_finite() for v in (low, high, op, close, volume))
            or not 0 < low <= min(op, close) <= max(op, close) <= high or volume < 0):
        raise ValueError("invalid candle")
    return datetime.fromtimestamp(ts, timezone.utc).date(), (op, close, volume)


def universe(bases, books, saturday):
    reasons = {}
    for base in bases:
        book = books.get(base + "-EUR")
        if book is None:
            reasons[base] = "NO_ARCHIVED_EUR_PRODUCT"
            continue
        candles = [book.get(saturday - i * DAY) for i in range(29)]
        if any(c is None for c in candles):
            reasons[base] = "MISSING_HISTORY"
        elif any(c[2] <= 0 for c in candles):
            reasons[base] = "ZERO_VOLUME_HISTORY"
        elif median(c[1] * c[2] for c in candles[:28]) < FLOOR:
            reasons[base] = "BELOW_TURNOVER_FLOOR"
        else:
            reasons[base] = "ELIGIBLE"
    return reasons


def trade(book, day, budget, model):
    incoming = book.get(day)
    if incoming is None:
        return {"status": "ENTRY_UNKNOWN"}
    if incoming[2] == 0:
        return {"status": "CASH_NO_TRADE_AT_ENTRY"}
    outgoing = book.get(day + DAY)
    if outgoing is None or outgoing[2] == 0:
        return {"status": "EXIT_UNKNOWN", "entry_open": str(incoming[0])}
    # Percentage costs make the reviewed EUR1,000 fill math linear in the allocation.
    economics = {
        s: {key: value * budget / CAPITAL for key, value in model(float(incoming[0]), float(outgoing[0]), *cost).items()}
        for s, cost in SCENARIOS.items()
    }
    return {"status": "TRADE_RESOLVED", "entry_open": str(incoming[0]), "exit_open": str(outgoing[0]), "economics": economics}


def episode(bases, books, day, model):
    saturday = day - 2 * DAY
    reasons = universe(bases, books, saturday)
    eligible = sorted(b for b, reason in reasons.items() if reason == "ELIGIBLE")
    allocate = CAPITAL / len(eligible) if len(eligible) >= 5 else 0
    trades = {
        base: {arm: trade(books[base + "-EUR"], day + offset, allocate, model) for arm, offset in ARMS.items()}
        for base in eligible if allocate
    }
    return {"week_monday": day.isoformat(), "eligibility_cutoff_candle": saturday.isoformat(),
            "eligibility": reasons, "allocated_per_asset_eur": allocate, "trades": trades}


def exact_stress_pnl(item, budget):
    if item["status"] != "TRADE_RESOLVED":
        return Fraction(0)
    fee, adverse = (Fraction(str(rate)) for rate in SCENARIOS["stress"])
    entry, exit_price = (Fraction(str(item[key])) for key in ("entry_open", "exit_open"))
    return budget * ((exit_price * (1 - adverse) * (1 - fee)) / (entry * (1 + adverse) * (1 + fee)) - 1)


def metrics(rows):
    days = []
    symbol_stress = {}
    counts = {arm: Counter() for arm in ARMS}
    fields = ("pnl_eur", "fee_eur", "adverse_eur", "turnover_eur")
    scenarios = {s: {arm: {field: 0.0 for field in fields} for arm in ARMS} for s in SCENARIOS}
    stress_exact = {arm: Fraction(0) for arm in ARMS}
    unknown, pairs, weeks_with_pairs = 0, 0, 0
    for row in rows:
        paired_on_day = 0
        stress_at_week = Fraction(0)
        budget = Fraction(int(CAPITAL), len(row["trades"])) if row["trades"] else Fraction(0)
        for base, sides in row["trades"].items():
            for arm, item in sides.items():
                counts[arm][item["status"]] += 1
            if any(item["status"].endswith("UNKNOWN") for item in sides.values()):
                unknown += 1
                continue
            pairs += 1
            paired_on_day += 1
            for s in SCENARIOS:
                for arm in ARMS:
                    for field in fields:
                        scenarios[s][arm][field] += sides[arm].get("economics", {}).get(s, {}).get(field, 0.0)
            exact = {arm: exact_stress_pnl(sides[arm], budget) for arm in ARMS}
            for arm in ARMS:
                stress_exact[arm] += exact[arm]
            sdelta = exact["monday"] - exact["wednesday"]
            symbol_stress[base] = symbol_stress.get(base, Fraction(0)) + sdelta
            stress_at_week += sdelta
        if paired_on_day:
            weeks_with_pairs += 1
            days.append((stress_at_week, row["week_monday"]))
    for values in scenarios.values():
        values["monday_minus_wednesday_eur"] = values["monday"]["pnl_eur"] - values["wednesday"]["pnl_eur"]
    for arm in ARMS:
        scenarios["stress"][arm]["pnl_eur"] = float(stress_exact[arm])
    delta = stress_exact["monday"] - stress_exact["wednesday"]
    scenarios["stress"]["monday_minus_wednesday_eur"] = float(delta)
    best_week = max(days, default=None)
    best_symbol = max(symbol_stress, key=lambda base: (symbol_stress[base], base), default=None)
    return {
        "weeks": len(rows), "weeks_with_pairs": weeks_with_pairs, "resolved_asset_pairs": pairs,
        "unresolved_asset_pairs": unknown, "by_arm_counts": {arm: dict(c) for arm, c in counts.items()},
        "paired_totals": scenarios, "paired_stress_delta_by_symbol_eur": {k: float(v) for k, v in symbol_stress.items()},
        "stress_max_week": (float(best_week[0]), best_week[1]) if best_week else None,
        "stress_delta_without_max_week_eur": float(delta - best_week[0]) if best_week else None,
        "stress_max_symbol": best_symbol,
        "stress_delta_without_max_symbol_eur": float(delta - symbol_stress[best_symbol]) if best_symbol else None,
        "gate": "INCOMPLETE" if unknown or not weeks_with_pairs else (
            "MEETS_DESCRIPTIVE_RULE" if stress_exact["monday"] > 0 and delta > 0 else "DO_NOT_ADVANCE"),
    }


def evaluate(bases, books, model):
    rows = [episode(bases, books, FIRST + i * WEEK, model) for i in range((LAST - FIRST).days // 7 + 1)]
    periods = {p: metrics([r for r in rows if (date.fromisoformat(r["week_monday"]) < SPLIT) == early])
               for p, early in (("2022-2023", True), ("2024-2026", False))}
    gates = {p["gate"] for p in periods.values()}
    return {
        "status": "INCOMPLETE" if "INCOMPLETE" in gates else (
            "DO_NOT_ADVANCE" if "DO_NOT_ADVANCE" in gates else "MEETS_DESCRIPTIVE_RULE"),
        "classification": "STANDALONE descriptive screen; no untouched holdout or executable fills",
        "trial": "Monday UTC open to Tuesday UTC open versus Wednesday to Thursday, same eligible EUR products",
        "capital_eur_per_independent_week": CAPITAL, "operating_costs_eur": None, "scenarios_fee_adverse": SCENARIOS,
        "periods": periods, "coverage": {b: dict(Counter(r["eligibility"][b] for r in rows)) for b in bases},
        "weeks": rows,
    }


def run_once(directory, archive_root, digest, helper):
    fd = os.open(directory, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        out = os.open("result.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
    finally:
        os.close(fd)
    with os.fdopen(out, "w") as stream:
        try:
            dataset = helper.archive(archive_root)
        except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
            result = {"status": "INVALID_ARCHIVE", "reason": f"{type(exc).__name__}: {exc}"}
        else:
            result = evaluate(*dataset, helper.model_cash)
        result.update(runner_sha256=digest, helper_sha256=BASE_HASH, archive_manifest_sha256=helper.MANIFEST)
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")
    return result["status"]


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=Path)
    ap.add_argument("--expected-code-sha", required=True)
    args = ap.parse_args()
    digest = sha256(Path(__file__).read_bytes()).hexdigest()
    if digest != args.expected_code_sha:
        ap.error("reviewed source mismatch")
    helper = load_base()
    print(run_once(RUN_DIR, args.archive.resolve(), digest, helper))


if __name__ == "__main__":
    main()
