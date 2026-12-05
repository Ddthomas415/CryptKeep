"""One offline 14-day liquidity-group catch-up screen."""

from argparse import ArgumentParser
from collections import Counter
from datetime import date, timedelta
from fractions import Fraction
from hashlib import sha256
import json
import os
from pathlib import Path
from statistics import median
from types import ModuleType

HERE = Path("/private/tmp/cryptkeep-eur-catchup.ZB1J0YGg")
CALENDAR = Path("/private/tmp/cryptkeep-eur-calendar.Jl7iCrBc/calendar_screen.py")
CALENDAR_HASH = "1611f09068d446cc29f9856836e21f01ca36aff1abca754e98203361c7d9f389"
DAY = timedelta(days=1)
HOLD = 14 * DAY
FIRST, STOP, SPLIT = date(2022, 1, 3), date(2026, 11, 30), date(2024, 1, 1)
CASH = 1000
MIN_ELIGIBLE = 6
MIN_INVESTED_EVENTS = 10
TURNOVER_FLOOR = 100000
COSTS = {"gross": ("0", "0"), "base": ("0.005", "0.0025"), "stress": ("0.009", "0.0025")}
ARMS = ("laggards", "follower_basket")


def load_calendar():
    raw = CALENDAR.read_bytes()
    if sha256(raw).hexdigest() != CALENDAR_HASH:
        raise ValueError("reviewed source dependency hash mismatch")
    module = ModuleType("calendar_approved")
    exec(compile(raw, str(CALENDAR), "exec"), module.__dict__)
    return module


def leg(book, entry_day, budget):
    entry = book.get(entry_day)
    if entry is None:
        return {"status": "ENTRY_UNKNOWN"}
    if entry[2] == 0:
        return {"status": "CASH_NO_TRADE_AT_ENTRY"}
    final = book.get(entry_day + HOLD)
    if final is None or final[2] == 0:
        return {"status": "EXIT_UNKNOWN", "entry_open": str(entry[0])}
    pnl, turnover = {}, {}
    first, last = Fraction(entry[0]), Fraction(final[0])
    for name, (fee, slip) in COSTS.items():
        f, s = Fraction(fee), Fraction(slip)
        entry_value = budget / (1 + f)
        units = entry_value / (first * (1 + s))
        exit_value = units * last * (1 - s)
        pnl[name] = exit_value * (1 - f) - budget
        turnover[name] = entry_value + exit_value
    return {"status": "TRADE_RESOLVED", "entry_open": str(entry[0]), "exit_open": str(final[0]),
            "pnl_eur": pnl, "turnover_eur": turnover}


def eligibility_and_stats(bases, books, saturday):
    eligibility, stats = {}, {}
    for base in bases:
        book = books.get(base + "-EUR")
        if book is None:
            eligibility[base] = "NO_ARCHIVED_EUR_PRODUCT"
            continue
        candles = [book.get(saturday - i * DAY) for i in range(29)]
        if any(c is None for c in candles):
            eligibility[base] = "MISSING_HISTORY"
        elif any(c[2] <= 0 for c in candles):
            eligibility[base] = "ZERO_VOLUME_HISTORY"
        else:
            turnover = median(Fraction(c[1]) * Fraction(c[2]) for c in candles[:28])
            if turnover < TURNOVER_FLOOR:
                eligibility[base] = "BELOW_TURNOVER_FLOOR"
            else:
                eligibility[base] = "ELIGIBLE"
                stats[base] = {
                    "median_turnover_eur": turnover,
                    "return_7d": Fraction(candles[0][1]) / Fraction(candles[7][1]) - 1,
                }
    return eligibility, stats


def event(bases, books, monday):
    saturday = monday - 2 * DAY
    eligibility, stats = eligibility_and_stats(bases, books, saturday)
    eligible = list(stats)
    output = {"entry_day": monday.isoformat(), "exit_day": (monday + HOLD).isoformat(),
              "signal_through_candle": saturday.isoformat(), "eligibility": eligibility, "eligible_count": len(eligible)}
    if len(eligible) < MIN_ELIGIBLE:
        return dict(output, status="CASH_INSUFFICIENT_ELIGIBILITY")
    ranked = sorted(eligible, key=lambda base: (-stats[base]["median_turnover_eur"], base))
    leaders, followers = ranked[:len(ranked)//2], ranked[len(ranked)//2:]
    lead, follow = [sum(stats[b]["return_7d"] for b in group) / len(group) for group in (leaders, followers)]
    output.update(leaders=leaders, followers=followers, stats=stats, leader_return_7d=lead, follower_return_7d=follow)
    if not (lead > 0 and follow <= 0):
        return dict(output, status="CASH_NO_TRIGGER")
    picked = sorted(followers, key=lambda base: (stats[base]["return_7d"], base))[:2]
    sides = {}
    for arm, symbols in zip(ARMS, (picked, followers)):
        budget = Fraction(CASH, len(symbols))
        sides[arm] = {base: leg(books[base + "-EUR"], monday, budget) for base in symbols}
    items = [detail for side in sides.values() for detail in side.values()]
    status = "TRIGGER_UNRESOLVED" if any(item["status"].endswith("_UNKNOWN") for item in items) else "TRIGGER_VALUED"
    return dict(output, status=status, picked=picked, sides=sides)


def summarize(rows):
    counts = Counter(row["status"] for row in rows)
    pnl = {case: {arm: Fraction(0) for arm in ARMS} for case in COSTS}
    turnover = {case: {arm: Fraction(0) for arm in ARMS} for case in COSTS}
    stress_events = []
    invested = 0
    for row in rows:
        if row["status"] != "TRIGGER_VALUED":
            continue
        legs = {arm: [item for item in row["sides"][arm].values() if item["status"] == "TRADE_RESOLVED"] for arm in ARMS}
        invested += all(legs.values())
        for case in COSTS:
            for arm, items in legs.items():
                pnl[case][arm] += sum(item["pnl_eur"][case] for item in items)
                turnover[case][arm] += sum(item["turnover_eur"][case] for item in items)
        event_delta = (sum(x["pnl_eur"]["stress"] for x in legs[ARMS[0]])
                       - sum(x["pnl_eur"]["stress"] for x in legs[ARMS[1]]))
        stress_events.append((event_delta, row["entry_day"]))
    paired = {case: pnl[case][ARMS[0]] - pnl[case][ARMS[1]] for case in COSTS}
    best = max(stress_events, default=None)
    status = "INCOMPLETE" if counts["TRIGGER_UNRESOLVED"] or invested < MIN_INVESTED_EVENTS else (
        "MEETS_DESCRIPTIVE_RULE" if pnl["stress"][ARMS[0]] > 0 and paired["stress"] > 0 else "DO_NOT_ADVANCE")
    return {"period_status": status, "scheduled_windows": len(rows), "counts": dict(counts),
            "resolved_events_with_both_arms_invested": invested, "conditional_known_pnl_eur": pnl,
            "conditional_known_turnover_eur": turnover, "conditional_known_paired_delta_eur": paired,
            "largest_stress_advantage_event": best,
            "stress_delta_without_that_event_eur": paired["stress"] - best[0] if best is not None else None}


def evaluate(bases, books):
    rows = [event(bases, books, FIRST + i * HOLD) for i in range((STOP - FIRST) // HOLD)]
    periods = {name: summarize([r for r in rows if (date.fromisoformat(r["entry_day"]) < SPLIT) == early])
               for name, early in (("2022-2023", True), ("2024-2026", False))}
    gates = {p["period_status"] for p in periods.values()}
    return {
        "status": "INCOMPLETE" if "INCOMPLETE" in gates else (
            "DO_NOT_ADVANCE" if "DO_NOT_ADVANCE" in gates else "MEETS_DESCRIPTIVE_RULE"),
        "classification": "standalone descriptive history, modeled fills, no untouched holdout",
        "trial": "two lowest seven-day followers against the full equal-weight follower basket, conditional on same divergence event",
        "costs_fee_and_adverse_per_side": COSTS, "capital_per_independent_episode_eur": CASH,
        "min_invested_events_per_period": MIN_INVESTED_EVENTS, "operating_expenses_eur": None,
        "periods": periods, "coverage": {b: dict(Counter(r["eligibility"][b] for r in rows)) for b in bases},
        "episodes": rows,
    }


def to_display(value):
    if isinstance(value, Fraction):
        return float(value)
    raise TypeError(f"unsupported receipt value: {type(value).__name__}")


def run_once(scratch, archive, digest, calendar):
    helper = calendar.load_base()
    fd = os.open(scratch, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        out = os.open("result.json", os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600, dir_fd=fd)
    finally:
        os.close(fd)
    with os.fdopen(out, "w") as stream:
        try:
            inputs = helper.archive(archive)
        except (OSError, ValueError, TypeError, KeyError, OverflowError) as exc:
            result = {"status": "INVALID_ARCHIVE", "reason": f"{type(exc).__name__}: {exc}"}
        else:
            result = evaluate(*inputs)
        result.update(runner_sha256=digest, calendar_sha256=CALENDAR_HASH,
                      archive_manifest_sha256=helper.MANIFEST, archive_helper_sha256=calendar.BASE_HASH)
        json.dump(result, stream, indent=2, default=to_display, allow_nan=False)
        stream.write("\n")
    return result["status"]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--expected-code-sha", required=True)
    args = parser.parse_args()
    digest = sha256(Path(__file__).read_bytes()).hexdigest()
    if digest != args.expected_code_sha:
        parser.error("runner changed since review")
    print(run_once(HERE, args.archive.resolve(), digest, load_calendar()))


if __name__ == "__main__":
    main()
