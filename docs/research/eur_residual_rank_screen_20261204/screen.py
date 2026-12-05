"""Evaluate one frozen EUR ranking comparison using only the local F2 archive."""

from __future__ import annotations

import argparse
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import fmean


ASSETS = tuple("ADA ATOM AVAX BTC DOGE DOT ETH FIL LINK LTC SOL UNI".split())
PERIODS = (("2022-23", "2022-01-01", "2023-12-31"), ("2024-26", "2024-01-01", "2026-12-01"))
FEES = (0.005, 0.009)
SLIPPAGE = 0.0025
NOTIONAL = 1_000
EPOCH = date(1970, 1, 1).toordinal()
ARCHIVE_PIN = "105b6fed105290bfda0e77963732e49e4875c7ef9758350e6c7d7d937d29fb42"


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def ordinal(value: str) -> int:
    return date.fromisoformat(value).toordinal()


def add_bar(series: dict, row: list) -> None:
    if not isinstance(row, list) or not row or type(row[0]) is not int or row[0] % 86400:
        raise ValueError("Bar has no usable UTC date")
    day = EPOCH + row[0] // 86400
    if day in series or len(row) != 6:
        series[day] = None
        return
    if not all(type(v) in (int, float) for v in row[1:]):
        series[day] = None
        return
    try:
        low, high, op, close, volume = map(float, row[1:])
    except OverflowError:
        series[day] = None
        return
    valid = (all(math.isfinite(v) for v in (low, high, op, close, volume))
             and 0 < low <= min(op, close) <= max(op, close) <= high and volume >= 0)
    series[day] = (op, close, volume) if valid else None


def load(archive: Path) -> dict:
    manifest = (archive / "SHA256SUMS").read_bytes()
    if digest(manifest) != ARCHIVE_PIN or (archive / "raw").is_symlink():
        raise ValueError("Archive identity changed")
    pins = {name.removeprefix("./"): sha for sha, name in
            (line.split() for line in manifest.decode().splitlines())}
    receipts = (archive / "requests.jsonl").read_bytes()
    if digest(receipts) != pins["requests.jsonl"]:
        raise ValueError("Request log identity changed")
    bars = {asset: {} for asset in ASSETS}
    pages = {asset: 0 for asset in ASSETS}
    seen = set()
    for row in map(json.loads, receipts.splitlines()):
        product = row["product"]
        if product not in {f"{asset}-EUR" for asset in ASSETS}:
            continue
        asset = product.removesuffix("-EUR")
        name = row["file"]
        if name in seen or not re.fullmatch(rf"raw/\d+_{product}_\d{{4}}-\d{{2}}-\d{{2}}\.json", name):
            raise ValueError("Invalid or duplicate page path")
        seen.add(name)
        path = archive / name
        if path.is_symlink() or row["http_status"] != 200:
            raise ValueError(f"Invalid page source: {name}")
        blob = path.read_bytes()
        if digest(blob) != pins[name] or row["sha256"] != pins[name]:
            raise ValueError(f"Page hash mismatch: {name}")
        pages[asset] += 1
        for candle in json.loads(blob):
            add_bar(bars[asset], candle)
    if set(pages.values()) != {15}:
        raise ValueError(f"Unexpected archived page coverage: {pages}")
    return bars


def ranks(bars: dict, decision: int) -> dict:
    returns = {
        asset: [math.log(bars[asset][d][1]) - math.log(bars[asset][d - 1][1])
                for d in range(decision - 57, decision + 1)]
        for asset in ASSETS
    }
    total = list(map(math.fsum, zip(*returns.values())))
    raw, residual = {}, {}
    for asset, y in returns.items():
        x = [(t - v) / (len(ASSETS) - 1) for t, v in zip(total, y)]
        mx, my = fmean(x[:30]), fmean(y[:30])
        denominator = math.fsum((v - mx) ** 2 for v in x[:30])
        if denominator <= 0:
            raise ValueError(f"Undefined market exposure: {asset}")
        beta = math.fsum((a - mx) * (b - my) for a, b in zip(x[:30], y[:30])) / denominator
        raw[asset] = math.fsum(y[30:])
        residual[asset] = math.fsum(b - beta * a for a, b in zip(x[30:], y[30:]))
    return {arm: sorted(scores, key=lambda asset: (-scores[asset], asset))[:3]
            for arm, scores in (("raw", raw), ("residual", residual))}


def net(entry: float, exit_: float, fee: float) -> float:
    ratio = exit_ / entry
    factor = (1 - SLIPPAGE) * (1 - fee) / ((1 + SLIPPAGE) * (1 + fee))
    result = NOTIONAL * (ratio * factor - 1)
    if ratio <= 0 or not math.isfinite(result):
        raise ValueError("Non-finite modeled proceeds")
    return result


def week(bars: dict, decision: int) -> dict:
    entry, exit_ = decision + 1, decision + 8
    record = {k: date.fromordinal(v).isoformat() for k, v in
              (("decision", decision), ("entry", entry), ("exit", exit_))}
    required = (*range(decision - 58, decision + 1), entry, exit_)
    missing, invalid = [], []
    for asset in ASSETS:
        series = bars.get(asset, {})
        for d in required:
            info = (asset, date.fromordinal(d).isoformat())
            if d in series and series[d] is None:
                invalid.append(info)
            elif d not in series or series[d][2] <= 0:
                missing.append(info)
    if missing or invalid:
        return {**record, "missing_or_untraded": missing, "invalid_bars": invalid}
    try:
        picked = ranks(bars, decision)
    except ValueError as err:
        return {**record, "ranking_error": str(err)}
    try:
        by_fee = {
            str(fee): {arm: {asset: net(bars[asset][entry][0], bars[asset][exit_][0], fee)
                            for asset in selected} for arm, selected in picked.items()}
            for fee in FEES}
    except (ValueError, OverflowError, ZeroDivisionError) as err:
        return {**record, "valuation_error": str(err)}
    record.update({"picks": picked, "net_by_fee": by_fee})
    record["summary"] = {str(fee): summarize([record], fee) for fee in FEES}
    return record


def summarize(weeks: list, fee: float) -> dict:
    out = {}
    for arm in ("raw", "residual"):
        observations = [(asset, pnl) for w in weeks if "net_by_fee" in w
                        for asset, pnl in w["net_by_fee"][str(fee)][arm].items()]
        by_asset = {asset: [pnl for a, pnl in observations if a == asset] for asset in ASSETS}
        values = [pnl for _, pnl in observations]
        out[arm] = {"count": len(values), "mean": fmean(values) if values else None,
                    "positive_fraction": fmean(v > 0 for v in values) if values else None,
                    "worst": min(values) if values else None,
                    "by_asset": {a: {"count": len(v), "mean": fmean(v) if v else None}
                                 for a, v in by_asset.items()}}
    raw, residual = out["raw"]["mean"], out["residual"]["mean"]
    out["residual_minus_raw"] = residual - raw if raw is not None else None
    return out


def evaluate(bars: dict) -> dict:
    periods = {}
    for tag, start, end in PERIODS:
        weeks = [week(bars, d) for d in range(ordinal(start), ordinal(end) - 7)
                 if date.fromordinal(d).weekday() == 6]
        periods[tag] = {"weeks": weeks, "complete_weeks": sum("picks" in w for w in weeks),
                        "summary": {str(fee): summarize(weeks, fee) for fee in FEES}}
    complete = all(p["weeks"] and p["complete_weeks"] == len(p["weeks"]) for p in periods.values())
    advances = complete and all(p["summary"]["0.005"]["residual"]["mean"] > 0 and
                                p["summary"]["0.005"]["residual_minus_raw"] > 0
                                for p in periods.values())
    return {"disposition": ("FRESH_TEST_CANDIDATE" if advances else
                            "DO_NOT_ADVANCE" if complete else "INCOMPLETE"),
            "periods": periods}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if args.out.exists() or args.out.is_symlink():
        raise FileExistsError(args.out)
    result = evaluate(load(args.archive))
    result["archive_manifest_sha256"] = ARCHIVE_PIN
    result["script_sha256"] = digest(Path(__file__).read_bytes())
    result["protocol_sha256"] = digest(Path(__file__).with_name("PREREGISTRATION.md").read_bytes())
    encoded = json.dumps(result, allow_nan=False, indent=2) + "\n"
    with args.out.open("x", encoding="utf-8") as out:
        out.write(encoded)


if __name__ == "__main__":
    main()
