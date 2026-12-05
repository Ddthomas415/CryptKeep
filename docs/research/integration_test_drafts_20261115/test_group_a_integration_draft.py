"""DRAFT integration tests for the Group A simulation gaps found in audit sessions 17-21 (queue Q9).

Not under tests/: these document failure modes on the current code (fail-before). Each test names the audit row it
covers; every one is expected to FAIL on HEAD a167d88c6 until the corresponding change is approved and built. Run in
isolation only: ./.venv/bin/python -B -m pytest docs/research/integration_test_drafts_20261115 -q
Claude (Cowork), 2026-11-15. No live, Docker, server or credential access; no account state is touched.
"""
from pathlib import Path
import os

import pytest

from services.control.group_a_account_units import render_group_a_account_units
from services.control.group_a_systemd_policy import render_group_a_policy

RELEASE = "frozen42"


def test_blocker1_group_a_roster_has_a_market_rules_refresh_role():
    """Readiness audit blocker #1 / commissioning test F11: `_cached_rules` refuses after DEFAULT_TTL_S (6 h) and
    nothing in the Group A roster refreshes `market_rules_cache`, so every sized BUY refuses from hour seven."""
    policy = render_group_a_policy(RELEASE)
    units = render_group_a_account_units(RELEASE, service_user="cbp-ga-test")
    roster = set(policy.services) | set(units.missing_base_units)
    refresh_units = {name for name in roster if "rules" in name or "refresh" in name}
    refresh_argv = [name for name, argv in units.launch_args if any("refresh_market_rules" in a for a in argv)]
    assert refresh_units or refresh_argv, "no unit or timer refreshes market_rules_cache within the 6 h TTL"


def test_ba57_publisher_loop_survives_one_publish_io_error(tmp_path, monkeypatch):
    """BA-57 (corrected O-191): HTTP errors are swallowed inside fetch_status; a file-I/O error in publish_once ends the
    process. Injecting OSError at the fetch boundary stands in for the I/O class (same except path)."""
    import scripts.run_group_a_quote_publisher as mod

    root = tmp_path / "state" / RELEASE / "support" / "publisher"
    (root / "runtime" / "locks").mkdir(parents=True)
    (root / "runtime" / "snapshots").mkdir(parents=True)
    real_path = mod.Path
    monkeypatch.setattr(mod, "Path", lambda p: real_path(str(p).replace("/srv/cryptkeep", str(tmp_path), 1)))
    monkeypatch.setenv("CBP_STATE_DIR", str(root))
    monkeypatch.setenv("CBP_COMPONENT_VENUE", "coinbase")
    monkeypatch.setenv("CBP_COMPONENT_SYMBOLS", ",".join(mod.MARKETS))
    monkeypatch.delenv("CBP_USE_SAMPLE_OHLCV", raising=False)
    calls = []

    def fetch():
        calls.append(1)
        if len(calls) == 1:
            raise OSError("transient")
        return []

    monkeypatch.setattr("services.market_data.system_status_publisher.fetch_status", fetch)

    def sleep(_):
        if len(calls) >= 2:
            raise KeyboardInterrupt  # the operator stops it; the loop reached a second iteration
    monkeypatch.setattr(mod.time, "sleep", sleep)
    rc = mod.main([RELEASE])
    assert len(calls) >= 2, "publisher exited on the first I/O error instead of retrying"
    assert rc == 0


def test_ba58_operator_stop_everything_names_the_group_a_target():
    """BA-58: `op.py stop-everything` must reach the simulation accounts, not only the six legacy services."""
    source = Path("scripts/op.py").read_text(encoding="utf-8")
    start = source.index("def _stop_everything")
    body = source[start:source.index("\ndef ", start + 1)]
    assert "group_a" in body or "cbp-group-a" in body or "group-a" in body, \
        "stop-everything has no Group A step; account runners keep trading after an operator stop"


@pytest.mark.skip(reason="BA-54 driver design only; needs the real engine, accounting and consumer wired in one run "
                         "(see README section 3); not runnable until Codex supplies the fee-free driver fixture")
def test_ba54_group_b_rotation_end_to_end():
    pass
