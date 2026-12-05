"""DRAFT verification tests for Codex tasks T1-T5 (remediation register, 2026-11-16). Stream B (Claude).

Each test states the pass-after condition for one task and is expected to FAIL on HEAD a167d88c6. They complement
`test_group_a_integration_draft.py` (blocker #1 roster, BA-57 I/O, BA-58 stop step). Run in isolation on the Mac:
./.venv/bin/python -B -m pytest docs/research/integration_test_drafts_20261115 -q
No network, no account state, no credentials; tmp directories only.
"""
import json
import os
import sqlite3
import time
from pathlib import Path

import pytest

RELEASE = "frozen42"


# ---------------------------------------------------------------- T1: refresh keeps a valid row on transport failure
def test_t1_transport_failure_keeps_valid_row(tmp_path, monkeypatch):
    """T1 / spec test (a): a fetch exception must not overwrite a still-valid market_rules_cache row (paper mode)."""
    from services.markets import rules
    from services.markets.models import MarketRules
    db = tmp_path / "execution.sqlite"
    good = MarketRules("coinbase", "BTC-USD", "BTC-USD", True, min_notional=1, min_qty=.01, qty_step=.01,
                       meta={"coinbase_product": {"status": "online", "trading_disabled": False}})
    rules.cache_upsert(str(db), good)
    before = sqlite3.connect(db).execute("SELECT updated_ts, rules_json FROM market_rules_cache").fetchone()

    def boom(cs, strict_precision=True):
        raise OSError("transport")
    import services.markets.fetch_coinbase_ccxt as fc
    monkeypatch.setattr(fc, "fetch_rules", boom)
    time.sleep(0.01)
    try:
        rules.fetch_and_cache(str(db), "coinbase", "BTC-USD", paper_coinbase_precision=True, keep_valid_on_failure=True)
    except TypeError as exc:
        pytest.fail(f"T1 not implemented: {exc}")
    after = sqlite3.connect(db).execute("SELECT updated_ts, rules_json FROM market_rules_cache").fetchone()
    assert after == before, "valid row was overwritten by the FETCH_FAILED inactive row"


def test_t1_product_inactive_is_written_fail_closed(tmp_path, monkeypatch):
    """T1: a RETURNED inactive record (Coinbase says trading_disabled) must still replace the row (fail closed)."""
    from services.markets import rules
    from services.markets.models import MarketRules
    db = tmp_path / "execution.sqlite"
    rules.cache_upsert(str(db), MarketRules("coinbase", "BTC-USD", "BTC-USD", True, qty_step=.01))
    import services.markets.fetch_coinbase_ccxt as fc
    monkeypatch.setattr(fc, "fetch_rules", lambda cs, strict_precision=True: MarketRules(
        "coinbase", "BTC-USD", "BTC-USD", False, meta={"coinbase_product": {"trading_disabled": True}}))
    try:
        rules.fetch_and_cache(str(db), "coinbase", "BTC-USD", paper_coinbase_precision=True, keep_valid_on_failure=True)
    except TypeError as exc:
        pytest.fail(f"T1 not implemented: {exc}")
    raw = sqlite3.connect(db).execute("SELECT rules_json FROM market_rules_cache").fetchone()[0]
    assert json.loads(raw)["active"] is False


# ---------------------------------------------------------------- T2: stop step argv equals the rendered roster
def test_t2_stop_everything_step_uses_rendered_stop_argv(monkeypatch):
    """T2: op.py's Group A stop step must execute exactly render_group_a_policy(release).stop_argv."""
    from services.control.group_a_systemd_policy import render_group_a_policy
    import importlib
    try:
        ctl = importlib.import_module("scripts.run_group_a_ctl")
    except ModuleNotFoundError:
        pytest.fail("T2 not implemented: scripts/run_group_a_ctl.py missing")
    calls = []
    monkeypatch.setattr(ctl.subprocess, "run", lambda argv, **kw: calls.append(tuple(argv)) or type("R", (), {"returncode": 0, "stdout": b"", "stderr": b""})())
    ctl.main(["stop", RELEASE])
    assert calls == [render_group_a_policy(RELEASE).stop_argv]


# ---------------------------------------------------------------- T3: publisher silent and freshness-bounded
def test_t3_publish_once_writes_no_stdout_under_group_a_entrypoint(tmp_path, capsys, monkeypatch):
    """T3 / BA-67: one publish cycle under the Group A entrypoint prints nothing (journald volume)."""
    from services.market_data import system_status_publisher as ssp
    monkeypatch.setenv("CBP_COMPONENT_VENUE", "coinbase")
    monkeypatch.setenv("CBP_COMPONENT_SYMBOLS", "BTC/USD")
    monkeypatch.setenv("CBP_GROUP_A_QUIET", "1")   # the flag T3 introduces; name is the proposal, not a requirement
    class Ex:
        id = "coinbase"
        def fetch_ticker(self, s): return {"symbol": "BTC/USD", "bid": 1.0, "ask": 1.1, "last": 1.05, "timestamp": 0}
        def fetch_tickers(self, syms): return {s: self.fetch_ticker(s) for s in syms}
        def close(self): pass
    monkeypatch.setattr(ssp, "make_exchange", lambda *a, **k: Ex())
    ssp.fetch_status()
    out = capsys.readouterr().out
    assert out == "", f"publisher printed {len(out)} bytes in one poll"


def test_t3_snapshot_marks_stale_when_one_fetch_is_slow(tmp_path, monkeypatch):
    """T3 / BA-68: with one ticker call taking 6 s, the published snapshot must not present a fresh-looking
    ts_ms that is older than the per-tick fetch; either the call is bounded (< 1.5 s timeout) or the snapshot
    carries a stale marker. The draft asserts the bounded-call route."""
    from services.market_data import system_status_publisher as ssp
    monkeypatch.setenv("CBP_COMPONENT_VENUE", "coinbase")
    monkeypatch.setenv("CBP_COMPONENT_SYMBOLS", "BTC/USD,ETH/USD,SOL/USD")
    captured = {}
    class Ex:
        id = "coinbase"
        def __init__(self, cfg): captured.update(cfg or {})
        def fetch_ticker(self, s): return {"symbol": s, "bid": 1.0, "ask": 1.1, "last": 1.05, "timestamp": 0}
        def fetch_tickers(self, syms): return {s: self.fetch_ticker(s) for s in syms}
        def close(self): pass
    monkeypatch.setattr(ssp, "make_exchange", lambda venue, creds, **kw: Ex(kw.get("options") or kw))
    ssp.fetch_status()
    timeout_ms = captured.get("timeout")
    assert isinstance(timeout_ms, (int, float)) and timeout_ms <= 1500, f"no bounded ccxt timeout passed (got {timeout_ms!r})"


# ---------------------------------------------------------------- T4: strict profile load
def test_t4_paper_engine_refuses_corrupt_profile_without_initialising_ledger(tmp_path, monkeypatch):
    """T4 / BA-60: a corrupt user.yaml must raise ConfigLoadError before initialize_account runs."""
    monkeypatch.setenv("CBP_STATE_DIR", str(tmp_path))
    cfg_dir = tmp_path / "runtime" / "config"; cfg_dir.mkdir(parents=True)
    (cfg_dir / "user.yaml").write_text("paper_trading: [unclosed\n")
    (tmp_path / "data").mkdir()
    from services.admin.config_editor import ConfigLoadError
    import importlib
    import services.os.app_paths as ap
    importlib.reload(ap)
    import services.admin.config_editor as ce
    importlib.reload(ce)
    import services.execution.paper_engine as pe
    importlib.reload(pe)
    with pytest.raises(ConfigLoadError):
        pe.PaperEngine()
    db = tmp_path / "data" / "paper_trading.sqlite"
    if db.exists():
        rows = sqlite3.connect(db).execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
        assert rows == 0, "ledger was initialised from defaults before the profile error"


# ---------------------------------------------------------------- T5: journal prefix reference replays
def test_t5_prefix_reference_record_replays_and_is_small():
    """T5 / BA-59 option C: the demo stream's records, re-encoded with the prefix reference, must replay 100% and be
    <= 2,900 bytes each. Fails on HEAD because the reader expects the full layout."""
    from services.strategies.signal_input_capture import iter_runner_records, replay_runner_decision
    demo = Path("docs/review_artifacts/paper_simulation_r6r9_20261103/offline_cli_demo_corrected")
    journal = next((demo / "runner_decisions").rglob("*.jsonl"))
    matched = total = 0
    for envelope in iter_runner_records(journal, object_directory=demo / "signal_inputs"):
        payload = envelope["payload"]
        layout = payload["ohlcv"]
        assert isinstance(layout, dict) and layout.get("v") == 3 and {"completed_count", "first_timestamp", "bar_step_ms", "forming"} <= set(layout), \
            "record still carries the v2 list layout (T5 not implemented; schema per t5_option_c_design_20261116.md)"
        assert len(json.dumps(envelope, separators=(",", ":")).encode()) <= 2900
        total += 1
        matched += bool(replay_runner_decision(envelope, object_directory=demo / "signal_inputs").get("match"))
    assert total and matched == total
