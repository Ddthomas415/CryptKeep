"""Single frozen, offline, descriptive Coinbase EUR breadth screen."""

from argparse import ArgumentParser
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median

DAY = timedelta(days=1)
FIRST = date(2022, 1, 3)
LAST = date(2026, 11, 23)
SPLIT = date(2024, 1, 1)
CAPITAL = 1000.0
ADVERSE = 0.0025
FEES = {"base": 0.005, "stress": 0.009}
MANIFEST = "105b6fed105290bfda0e77963732e49e4875c7ef9758350e6c7d7d937d29fb42"


def parse_row(row):
    # Coinbase Exchange raw order is not the research OHLCV order.
    t, low, high, op, close, volume = row
    if (type(t) is not int or t % 86400 or any(
        type(x) not in (int, float) or not math.isfinite(x)
        for x in (low, high, op, close, volume)
    ) or not 0 < low <= min(op, close) <= max(op, close) <= high or volume < 0):
        raise ValueError("invalid candle")
    return datetime.fromtimestamp(t, timezone.utc).date(), (op, close, volume)


def archive(root):
    manifest = (root / "SHA256SUMS").read_bytes()
    if sha256(manifest).hexdigest() != MANIFEST:
        raise ValueError("archive manifest differs from the frozen manifest")
    files = {}
    for line in manifest.decode().splitlines():
        digest, name = line.split()
        name = name.removeprefix("./")
        path = (root / name).resolve()
        if not path.is_relative_to(root) or name in files:
            raise ValueError("unexpected archive path")
        body = path.read_bytes()
        if sha256(body).hexdigest() != digest:
            raise ValueError(f"archive hash mismatch: {name}")
        files[name] = body
    data = json.loads(files["results.json"])
    bases = tuple(data["mandate_bases"])
    products = data["products"]
    books = {product: {} for product in products}
    if (len(bases) != 25 or len(set(bases)) != 25 or len(books) != 14
            or set(books) - {base + "-EUR" for base in bases} or data["quote"] != "EUR"):
        raise ValueError("archive universe mismatch")
    requests = [json.loads(line) for line in files["requests.jsonl"].splitlines()]
    paths = {r["file"] for r in requests}
    if (len(files) != 215 or len(requests) != 211 or len(paths) != len(requests)
            or paths != {name for name in files if name.startswith("raw/")}):
        raise ValueError("archive request coverage mismatch")
    for n, rec in enumerate(requests, start=1):
        product = rec["product"]
        raw = files[rec["file"]]
        if (rec["n"] != n or rec["http_status"] != 200 or len(raw) != rec["bytes"]
                or sha256(raw).hexdigest() != rec["sha256"]):
            raise ValueError("request evidence mismatch")
        if n == 1:
            if product is not None or rec["window"] is not None:
                raise ValueError("expected one initial catalogue request")
            continue
        start, end = map(date.fromisoformat, rec["window"])
        page = json.loads(raw)
        if type(page) is not list:
            raise ValueError("invalid candle page")
        book = books[product]
        for row in page:
            day, candle = parse_row(row)
            if not start <= day <= end or day in book:
                raise ValueError(f"duplicate or out-of-window candle: {product} {day}")
            book[day] = candle
    if any(products[p]["error"] or len(books[p]) != products[p]["days"] for p in books):
        raise ValueError("archive product results do not reconcile")
    return bases, books


def signal_cash_rule(bases, books, saturday):
    """Inputs end on Saturday, whose UTC close is Sunday 00:00."""
    reasons, scores = {}, {}
    for base in bases:
        product = base + "-EUR"
        book = books.get(product)
        hist = [book.get(saturday - offset * DAY) for offset in range(28, -1, -1)] if book is not None else []
        if book is None:
            reasons[base] = "NO_ARCHIVED_EUR_PRODUCT"
        elif None in hist:
            reasons[base] = "MISSING_HISTORY"
        elif any(c[2] <= 0 for c in hist):
            reasons[base] = "ZERO_VOLUME_HISTORY"
        elif median(c[1] * c[2] for c in hist[1:]) < 100000:
            reasons[base] = "BELOW_TURNOVER_FLOOR"
        else:
            reasons[base] = "ELIGIBLE"
            scores[product] = hist[-1][1] / hist[0][1] - 1
    positive = sorted((p for p in scores if scores[p] > 0), key=lambda p: (-scores[p], p))
    chosen = positive[0] if len(scores) >= 5 and positive else None
    return reasons, scores, positive, chosen, bool(chosen and 2 * len(positive) > len(scores))


def model_cash(entry, exit_price, fee, adverse):
    # Buy fee is inside the cash budget; the sell fee uses the adjusted sell price.
    buy_value = CAPITAL / (1 + fee)
    quantity = buy_value / (entry * (1 + adverse))
    sell_value = quantity * exit_price * (1 - adverse)
    ending_cash = sell_value * (1 - fee)
    return {
        "pnl_eur": ending_cash - CAPITAL,
        "fee_eur": fee * (buy_value + sell_value),
        "adverse_eur": quantity * adverse * (entry + exit_price),
        "turnover_eur": buy_value + sell_value,
    }


def episode(bases, books, monday):
    saturday = monday - 2 * DAY
    exit_day = monday + 7 * DAY
    reasons, scores, positive, chosen, take = signal_cash_rule(bases, books, saturday)
    row = {
        "entry_day": monday.isoformat(), "signal_last_candle": saturday.isoformat(),
        "exit_day": exit_day.isoformat(), "eligibility": reasons, "eligible_returns": scores,
        "positive_count": len(positive), "selected": chosen, "filter_takes": take,
    }
    if not chosen:
        row["status"] = "CASH_NO_SIGNAL"
        return row
    entry = books[chosen].get(monday)
    if entry is None:
        row["status"] = "ENTRY_UNKNOWN"
        return row
    if entry[2] == 0:
        row["status"] = "CASH_NO_TRADE_AT_ENTRY"
        return row
    row["entry_raw_open"] = entry[0]
    exit_candle = books[chosen].get(exit_day)
    if exit_candle is None or exit_candle[2] == 0:
        row["status"] = "EXIT_UNKNOWN"
        return row
    row.update(
        status="TRADE_RESOLVED", exit_raw_open=exit_candle[0],
        scenarios={
            "gross_reference": model_cash(entry[0], exit_candle[0], 0, 0),
            **{k: model_cash(entry[0], exit_candle[0], v, ADVERSE) for k, v in FEES.items()},
        },
    )
    return row


def summary(rows):
    counts = Counter(row["status"] for row in rows)
    kept = [r for r in rows if r["status"] == "TRADE_RESOLVED" and r["filter_takes"]]
    skipped = [r for r in rows if r["status"] == "TRADE_RESOLVED" and not r["filter_takes"]]
    scenarios = {}
    for key in ("gross_reference", *FEES):
        fields = ("pnl_eur", "fee_eur", "adverse_eur", "turnover_eur")
        sums = lambda data: {f: math.fsum(r["scenarios"][key][f] for r in data) for f in fields}
        filtered, comparator = sums(kept), sums(kept + skipped)
        scenarios[key] = {
            "filtered_known_sum": filtered, "comparator_known_sum": comparator,
            "paired_known_delta_eur": -sums(skipped)["pnl_eur"],
        }
    stress = scenarios["stress"]
    insufficient = counts["ENTRY_UNKNOWN"] or counts["EXIT_UNKNOWN"] or len(kept) < 20 or len(skipped) < 10
    return {
        "weeks": len(rows), "status_counts": dict(counts), "kept_completed": len(kept),
        "skipped_measurable": len(skipped), "scenarios": scenarios,
        "gate": "INCOMPLETE" if insufficient else (
            "MEETS_DESCRIPTIVE_ADVANCEMENT_RULE"
            if stress["filtered_known_sum"]["pnl_eur"] > 0 and stress["paired_known_delta_eur"] > 0
            else "DO_NOT_ADVANCE"
        ),
    }


def run(bases, books):
    rows = [episode(bases, books, FIRST + i * 7 * DAY) for i in range((LAST - FIRST).days // 7 + 1)]
    eras = {"2022-2023": [], "2024-2026": []}
    for row in rows:
        eras["2022-2023" if date.fromisoformat(row["entry_day"]) < SPLIT else "2024-2026"].append(row)
    periods = {key: summary(part) for key, part in eras.items()}
    gates = {p["gate"] for p in periods.values()}
    return {
        "status": "INCOMPLETE" if "INCOMPLETE" in gates else (
            "DO_NOT_ADVANCE" if "DO_NOT_ADVANCE" in gates else "MEETS_DESCRIPTIVE_ADVANCEMENT_RULE"
        ),
        "classification": "STANDALONE; descriptive; modeled fills; no untouched holdout",
        "trial": "one hypothesis: majority-positive breadth gate versus identical weekly momentum without gate",
        "manifest_sha256": MANIFEST, "initial_eur_per_independent_week": CAPITAL,
        "fees_per_side": FEES, "adverse_rate_per_side": ADVERSE,
        "operating_costs_eur": None, "operating_cost_note": "Unverified; not in modeled trading P&L.",
        "periods": periods,
        "coverage": {b: dict(Counter(row["eligibility"][b] for row in rows)) for b in bases},
        "weeks": rows,
    }


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("archive", type=Path)
    ap.add_argument("output", type=Path)
    ap.add_argument("--expected-code-sha", required=True)
    args = ap.parse_args()
    if not args.output.resolve().is_relative_to(Path(__file__).resolve().parent):
        ap.error("output must stay in the standalone run directory")
    script_hash = sha256(Path(__file__).read_bytes()).hexdigest()
    if script_hash != args.expected_code_sha or args.output.exists():
        ap.error("reviewed script hash mismatch or output already exists")
    result = run(*archive(args.archive.resolve()))
    result["runner_sha256"] = script_hash
    with args.output.open("x") as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main()
