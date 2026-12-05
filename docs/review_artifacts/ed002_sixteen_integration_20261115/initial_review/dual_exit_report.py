"""Sixteen-account descriptive reconciliation; never inference or acquisition."""
from fractions import Fraction as F
import math

from services.backtest import dual_exit_comparison as comparison
from services.backtest import descriptive_report as legacy
from services.backtest import shared_cash_research as ledger


def attribute_path(frames, trades, *, symbols, initial_marks):
    """Opening gaps use pre-batch units; open-to-close moves use post-batch units.

    Flat log moves describe opportunities, not cash earnings or predictions.
    Missing flat prices are counted, never forward-filled. Required held marks fail.
    """
    units = dict.fromkeys(symbols, F(0))
    previous = {s: ledger.number(p, positive=True) for s,p in initial_marks.items()}
    totals = {s: {"symbol": s, "gap_pnl_usd": F(0), "intrabar_pnl_usd": F(0), "costs_usd": F(0),
        "held_gap_log_return": 0., "flat_gap_log_return": 0.,
        "held_intrabar_log_return": 0., "flat_intrabar_log_return": 0.,
        "flat_rises_log_return": 0., "flat_falls_log_return": 0., "missing_flat_segments": 0} for s in symbols}
    by_time, exits, pending = {}, [], {}
    for trade in trades:
        by_time.setdefault(trade["ts_ms"], []).append(trade)
    for frame in frames:
        at = frame["ts_ms"]
        before = dict(units)
        for trade in by_time.pop(at, []):
            symbol, quantity = trade["symbol"], trade["qty"]
            price = trade.get("execution_price", trade["raw_price"])
            if trade["side"] == "buy":
                if not units[symbol] and symbol in pending:
                    interval = pending.pop(symbol)
                    interval.update(reentry_ms=at, reentry_price=price,
                        price_change_fraction=price/interval["exit_price"]-1, censored=False)
                units[symbol] += quantity
            else:
                units[symbol] -= quantity
                if not units[symbol]:
                    interval = {"symbol": symbol, "exit_ms": at, "exit_price": price,
                        "reentry_ms": None, "reentry_price": None, "price_change_fraction": None, "censored": True}
                    exits.append(interval)
                    pending[symbol] = interval
            if units[symbol] < 0:
                raise ledger.Incomplete("attribution_oversell")
            totals[symbol]["costs_usd"] += sum(trade[b] for b in legacy.BUCKETS)
        for symbol, row in totals.items():
            opening, closing = frame["open"].get(symbol), frame["close"].get(symbol)
            for kind, first, last, qty in (("gap", previous.get(symbol), opening, before[symbol]),
                    ("intrabar", opening, closing, units[symbol])):
                if first is None or last is None:
                    if qty:
                        raise ledger.Incomplete("missing_required_attribution_mark:" + symbol)
                    row["missing_flat_segments"] += 1
                    continue
                first, last = ledger.number(first, positive=True), ledger.number(last, positive=True)
                row[kind+"_pnl_usd"] += qty * (last-first)
                value = math.log(float(last)) - math.log(float(first))
                if not math.isfinite(value):
                    raise ledger.Incomplete("unsupported_attribution_numeric_range")
                row[("held_" if qty else "flat_")+kind+"_log_return"] += value
                if not qty:
                    row["flat_rises_log_return" if value > 0 else "flat_falls_log_return"] += value
            # An absent close breaks the next gap too; never carry a stale flat mark.
            if closing is None:
                previous.pop(symbol, None)
            else:
                previous[symbol] = ledger.number(closing, positive=True)
    if by_time:
        raise ledger.Incomplete("attribution_trade_outside_frames")
    for row in totals.values():
        row["net_pnl_usd"] = row["gap_pnl_usd"] + row["intrabar_pnl_usd"] - row["costs_usd"]
    return {"symbols": list(totals.values()), "exit_to_reentry": exits,
        "qualification": "HELD_FLAT_DESCRIPTIVE_NOT_CAUSAL_AVOIDANCE_OR_PROFIT"}


def build_dual_exit_report(cost_cases, *, symbols, monthly_overhead, valuation_marks=None):
    """Use existing settlement, period and contribution checks without changing seven-arm reporting."""
    if (not isinstance(symbols, (list, tuple)) or len(symbols) != 25 or len(set(symbols)) != 25
            or not isinstance(cost_cases, dict) or set(cost_cases) != set(legacy.COSTS)
            or any(not isinstance(cs, (list, tuple)) or not cs or any(not isinstance(c, dict) for c in cs)
                   for cs in cost_cases.values())
            or ledger.number(monthly_overhead) != 20):
        raise ValueError("explicit_25_symbols_both_cost_journals_and_adopted_overhead_required")
    symbols, marks = tuple(sorted(symbols)), valuation_marks or {}
    common = cost_cases["primary"][0].get("comparison_contract")
    cases = {}
    for label, fee in legacy.COSTS.items():
        chunks, arms = cost_cases[label], {}
        last = chunks[-1]
        diagnostics = {n: legacy._diagnostic(last.get("arms", {}).get(n, {}), symbols) for n in comparison.ARM_NAMES}
        try:
            legacy._require(isinstance(common, dict) and common.get("schema") == "ed002-dual-exit-sixteen-v1"
                and common.get("symbols") == symbols and common.get("event_policy") == comparison.EVENT_POLICY,
                "dual_comparison_contract_required")
            start, end = common["evaluation_start_ms"], common["evaluation_end_ms"]
            legacy._require(start % legacy.DAY == 0 and (end-start) % (2*legacy.DAY) == 0
                and end > start+legacy.HOUR and common["first_execution_ms"] == start+legacy.HOUR,
                "complete_day_half_anchors_required")
            legacy._require(common["btc_symbol"] != common["eth_symbol"]
                and {common["btc_symbol"], common["eth_symbol"]} <= set(symbols)
                and common["mix"] == ledger.weights({common["btc_symbol"]: F(1,4), common["eth_symbol"]: F(1,4)}, symbols),
                "adopted_fixed_unit_mix_required")
            legacy._require(all(c.get("comparison_contract") == common and set(c.get("arms", {})) == set(comparison.ARM_NAMES)
                for c in chunks), "all_sixteen_bound_arms_required")
            legacy._require(last.get("economic_result_usable") is True and last.get("period_complete") is True
                and last.get("status") == "COMPLETE", "source_comparison_incomplete")
            reference = cost_cases["primary"][-1]["arms"]["cash"]["state"]["history"]
            for name in comparison.ARM_NAMES:
                arm = last["arms"][name]
                state = arm["state"]
                if name in {"hold_btc", "declared_btc_eth_cash_mix"}:
                    validate_fixed_units(state, start+legacy.HOUR)
                legacy._require(state["history"] == reference
                    and state["profile"].get("execution_permission_policy") == comparison.EVENT_POLICY
                    and state["signal_bridge"]["binding"] == cost_cases["primary"][-1]["arms"][name]["state"]["signal_bridge"]["binding"],
                    "arm_cost_or_event_inputs_differ")
                checked = legacy._reconcile_arm(chunks, name, common, symbols, fee, marks)
                attribution = attribute_path(state["history"][1:], state["trades"], symbols=symbols,
                    initial_marks=ledger.marks_at(state["history"][0]["close"], marks, symbols, start+legacy.HOUR))
                legacy._require(sum(r["net_pnl_usd"] for r in attribution["symbols"]) == arm["net_profit"],
                    "gap_intrabar_cost_reconciliation_failed")
                for ps, attr in zip(checked["symbols"], attribution["symbols"]):
                    legacy._require(ps["symbol"] == attr["symbol"] and ps["net_pnl_contribution"] == attr["net_pnl_usd"],
                        "symbol_attribution_not_reconciled")
                midpoint = (start+end)//2
                periods = {key: legacy._period(checked, a, b, F(20)) for key,a,b in (
                    ("whole", start, end), ("first_half", start, midpoint), ("second_half", midpoint, end))}
                arms[name] = {"periods": periods, "per_symbol": checked["symbols"], "coverage": checked["coverage"],
                    "attribution": attribution, "completed_cycles": checked["completed_cycles"],
                    "time_in_market_fraction": checked["time_in_market_fraction"],
                    "mean_hour_end_gross_exposure_fraction": checked["mean_hour_end_gross_exposure_fraction"],
                    "reference_turnover_multiple_of_initial_cash": sum(p["reference_turnover"] for p in checked["symbols"])/1000,
                    "incidental_reference_turnover_usd": sum(p["incidental_reference_turnover"] for p in checked["symbols"]),
                    "exclusion_counts": checked["exclusion_counts"], "expired_decisions": checked["expired_decisions"],
                    "venue_event_exit_fills": sum(t["side"] == "sell" and t["symbol"] in d.get("venue_event_exits", [])
                        for t in state["trades"] for d in state["signal_bridge"]["decisions"]
                        if t["signal_bar_ts_ms"] == d["signal_bar_ts_ms"])}
            for name, arm in arms.items():
                for key, period in arm["periods"].items():
                    period["profit_gap_usd_vs_controls"] = {n: period["net_profit_usd"] - arms[n]["periods"][key]["net_profit_usd"] for n in comparison.CONTROLS}
                    if name in comparison.POLICIES:
                        config, model = comparison.POLICIES[name]
                        counterpart = config + (":R-H1D" if model == "S" else ":S")
                        period["profit_gap_usd_vs_other_exit_model"] = period["net_profit_usd"] - arms[counterpart]["periods"][key]["net_profit_usd"]
                        if config.endswith("exit_unblocked"):
                            default = config.replace("exit_unblocked", "default")+":"+model
                            period["profit_gap_usd_vs_default"] = period["net_profit_usd"] - arms[default]["periods"][key]["net_profit_usd"]
            cases[label] = {"status": "COMPLETE", "reason": None, "arms": arms, "diagnostics": diagnostics}
        except (ledger.Incomplete, ValueError, KeyError, TypeError, OverflowError) as error:
            cases[label] = {"status": "INCOMPLETE", "reason": str(error), "arms": None, "diagnostics": diagnostics}
    complete = all(c["status"] == "COMPLETE" for c in cases.values())
    return {"schema": "ed002-dual-exit-descriptive-report-v1", "status": "COMPLETE" if complete else "INCOMPLETE",
        "qualification": "MODELLED_DESCRIPTIVE_NOT_EDGE_OR_TRADING_QUALIFICATION", "cases": cases,
        "statistics_calculated": False, "experiment_pass": None, "study_ready": False,
        "net_profit_usd_by_alternative": {k: {n:a["periods"]["whole"]["net_profit_usd"] for n,a in c["arms"].items()}
            for k,c in cases.items()} if complete else None,
        "trial_accounting": {"families": 3, "signal_configurations": 6, "strategy_policies": 12,
            "symbol_policy_considerations": 300, "symbol_policy_cost_considerations": 600,
            "alternative_trajectories": 32, "independent_sample_size": None},
        "limitations": ["caller receipts do not authenticate provider completeness or source execution",
            "no confidence, income, live fill or deployment claim", "hourly not intrabar stops",
            "same-fill cost addback not a fee-free rerun", "overhead separate per alternative, not summed",
            "flat log moves are not cash gains", "full-prefix carry replay cost at 182 days unverified"]}


def validate_fixed_units(state, first_execution_ms):
    """Do not trust an editable COMPLETE flag after a benchmark liquidation."""
    legacy._require(all(t["side"] == "buy" and t["ts_ms"] == first_execution_ms for t in state["trades"]),
        "fixed_units_benchmark_contract_broken")
