"""Explicit sixteen-account synthetic comparison; caller receipts are not authenticated."""
from copy import deepcopy

from services.backtest import delayed_research_comparison as legacy
from services.backtest import delayed_signal_bridge as delayed
from services.backtest import dual_exit_bridge as dual
from services.backtest import frozen_signal_bridge as frozen
from services.backtest import shared_cash_research as ledger

H = frozen.HOUR
POLICIES = {c + ":" + m: (c, m) for c in sorted(dual.CONFIGURATIONS) for m in dual.EXIT_MODELS}
CONTROLS = ("cash", "hold_btc", "declared_btc_eth_cash_mix", "incumbent")
ARM_NAMES = tuple(POLICIES) + CONTROLS
EVENT_POLICY = "ed002-dated-side-permissions-v1"


class EventEvidence:
    """Exact caller identities and dated coverage assertions, not proof of provider completeness."""

    def __init__(self, evidence, symbols, rules, venue, quote):
        self.data, self.symbols = deepcopy(evidence), tuple(symbols)
        self.rules, self.venue, self.quote = rules, venue, quote
        if not isinstance(evidence, dict) or set(evidence) != {"identities", "announcements", "coverage"}:
            raise ValueError("explicit_event_receipts_required")
        identities = evidence["identities"]
        if not isinstance(identities, dict) or set(identities) != set(symbols):
            raise ValueError("exact_event_identities_required")
        for identity in identities.values():
            if (not isinstance(identity, dict) or set(identity) != {"asset_id", "product_id"}
                    or any(not isinstance(v, str) or not v for v in identity.values())):
                raise ValueError("invalid_event_identity")
        if any(len({i[key] for i in identities.values()}) != len(symbols) for key in ("asset_id", "product_id")):
            raise ValueError("ambiguous_event_identity")
        for key in ("announcements", "coverage"):
            if not isinstance(evidence[key], list):
                raise ValueError("event_receipt_lists_required")
            for row in evidence[key]:
                self._source(row)
                received = ledger.timestamp(row["received_at_ms"])
                if key == "coverage":
                    at = ledger.timestamp(row["at_ms"])
                    if (row.get("complete") is not True or set(row["symbols"]) != set(symbols)
                            or len(row["symbols"]) != len(symbols) or received != at):
                        raise ValueError("invalid_point_in_time_event_coverage")
                else:
                    symbol = row["symbol"]
                    if symbol not in identities or any(row.get(k) != v for k, v in identities[symbol].items()):
                        raise ValueError("announcement_identity_mismatch")
                    announced = row.get("announced_at_ms")
                    if announced is not None and ledger.timestamp(announced) > received:
                        raise ValueError("announcement_predates_publication")
                    cutoff = row.get("effective_at_ms")
                    if cutoff is not None:
                        ledger.timestamp(cutoff)
                    if row.get("restriction") not in {"delisting", "limit_only", "cancel_only", "disabled", "closed"}:
                        raise ValueError("unknown_event_restriction")
        clocks = [r["at_ms"] for r in evidence["coverage"]]
        if len(clocks) != len(set(clocks)):
            raise ValueError("ambiguous_event_coverage")

    @staticmethod
    def _source(row):
        if not isinstance(row, dict):
            raise ValueError("invalid_event_receipt")
        digest = row.get("sha256")
        if (row.get("official") is not True or not isinstance(row.get("source"), str)
                or not row["source"].startswith("https://") or not isinstance(digest, str)
                or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest)):
            raise ValueError("invalid_official_source_declaration")

    def coverage(self, at):
        if not any(r["at_ms"] == at for r in self.data["coverage"]):
            raise ledger.Incomplete("missing_point_in_time_event_coverage")

    def known(self, at):
        return [r for r in self.data["announcements"] if r["received_at_ms"] <= at]

    def binding(self, cutoff):
        return frozen.digest({"identities": self.data["identities"], "policy": EVENT_POLICY,
            "announcements": self.known(cutoff),
            "coverage": [r for r in self.data["coverage"] if r["at_ms"] <= cutoff]})

    def permissions(self, at):
        self.coverage(at)
        result = {}
        for symbol in self.symbols:
            rule = ledger.rule_at(self.rules, symbol, at, at, self.venue, self.quote)
            if rule["quote_step"] != ledger.number(".01"):
                raise ledger.Incomplete("adopted_cash_rounding_required:" + symbol)
            if any(type(rule.get(key)) is not bool for key in ("market_buy_allowed", "market_sell_allowed")):
                raise ledger.Incomplete("explicit_market_side_permissions_required:" + symbol)
            notices = [r for r in self.known(at) if r["symbol"] == symbol]
            sell = rule["eligible"] and rule["market_sell_allowed"]
            sell = sell and all(r["effective_at_ms"] is not None and at < r["effective_at_ms"] for r in notices)
            result[symbol] = {"buy": rule["eligible"] and rule["market_buy_allowed"] and not notices, "sell": sell}
        return result

    def execution_permissions(self, at):
        signal, execution = self.permissions(at-H), self.permissions(at)
        return {s: {side: signal[s][side] and execution[s][side] for side in ("buy", "sell")}
                for s in self.symbols}


class _EventMixin:
    def __init__(self, *, event_evidence, **kwargs):
        super().__init__(**kwargs)
        self.events = EventEvidence(event_evidence, self.symbols, self.rules, self.venue, self.quote)
        self.identity = {**self.identity, "event_policy": EVENT_POLICY}

    def binding(self, cutoff):
        return frozen.digest({"base": super().binding(cutoff), "events": self.events.binding(cutoff)})

    def __call__(self, context):
        at, execution = context["close_ms"] - H, context["close_ms"]
        permitted = self.events.permissions(at)
        dual.check_required_exits(context["model_events"])
        target = super().__call__(context)
        trace = self.trace[-1]
        actions = {s: trace["actions"].get(s, "hold") for s in self.symbols}
        forced = set()
        blocked = {s for s in self.symbols if not permitted[s]["buy"]}
        for symbol in blocked:
            if actions[symbol] == "buy" and not context["units"][symbol]:
                actions[symbol] = "hold"
        for notice in self.events.known(at):
            symbol = notice["symbol"]
            blocked.add(symbol)
            if context["units"][symbol]:
                if notice["effective_at_ms"] is None or execution >= notice["effective_at_ms"]:
                    raise ledger.Incomplete("venue_event_exit_window_unavailable:" + symbol)
                actions[symbol] = "sell"
                forced.add(symbol)
            elif actions[symbol] == "buy":
                actions[symbol] = "hold"
        if forced or blocked:
            marks = {}
            for symbol in self.symbols:
                if context["units"][symbol] or actions[symbol] == "buy":
                    rows = frozen.HourlyPanel.window(self.panel, symbol, at, 1, available_by_ms=execution)
                    if rows is None:
                        raise ledger.Incomplete("missing_event_decision_mark:" + symbol)
                    marks[symbol] = ledger.number(rows[-1][4], positive=True)
            nav = context["cash"] + sum((q * marks[s] for s,q in context["units"].items() if q), ledger.ZERO)
            if isinstance(self, _EventPolicy):
                target = frozen.event_targets({**context, "marked_nav": nav}, actions, marks)
            elif target is not None or forced:
                target = (deepcopy(target) if target is not None else
                          {s: context["units"][s] * marks[s] / nav if context["units"][s] else ledger.ZERO for s in self.symbols})
                for symbol in blocked:
                    target[symbol] = ledger.ZERO
        trace.update(actions=actions, targets=deepcopy(target), venue_event_exits=sorted(forced),
                     event_blocked_entries=sorted(blocked), event_evidence_binding=self.events.binding(at),
                     held_without_sell=[s for s,q in context["units"].items() if q and actions[s] != "sell"])
        return target


class _EventPolicy(_EventMixin, dual.DualExitBridge):
    pass


class _EventControl(_EventMixin, legacy._FixedUnitsControl):
    pass


class _EventIncumbent(_EventMixin, delayed.DelayedSignalBridge):
    pass


def simulate_dual_exit_comparison(frames, *, symbols, observations, rules, venue, quote,
        snapshot_bytes, btc_symbol, eth_symbol, mix_weights, evaluation_start_ms,
        evaluation_end_ms, initial_cash, fee_bps, slippage_bps, target_contract_id,
        source_manifest_sha256, event_evidence, recent_listings=None, valuation_marks=None, states=None):
    """Pure model, full-prefix replay on carry. Never calls the seven-arm API or acquires data."""
    symbols = tuple(sorted(symbols))
    start, end = ledger.timestamp(evaluation_start_ms), ledger.timestamp(evaluation_end_ms)
    dual.policy_recipe("ema_cross_default", "S", source_manifest_sha256=source_manifest_sha256)
    if (len(symbols) != 25 or len(set(symbols)) != 25 or btc_symbol == eth_symbol
            or {btc_symbol, eth_symbol} - set(symbols) or not frames or start % H or end % H
            or end <= start+H or venue != "coinbase" or quote != "USD" or ledger.number(initial_cash) != 1000
            or ledger.number(fee_bps) not in (50, 90) or ledger.number(slippage_bps) != 25
            or ledger.weights(mix_weights, symbols) != ledger.weights({btc_symbol: "0.25", eth_symbol: "0.25"}, symbols)):
        raise ValueError("adopted_sixteen_account_profile_required")
    recipe = {"schema": "ed002-dual-exit-sixteen-v1", "symbols": symbols, "btc_symbol": btc_symbol,
        "eth_symbol": eth_symbol, "mix": ledger.weights(mix_weights, symbols), "evaluation_start_ms": start,
        "evaluation_end_ms": end, "first_execution_ms": start+H,
        "source_manifest_sha256": source_manifest_sha256, "event_policy": EVENT_POLICY}
    EventEvidence(event_evidence, symbols, rules, venue, quote)
    controls = {"cash": {}, "hold_btc": {btc_symbol: 1}, "declared_btc_eth_cash_mix": mix_weights}
    inputs = dict(symbols=symbols, observations=observations, rules=rules, venue=venue, quote=quote,
        snapshot_bytes=snapshot_bytes, recent_listings=recent_listings, valuation_marks=valuation_marks,
        event_evidence=event_evidence)
    profile = dict(symbols=symbols, rules=rules, venue=venue, quote=quote, interval_ms=H,
        initial_cash=initial_cash, fee_bps=fee_bps, slippage_bps=slippage_bps, valuation_marks=valuation_marks or {})
    if states is not None:
        if not isinstance(states, dict) or set(states) != set(ARM_NAMES):
            raise ValueError("all_sixteen_states_required")
        old = next(iter(states.values()))
        if not isinstance(old, dict):
            raise ValueError("comparison_carry_contract_or_clock_invalid")
        if (any(not isinstance(s, dict) or s.get("valid") is not True or s.get("comparison_contract") != recipe
                or s.get("last_ts") != old.get("last_ts") or s.get("history") != old.get("history") for s in states.values())
                or frames[0]["ts_ms"] != old["last_ts"] + H):
            raise ValueError("comparison_carry_contract_or_clock_invalid")
        previous = simulate_dual_exit_comparison(old["history"], symbols=symbols, observations=observations,
            rules=rules, venue=venue, quote=quote, snapshot_bytes=snapshot_bytes, btc_symbol=btc_symbol,
            eth_symbol=eth_symbol, mix_weights=mix_weights, evaluation_start_ms=start, evaluation_end_ms=end,
            initial_cash=initial_cash, fee_bps=fee_bps, slippage_bps=slippage_bps,
            target_contract_id=target_contract_id, source_manifest_sha256=source_manifest_sha256,
            event_evidence=event_evidence, recent_listings=recent_listings, valuation_marks=valuation_marks)
        if previous["states"] != states:
            raise ValueError("comparison_policy_history_mismatch")
        frames = deepcopy(old["history"]) + deepcopy(frames)
        prior_close = old["last_ts"] + H
    else:
        prior_close = None
    if frames[0]["ts_ms"] != start or len(frames) < 2 or frames[-1]["ts_ms"] + H > end:
        raise ValueError("comparison_frames_outside_contract")
    arms = {}
    for name in ARM_NAMES:
        if name in POLICIES:
            config, model = POLICIES[name]
            bridge = _EventPolicy(configuration=config, exit_model=model,
                source_manifest_sha256=source_manifest_sha256, **inputs)
        elif name == "incumbent":
            bridge = _EventIncumbent(incumbent=(btc_symbol, eth_symbol), **inputs)
        else:
            bridge = _EventControl(name=name, target=controls[name], **inputs)
        result = delayed.simulate_delayed_bridge(frames, bridge, decision_trade_context=True,
            target_contract_id=target_contract_id+":"+name, execution_permissions=bridge.events.execution_permissions,
            execution_policy_id=EVENT_POLICY, **profile)
        expected = [s for s,w in controls.get(name, {}).items() if ledger.number(w)]
        entry = legacy._entry_evidence(result, expected, start+H)
        state = result.get("state")
        result["ledger_status"] = result["status"]
        result["benchmark_entry"] = entry
        if state is not None:
            state.update(comparison_contract=deepcopy(recipe), comparison_entry=deepcopy(entry))
            decisions = {d["signal_bar_ts_ms"]: d for d in state["signal_bridge"]["decisions"]}
            for trade in result.get("bridge_trades", []):
                trace = decisions.get(trade["signal_bar_ts_ms"], {})
                trade["venue_event_exit"] = trade["side"] == "sell" and trade["symbol"] in trace.get("venue_event_exits", [])
                trade["exit_rule"] = "venue_event_exit" if trade["venue_event_exit"] else trace.get("exit_rules", {}).get(trade["symbol"])
            result["equity"].insert(0, {"close_ms": start+H, "nav": ledger.number(initial_cash),
                "cash": ledger.number(initial_cash), "units": dict.fromkeys(symbols, ledger.ZERO)})
        if entry["status"] != "ACCEPTED":
            result.update(status="INCOMPLETE", reason="benchmark_initial_entry_missing")
        if name in {"hold_btc", "declared_btc_eth_cash_mix"} and any(t.get("venue_event_exit") for t in result.get("bridge_trades", [])):
            result.update(status="INCOMPLETE", reason="fixed_units_benchmark_event_liquidated")
        if result["status"] != "COMPLETE":
            for key in ("marked_nav", "net_profit", "phase_profit", "unrealized_pnl"):
                result[key] = None
        if prior_close is not None:
            result["equity"] = [r for r in result.get("equity", []) if r["close_ms"] > prior_close]
            result["phase_start_nav"] = states[name]["last_nav"]
            result["phase_profit"] = (None if result.get("marked_nav") is None else
                                      result["marked_nav"] - result["phase_start_nav"])
        arms[name] = result
    period = all(a.get("state") and a["state"]["last_ts"] + H == end for a in arms.values())
    usable = bool(period and all(a["status"] == "COMPLETE" for a in arms.values()))
    return {"schema": recipe["schema"], "status": "COMPLETE" if usable else "INCOMPLETE",
        "comparison_contract": recipe, "period_complete": bool(period), "economic_result_usable": usable,
        "arms": arms, "states": {n:a.get("state") for n,a in arms.items()},
        "net_profit_by_arm": {n:a["net_profit"] for n,a in arms.items()} if usable else None,
        "statistics_calculated": False, "study_ready": False, "event_policy_implemented": True,
        "qualification": "SYNTHETIC_MODEL_NOT_AUTHENTICATED_PROVIDER_OR_EXECUTION_EVIDENCE"}
