"""Run the fixed LOWVOL-1 comparison on the pinned offline F2 archive."""

from __future__ import annotations

import argparse
from datetime import date
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import runpy
from statistics import fmean, median, pstdev


ASSETS = tuple("ADA ATOM AVAX BTC DOGE DOT ETH FIL LINK LTC SOL UNI".split())
FEES = {"primary": 0.005, "stress": 0.009, "maker_fee_sensitivity": 0.0025}
SLIPPAGE = 0.0025
CAPITAL = 1000.0
BLOCKS = ("2022-23", "2024-26")
HERE = Path(__file__).resolve().parent
PROTOCOL_PIN = "1a7c1bdf592952a8cf3410128e97deb9b1a7607e0a5f704a372536ce7baaa796"
ARCHIVE_PIN = "105b6fed105290bfda0e77963732e49e4875c7ef9758350e6c7d7d937d29fb42"
LOADER_PIN = "d61d37e83dfb80e06e9076c8ce49346763cb419b7232262f8a1838c746d77e42"
LOADER = HERE.parent / "eur_residual_rank_screen_20261204" / "screen.py"


def digest(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def calendar():
    for year in range(2022, 2027):
        for month in range(3 if year == 2022 else 1, 11 if year == 2026 else 13):
            entry = date(year, month, 2).toordinal()
            exit_ = date(year + (month == 12), month % 12 + 1, 2).toordinal()
            yield entry - 2, entry, exit_, BLOCKS[int(year >= 2024)]


def required_bar_errors(bars, required):
    issues = []
    for asset in ASSETS:
        series = bars.get(asset, {})
        for day in required:
            if day not in series:
                reason = "missing"
            else:
                bar = series[day]
                if (bar is None or not all(map(math.isfinite, bar))
                        or min(bar[:2]) <= 0 or bar[2] < 0):
                    reason = "invalid"
                elif bar[2] == 0:
                    reason = "zero_volume"
                else:
                    continue
            issues.append({"asset": asset, "date": date.fromordinal(day).isoformat(), "reason": reason})
    return issues


def ranks(bars, decision):
    scores = {}
    proxies = {}
    for asset in ASSETS:
        series = bars[asset]
        days = range(decision - 89, decision + 1)
        scores[asset] = pstdev(math.log(series[d][1]) - math.log(series[d - 1][1]) for d in days)
        proxies[asset] = median(series[d][1] * series[d][2] for d in days)
    picks = sorted(scores, key=lambda asset: (scores[asset], asset))[:4]
    return picks, scores, proxies


def drawdown(marks):
    peak, worst = CAPITAL, 0.0
    for mark in marks:
        peak = max(peak, mark)
        worst = max(worst, (peak - mark) / peak)
    return worst


def centered_mean(values):
    values = list(values)
    anchor = values[0]
    return anchor + fmean(value - anchor for value in values)


def arm(bars, names, entry, exit_, fee, proxies):
    allocation = CAPITAL / len(names)
    buy = allocation / (1 + fee)
    entry_factor = (1 + fee) * (1 + SLIPPAGE)
    net_factor = (1 - fee) * (1 - SLIPPAGE) / entry_factor
    opens, legs = {}, {}
    for asset in names:
        op, ex = bars[asset][entry][0], bars[asset][exit_][0]
        qty = buy / (op * (1 + SLIPPAGE))
        sell = qty * ex * (1 - SLIPPAGE)
        gross = allocation * (ex / op - 1)
        net_rate = (ex / op) * net_factor - 1
        net = allocation * net_rate
        if not all(map(math.isfinite, (qty, sell, gross, net))) or qty <= 0 or sell <= 0:
            raise ValueError(f"Non-finite or nonpositive modeled quantity/proceeds: {asset}")
        opens[asset] = op
        proxy = proxies[asset]
        ratios = [buy / proxy, sell / proxy] if math.isfinite(proxy) and proxy > 0 else None
        if ratios is not None and not all(map(math.isfinite, ratios)):
            ratios = None
        legs[asset] = {"gross_eur": gross, "net_eur": net, "net_rate": net_rate, "bought_eur": buy,
                       "sold_eur": sell, "fee_eur": (buy + sell) * fee,
                       "buy_and_sell_vs_daily_turnover": ratios,
                       "above_daily_turnover_proxy": max(ratios) > 1 if ratios else None}
    totals = {key: math.fsum(leg[key] for leg in legs.values()) for key in
              ("gross_eur", "bought_eur", "sold_eur", "fee_eur")}
    totals["net_eur"] = CAPITAL * centered_mean(leg["net_rate"] for leg in legs.values())
    marks = [CAPITAL * centered_mean(bars[a][d][1] / opens[a] / entry_factor for a in names)
             for d in range(entry, exit_)]
    marks.append(CAPITAL + totals["net_eur"])
    if not all(map(math.isfinite, marks)) or min(marks) <= 0:
        raise ValueError("Non-finite or nonpositive modeled episode valuation")
    return {**totals, "cost_drag_eur": totals["gross_eur"] - totals["net_eur"],
            "round_trip_turnover": (totals["bought_eur"] + totals["sold_eur"]) / CAPITAL,
            "drawdown": drawdown(marks), "legs": legs}


def episode(bars, decision, entry, exit_, block):
    record = {"block": block, **{k: date.fromordinal(d).isoformat() for k, d in
                             (("decision", decision), ("entry", entry), ("exit", exit_))}}
    required = (*range(decision - 90, decision + 1), *range(entry, exit_ + 1))
    missing = required_bar_errors(bars, required)
    if missing:
        return {**record, "bar_errors": missing}
    picks, scores, proxies = ranks(bars, decision)
    try:
        scenarios = {name: {"selection": arm(bars, picks, entry, exit_, fee, proxies),
                            "control": arm(bars, ASSETS, entry, exit_, fee, proxies)}
                     for name, fee in FEES.items()}
        for pair in scenarios.values():
            pair["paired_net_eur"] = pair["selection"]["net_eur"] - pair["control"]["net_eur"]
    except (OverflowError, ValueError, ZeroDivisionError) as error:
        return {**record, "valuation_error": str(error)}
    return {**record, "picks": picks, "scores": scores,
            "daily_turnover_proxy_eur": {a: v if math.isfinite(v) and v > 0 else None
                                         for a, v in proxies.items()},
            "fees": scenarios}


def summarize(episodes, scenario):
    if not episodes or any("fees" not in e for e in episodes):
        return None
    pairs = [e["fees"][scenario] for e in episodes]
    out = {}
    for name in ("selection", "control"):
        rows = [pair[name] for pair in pairs]
        out[name] = {**{f"mean_{k}": fmean(row[k] for row in rows) for k in
                       ("gross_eur", "net_eur", "bought_eur", "sold_eur", "fee_eur",
                        "cost_drag_eur", "round_trip_turnover")},
                     "worst_net_eur": min(row["net_eur"] for row in rows),
                     "worst_drawdown": max(row["drawdown"] for row in rows),
                     "positive_fraction": fmean(row["net_eur"] > 0 for row in rows),
                     "by_asset": {asset: {
                         "count": sum(asset in row["legs"] for row in rows),
                         "sum_net_eur": math.fsum(row["legs"][asset]["net_eur"] for row in rows
                                                   if asset in row["legs"]),
                     } for asset in ASSETS}}
    differences = [pair["paired_net_eur"] for pair in pairs]
    return {**out, "mean_paired_net_eur": fmean(differences),
            "positive_paired_fraction": fmean(v > 0 for v in differences), "cash_net_eur": 0.0}


def verdict(summary):
    pooled = summary["pooled"]["primary"]
    if pooled is None or any(summary[tag]["primary"] is None for tag in BLOCKS):
        return {"disposition": "INCOMPLETE", "risk_reduction": None, "downside_disagreement": None}
    selection, control = pooled["selection"], pooled["control"]
    advances = (selection["mean_net_eur"] > 0 and pooled["mean_paired_net_eur"] > 0
                and all(summary[tag]["primary"]["mean_paired_net_eur"] > 0 for tag in BLOCKS))
    drawdown_delta = control["worst_drawdown"] - selection["worst_drawdown"]
    terminal_delta = selection["worst_net_eur"] - control["worst_net_eur"]
    return {"disposition": "FRESH_VALIDATION_CANDIDATE" if advances else "DO_NOT_ADVANCE",
            "risk_reduction": drawdown_delta > 0,
            "downside_disagreement": (drawdown_delta > 0 > terminal_delta
                                      or drawdown_delta < 0 < terminal_delta)}


def evaluate(bars):
    episodes = [episode(bars, *window) for window in calendar()]
    groups = {"pooled": episodes, **{tag: [e for e in episodes if e["block"] == tag] for tag in BLOCKS}}
    summary = {tag: {scenario: summarize(rows, scenario) for scenario in FEES}
               for tag, rows in groups.items()}
    return {**verdict(summary), "episode_count": len(episodes),
            "complete_episodes": sum("fees" in e for e in episodes), "summary": summary,
            "fee_per_side": FEES, "adverse_price_per_side": SLIPPAGE,
            "execution_capacity": "UNVERIFIED", "episodes": episodes}


def load_archive(archive):
    if digest(LOADER) != LOADER_PIN:
        raise ValueError("Pinned archive reader changed")
    if digest(archive / "SHA256SUMS") != ARCHIVE_PIN:
        raise ValueError("Pinned archive manifest changed")
    return runpy.run_path(str(LOADER))["load"](archive)


def run(archive, output):
    if digest(HERE / "DRAFT_PROTOCOL.md") != PROTOCOL_PIN:
        raise ValueError("Reviewed protocol changed")
    with output.open("x", encoding="utf-8") as stream:
        try:
            result = evaluate(load_archive(archive))
        except (KeyError, OSError, OverflowError, TypeError, ValueError) as error:
            result = {"disposition": "INCOMPLETE", "error": str(error)}
        result.update(protocol_sha256=PROTOCOL_PIN, archive_manifest_sha256=ARCHIVE_PIN,
                      archive_reader_sha256=LOADER_PIN, runner_sha256=digest(Path(__file__)))
        stream.write(json.dumps(result, allow_nan=False, separators=(",", ":")) + "\n")
        stream.flush()
        os.fsync(stream.fileno())
    return result["disposition"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(run(args.archive, args.out))
