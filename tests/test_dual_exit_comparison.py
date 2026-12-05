"""Invented 25-label paths; no exchange data, acquisition or execution evidence."""
from copy import deepcopy
from fractions import Fraction as F
import hashlib
import importlib.util
from pathlib import Path
import socket
import subprocess

import pytest

from services.backtest import dual_exit_comparison as comparison
from services.backtest import dual_exit_report as report
from services.backtest import frozen_signal_bridge as frozen
from tests.test_delayed_signal_bridge import data, frames, permissions, SNAPSHOT, scripted

H = frozen.HOUR
S = tuple("TEST%02d" % i for i in range(25))
A, B = 312 * H, 360 * H
MANIFEST = hashlib.sha256(b"synthetic comparison source declaration").hexdigest()
ARM = "ema_cross_default:S"


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        raise AssertionError("external operation in synthetic test")
    for name in ("socket", "create_connection", "getaddrinfo"):
        monkeypatch.setattr(socket, name, forbidden)
    for name in ("Popen", "run", "call", "check_output", "check_call"):
        monkeypatch.setattr(subprocess, name, forbidden)


def inputs():
    panel = data(S, count=360)
    rules = permissions(S)
    for rows in rules.values():
        rows[0].update(venue="coinbase", quote_step=".01",
                       market_buy_allowed=True, market_sell_allowed=True)
    identities = {s: {"asset_id": "asset-" + s, "product_id": s + "-USD"} for s in S}
    evidence = {"identities": identities, "announcements": [], "coverage": [
        {"at_ms": t, "received_at_ms": t, "symbols": list(S), "complete": True,
         "source": "https://example.invalid/official-test", "sha256": MANIFEST, "official": True}
        for t in range(A, B + H, H)]}
    return frames(panel, first=312), dict(symbols=S, observations=panel, rules=rules,
        venue="coinbase", quote="USD", snapshot_bytes=SNAPSHOT,
        btc_symbol=S[0], eth_symbol=S[1], mix_weights={S[0]: F(1, 4), S[1]: F(1, 4)},
        evaluation_start_ms=A, evaluation_end_ms=B, initial_cash=1000,
        fee_bps=50, slippage_bps=25, target_contract_id="synthetic-sixteen",
        source_manifest_sha256=MANIFEST, event_evidence=evidence)


def event(p, symbol=S[2], at=A+3*H, cutoff=A+20*H):
    p["event_evidence"]["announcements"].append({
        **p["event_evidence"]["identities"][symbol], "symbol": symbol,
        "received_at_ms": at, "announced_at_ms": at, "effective_at_ms": cutoff,
        "restriction": "delisting", "source": "https://example.invalid/official-test",
        "sha256": MANIFEST, "official": True})


def run(f, p, **kw):
    return comparison.simulate_dual_exit_comparison(f, **{**p, **kw})


def schedule(monkeypatch):
    scripted(monkeypatch, {(A-H, S[2]): "buy", (A+9*H, S[2]): "sell",
                           (A+23*H, S[2]): "buy"})


@pytest.fixture(scope="module")
def journals():
    f, p = inputs()
    originals = deepcopy((f,p))
    with pytest.MonkeyPatch.context() as patch:
        schedule(patch)
        def forbidden(*args, **kwargs):
            raise AssertionError("external operation in synthetic fixture")
        for name in ("socket", "create_connection", "getaddrinfo"):
            patch.setattr(socket, name, forbidden)
        for name in ("Popen", "run", "call", "check_output", "check_call"):
            patch.setattr(subprocess, name, forbidden)
        cases = {label: [run(f, p, fee_bps=fee)] for label, fee in (("primary", 50), ("stress", 90))}
        first = run(f[:24], p)
        second = run(f[24:], p, states=first["states"])
    assert (f,p) == originals
    return f, p, cases, first, second


def test_m1_sixteen_wallets_all_policies_and_costs(journals):
    _, _, cases, _, _ = journals
    assert len(comparison.ARM_NAMES) == 16
    for chunks in cases.values():
        result = chunks[0]
        assert result["status"] == "COMPLETE", result.get("reason")
        assert set(result["arms"]) == set(comparison.ARM_NAMES)
        assert result["study_ready"] is False and result["statistics_calculated"] is False
        assert all(a["state"]["profile"]["initial_cash"] == 1000 for a in result["arms"].values())
        assert len({id(a["state"]["units"]) for a in result["arms"].values()}) == 16
        assert "total_profit" not in result


def test_m3_full_split_exact_carry(journals):
    _, _, cases, first, second = journals
    full = cases["primary"][0]
    assert first["status"] == "INCOMPLETE" and all(s["valid"] for s in first["states"].values())
    assert second["states"] == full["states"]
    assert second["net_profit_by_arm"] == full["net_profit_by_arm"]
    for name in comparison.ARM_NAMES:
        assert first["arms"][name]["equity"] + second["arms"][name]["equity"] == full["arms"][name]["equity"]


@pytest.mark.parametrize("damage", ["missing", "pending", "cash", "recipe"])
def test_m3_carry_forgery_rejected(journals, damage, monkeypatch):
    f, p, _, first, _ = journals
    schedule(monkeypatch)
    states = deepcopy(first["states"])
    if damage == "missing":
        states.pop(ARM)
    elif damage == "cash":
        states[ARM]["cash"] += 1
    elif damage == "pending":
        states[ARM]["pending"] = {"weights": {s: F(0) for s in S},
            "signal_ms": A+23*H, "execution_ms": A+24*H}
    else:
        states[ARM]["comparison_contract"]["schema"] = "forged"
    with pytest.raises(ValueError):
        run(f[24:], p, states=states)


@pytest.mark.parametrize("damage", ["coverage", "late_coverage", "identity", "hash", "unofficial", "permission"])
def test_m4_missing_invalid_mandatory_event_evidence(damage):
    f, p = inputs()
    if damage == "coverage":
        p["event_evidence"]["coverage"] = []
    elif damage == "late_coverage":
        p["event_evidence"]["coverage"][0]["received_at_ms"] += 1
    elif damage == "identity":
        p["event_evidence"]["identities"].pop(S[3])
    elif damage == "permission":
        del p["rules"][S[3]][0]["market_sell_allowed"]
    else:
        event(p)
        p["event_evidence"]["announcements"][0]["sha256" if damage == "hash" else "official"] = "bad" if damage == "hash" else False
    try:
        result = run(f, p)
    except ValueError:
        return
    assert result["status"] == "INCOMPLETE" and result["net_profit_by_arm"] is None


def test_m5_future_event_does_not_change_past(journals, monkeypatch):
    f, p = inputs()
    schedule(monkeypatch)
    before = run(f[:24], p)
    event(p, at=A+30*H, cutoff=B+H)
    after = run(f[:24], p)
    assert before == after


def test_m6_announcement_blocks_entries_and_exits_at_delayed_open(monkeypatch):
    f, p = inputs()
    schedule(monkeypatch)
    event(p)
    result = run(f[:8], p)
    arm = result["arms"][ARM]
    fills = arm["bridge_trades"]
    assert [(t["side"], t["ts_ms"]) for t in fills] == [("buy", A+H), ("sell", A+4*H)]
    assert fills[1]["venue_event_exit"] is True and fills[1]["raw_price"] == 100
    assert arm["status"] == "COMPLETE"
    f, p = inputs()
    event(p, at=A, cutoff=B+H)
    assert not run(f[:8], p)["arms"][ARM]["state"]["trades"]


@pytest.mark.parametrize("case", ["cutoff", "sell_denied", "missing_open", "no_cutoff"])
def test_m7_failed_required_exit_keeps_diagnostics(monkeypatch, case):
    f, p = inputs()
    schedule(monkeypatch)
    event(p, cutoff=A+4*H if case == "cutoff" else None if case == "no_cutoff" else B+H)
    if case == "sell_denied":
        p["rules"][S[2]].append({**p["rules"][S[2]][0], "known_at_ms": A+4*H,
            "valid_from_ms": A+4*H, "market_sell_allowed": False})
    if case == "missing_open":
        del f[4]["open"][S[2]]
    result = run(f[:8], p)
    arm = result["arms"][ARM]
    assert result["status"] == arm["status"] == "INCOMPLETE"
    assert arm["state"]["units"][S[2]] > 0
    assert not any(t["side"] == "sell" for t in arm["state"]["trades"])
    assert result["net_profit_by_arm"] is None
    assert arm["equity"][-1]["nav"] is not None


def test_m7_announcement_received_between_signal_and_fill_blocks_buy(monkeypatch):
    f, p = inputs()
    schedule(monkeypatch)
    event(p, at=A+H//2, cutoff=B+H)
    result = run(f[:8], p)
    assert result["arms"][ARM]["state"]["trades"] == []


@pytest.mark.parametrize("symbol", [S[0], S[1]])
def test_m8_event_liquidation_invalidates_fixed_unit_controls(symbol):
    f, p = inputs()
    event(p, symbol=symbol)
    result = run(f[:8], p)
    control = "hold_btc" if symbol == S[0] else "declared_btc_eth_cash_mix"
    arm = result["arms"][control]
    assert arm["status"] == result["status"] == "INCOMPLETE"
    assert arm["reason"] == "fixed_units_benchmark_event_liquidated"
    assert any(t["side"] == "sell" for t in arm["bridge_trades"])
    assert result["net_profit_by_arm"] is None


def test_m8_missing_benchmark_first_fill_is_not_cash_success():
    f, p = inputs()
    del f[1]["open"][S[0]]
    result = run(f[:4], p)
    assert result["status"] == "INCOMPLETE"
    assert result["arms"]["hold_btc"]["benchmark_entry"]["status"] == "INCOMPLETE"


def test_m9_m10_report_reconciles_all_thirtytwo_paths(journals):
    result = report.build_dual_exit_report(journals[2], symbols=S, monthly_overhead=20)
    assert result["status"] == "COMPLETE", {k: c["reason"] for k,c in result["cases"].items()}
    assert result["trial_accounting"]["alternative_trajectories"] == 32
    assert result["trial_accounting"]["symbol_policy_considerations"] == 300
    assert result["experiment_pass"] is None and result["statistics_calculated"] is False
    for label, case in result["cases"].items():
        assert len(case["arms"]) == 16
        for name, arm in case["arms"].items():
            whole, first, second = [arm["periods"][key] for key in ("whole", "first_half", "second_half")]
            assert whole["net_profit_usd"] == journals[2][label][0]["arms"][name]["net_profit"]
            assert sum(s["net_pnl_contribution"] for s in arm["per_symbol"]) == whole["net_profit_usd"]
            assert first["net_profit_usd"] + second["net_profit_usd"] == whole["net_profit_usd"]
            assert whole["separate_overhead_usd"] == F(480,365)
            assert sum(r["net_pnl_usd"] for r in arm["attribution"]["symbols"]) == whole["net_profit_usd"]


@pytest.mark.parametrize("damage", ["missing_arm", "incomplete", "missing_cost", "tamper_fill"])
def test_m9_no_headline_from_missing_or_corrupt_path(journals, damage):
    cases = deepcopy(journals[2])
    if damage == "missing_arm":
        cases["primary"][0]["arms"].pop(ARM)
    elif damage == "incomplete":
        cases["stress"][0]["arms"][ARM]["status"] = "INCOMPLETE"
    elif damage == "missing_cost":
        del cases["stress"]
    else:
        cases["primary"][0]["arms"][ARM]["state"]["trades"][0]["fee"] += 1
    try:
        result = report.build_dual_exit_report(cases, symbols=S, monthly_overhead=20)
    except ValueError:
        return
    assert result["status"] == "INCOMPLETE" and result["net_profit_usd_by_alternative"] is None


def test_m11_gap_uses_old_units_intrabar_uses_new_units():
    rows = [{"ts_ms": H, "open": {"A": 120}, "close": {"A": 130}},
            {"ts_ms": 2*H, "open": {"A": 140}, "close": {"A": 150}}]
    trades = [{"symbol": "A", "side": "buy", "qty": F(1), "ts_ms": H,
               "raw_price": F(120), "fee": F(1), "slippage": F(2), "rounding": F(0)},
              {"symbol": "A", "side": "sell", "qty": F(1), "ts_ms": 2*H,
               "raw_price": F(140), "fee": F(1), "slippage": F(2), "rounding": F(0)}]
    out = report.attribute_path(rows, trades, symbols=("A",), initial_marks={"A": 100})
    row = out["symbols"][0]
    assert row["gap_pnl_usd"] == 10 and row["intrabar_pnl_usd"] == 10
    assert row["net_pnl_usd"] == 14
    assert row["flat_gap_log_return"] > 0 and row["held_gap_log_return"] > 0
    assert out["exit_to_reentry"][0]["censored"] is True
    rows.append({"ts_ms": 3*H, "open": {"A": 105}, "close": {"A": 110}})
    trades.append({**trades[0], "ts_ms": 3*H, "raw_price": F(105)})
    cycle = report.attribute_path(rows, trades, symbols=("A",), initial_marks={"A": 100})["exit_to_reentry"][0]
    assert cycle["censored"] is False and cycle["price_change_fraction"] == F(105,140)-1


def test_m12_legacy_arms_stay_seven():
    from services.backtest import delayed_research_comparison as legacy
    assert len(legacy.ARM_NAMES) == 7
    assert frozen.FAMILIES == {"breakout_default", "ema_cross_default", "mean_reversion_default"}


def test_m7_buy_forbidden_at_signal_is_not_enabled_by_later_permission(monkeypatch):
    f, p = inputs()
    schedule(monkeypatch)
    original = p["rules"][S[2]][0]
    p["rules"][S[2]] = [{**original, "market_buy_allowed": False},
        {**original, "known_at_ms": A+H, "valid_from_ms": A+H}]
    assert not run(f[:3], p)["arms"][ARM]["state"]["trades"]


@pytest.mark.parametrize("permissions", [None, {}, {"A": {"buy": 1, "sell": True}}])
def test_m7_guard_callback_cannot_silently_disable_enforcement(permissions):
    from services.backtest import shared_cash_research as ledger
    panel = data(("A",), count=3)
    result = ledger.simulate_shared_with_trade_context(frames(panel, first=0), lambda c: {"A": F(1,25)},
        symbols=("A",), rules=globals()["permissions"](("A",)), venue="SYNTHETIC", quote="USD", interval_ms=H,
        initial_cash=1000, fee_bps=50, slippage_bps=25, target_contract_id="guard-fixture",
        execution_permissions=lambda at: permissions, execution_policy_id="synthetic-guard")
    assert result["status"] == "INCOMPLETE" and result["state"]["trades"] == []


def test_m2_default_ledger_matches_preserved_pre_integration_source():
    from services.backtest import shared_cash_research as ledger
    path = Path(__file__).resolve().parents[1] / "docs/review_artifacts/ed002_sixteen_integration_20261115/before/shared_cash_research.py"
    spec = importlib.util.spec_from_file_location("before_sixteen_ledger", path)
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    panel = data(("A",), count=3)
    kw = dict(symbols=("A",), venue="SYNTHETIC", quote="USD", interval_ms=H, initial_cash=1000,
        fee_bps=50, slippage_bps=25, rules=permissions(("A",)), target_contract_id="default-parity")
    target = lambda c: {"A": F(1,25)} if c["decision_index"] == 0 else None
    assert ledger.simulate_shared_next_open(frames(panel, first=0), target, **kw) == old.simulate_shared_next_open(frames(panel, first=0), target, **kw)
    assert ledger.simulate_shared_with_trade_context(frames(panel, first=0), target, **kw) == old.simulate_shared_with_trade_context(frames(panel, first=0), target, **kw)


def test_m8_report_checks_fixed_units_independently_of_result_flag():
    from services.backtest.shared_cash_research import Incomplete
    report.validate_fixed_units({"trades": [{"side": "buy", "ts_ms": A+H}]}, A+H)
    with pytest.raises(Incomplete, match="benchmark_contract_broken"):
        report.validate_fixed_units({"trades": [{"side": "buy", "ts_ms": A+H},
            {"side": "sell", "ts_ms": A+4*H}], "status": "COMPLETE"}, A+H)


def test_m3_resumed_phase_uses_carried_nav_not_initial_deposit(monkeypatch):
    f, p = inputs()
    schedule(monkeypatch)
    first = run(f[:3], p)
    second = run(f[3:6], p, states=first["states"])
    a, b = first["arms"][ARM], second["arms"][ARM]
    assert a["marked_nav"] < 1000
    assert b["phase_start_nav"] == a["marked_nav"]
    assert b["phase_profit"] == b["marked_nav"] - a["marked_nav"] == 0


def test_m4_notice_identity_must_match_declared_product():
    _, p = inputs()
    event(p)
    p["event_evidence"]["announcements"][0]["product_id"] = "WRONG-USD"
    with pytest.raises(ValueError, match="identity_mismatch"):
        comparison.EventEvidence(p["event_evidence"], S, p["rules"], "coinbase", "USD")


def test_m7_sell_forbidden_at_signal_is_not_enabled_by_later_permission(monkeypatch):
    f, p = inputs()
    scripted(monkeypatch, {(A-H, S[2]): "buy", (A+2*H, S[2]): "sell"})
    original = p["rules"][S[2]][0]
    p["rules"][S[2]] += [
        {**original, "known_at_ms": A+3*H, "valid_from_ms": A+3*H, "market_sell_allowed": False},
        {**original, "known_at_ms": A+4*H, "valid_from_ms": A+4*H}]
    arm = run(f[:7], p)["arms"][ARM]
    assert arm["status"] == "INCOMPLETE"
    assert not any(t["side"] == "sell" for t in arm["state"]["trades"])


def test_m7_forbidden_buy_is_excluded_before_joint_cost_sizing():
    from services.backtest import shared_cash_research as ledger
    panel = data(("A", "B"), count=2)
    rules = permissions(("A", "B"))
    for rows in rules.values():
        rows[0]["quote_step"] = ".01"
    state = ledger.simulate_shared_next_open(frames(panel, first=0), lambda c: {"A": F(1,25)},
        symbols=("A", "B"), venue="SYNTHETIC", quote="USD", interval_ms=H, initial_cash=1000,
        fee_bps=50, slippage_bps=25, rules=rules, target_contract_id="joint-guard-fixture")["state"]
    marks = {"A": F(100), "B": F(100)}
    before = ledger.nav(state, marks)
    target = {"A": state["units"]["A"]*100/before, "B": F(1,25)}
    result = ledger.batch(state, target, marks, marks, rules, ts=2*H, source_ts=H, interval=H,
        fill_permissions={"A": {"buy": True, "sell": True}, "B": {"buy": False, "sell": True}})
    assert result["trades"] == state["trades"]
    assert ledger.nav(result, marks) == before
