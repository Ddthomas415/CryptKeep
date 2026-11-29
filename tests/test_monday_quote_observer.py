"""Frozen v3.3 section 4a Monday mode. Synthetic transport and clock only; no network or processes."""
from datetime import datetime, timezone
import hashlib
import json
import math
import socket
import subprocess

import pytest

from scripts.research import capture_candidate_execution_diagnostic as cap

E = datetime(2026, 12, 7, tzinfo=timezone.utc).timestamp()  # Monday 00:00:00 UTC
BTC, ETH = (cap.BASE + "/products/%s/book?level=1" % p for p in cap.PRODUCTS)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def refuse(*args, **kwargs):
        pytest.fail("synthetic Monday mode attempted external work")
    for name in ("socket", "create_connection", "getaddrinfo"):
        monkeypatch.setattr(socket, name, refuse)
    monkeypatch.setattr(subprocess, "Popen", refuse)


class Clock:
    def __init__(self, start, step=0.05):
        self.t, self.step, self.mono = start, step, 0.0

    def time(self):
        value = self.t
        self.t += self.step
        return value

    def monotonic(self):
        self.mono += self.step
        return self.mono


def iso(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f") + "000Z"


def body(bid="68658.49", ask="68658.50", source="auto", **extra):
    value = {"bids": [[bid, "0.01", 2]], "asks": [[ask, "0.04", 1]], "sequence": 7, "auction_mode": False, "auction": None}
    if source is not None:
        value["time"] = source
    value.update(extra)
    return value


class Get:
    """Writes one scripted response per call; ``source='auto'`` stamps 0.1 s before the clock's current time."""
    def __init__(self, clock, responses=None, statuses=None, raise_on=None):
        self.clock, self.calls, self.timeouts = clock, [], []
        self.responses, self.statuses, self.raise_on = responses or {}, statuses or {}, raise_on or set()

    def __call__(self, url, timeout, limit, sink):
        assert url in cap.MONDAY_URLS and 0 < timeout <= 5 and limit == cap.MONDAY_BODY
        self.calls.append(url)
        self.timeouts.append(timeout)
        n = len(self.calls)
        if n in self.raise_on:
            raise TimeoutError("synthetic")
        value = self.responses.get(n, body())
        if isinstance(value, dict) and value.get("time") == "auto":
            value = dict(value, time=iso(self.clock.t - 0.1))
        raw = value if isinstance(value, bytes) else json.dumps(value).encode()
        sink.write(raw)
        return self.statuses.get(n, 200), {"date": "synthetic", "authorization": "NEVER_SAVED"}, None


def sync_yes():
    return {"method": "synthetic", "synchronized": True, "value": "yes"}


def run(tmp_path, start=E + 0.2, **kw):
    clock = Clock(start, kw.pop("step", 0.05))
    get = Get(clock, **kw)
    result = cap.monday_quote(tmp_path, get=get, clock=clock, sync_probe=sync_yes)
    return result, get, tmp_path / "20261207T000000Z"


def test_boundary_is_most_recent_monday_midnight_utc():
    assert cap.monday_boundary(E) == E
    assert cap.monday_boundary(E + 59.9) == E
    assert cap.monday_boundary(E - 1) == E - 7 * 86400  # Sunday 23:59:59 belongs to the previous Monday
    assert cap.monday_boundary(E + 2.5 * 86400) == E


def test_exactly_two_level1_gets_eligible_with_preserved_evidence(tmp_path):
    result, get, out = run(tmp_path)
    assert get.calls == [BTC, ETH]
    assert sorted(p.name for p in out.iterdir()) == ["01_intent.json", "01_raw.bin", "01_receipt.json",
                                                    "02_intent.json", "02_raw.bin", "02_receipt.json", "observation.json"]
    saved = json.loads((out / "observation.json").read_text())
    assert saved == result
    for product in cap.PRODUCTS:
        verdict = result["products"][product]
        assert verdict["eligible"] is True and verdict["reasons"] == [] and verdict["source_freshness"] == "WITHIN_10S"
        quote = verdict["quote"]
        assert math.isclose(quote["half_spread_fraction"], (68658.50 - 68658.49) / (2 * quote["mid"]))
        assert math.isclose(quote["half_spread_percent"], 100 * quote["half_spread_fraction"])
    receipt = json.loads((out / "01_receipt.json").read_text())
    assert receipt["sha256"] == hashlib.sha256((out / "01_raw.bin").read_bytes()).hexdigest()
    assert "authorization" not in receipt["headers"]
    assert result["orders_submitted"] is False and result["credentials_used"] is False and result["retries"] == 0
    assert result["clock_sync"]["synchronized"] is True
    assert result["boundary_utc"].startswith("2026-12-07T00:00:00")


def test_missing_source_time_qualifies_with_freshness_unknown(tmp_path):
    result, _, _ = run(tmp_path, responses={1: body(source=None), 2: body(source=None)})
    for product in cap.PRODUCTS:
        assert result["products"][product]["eligible"] is True
        assert result["products"][product]["source_freshness"] == "UNKNOWN"


@pytest.mark.parametrize("source, reason", [
    (iso(E + 0.2 - 11), "source_time_stale"),
    (iso(E + 30), "source_time_after_receipt"),
    ("yesterday", "source_time_malformed"),
    ("2026-12-07T00:00:00", "source_time_malformed"),  # no UTC designator
    (123, "source_time_malformed"),
])
def test_supplied_stale_future_or_malformed_source_time_never_qualifies(tmp_path, source, reason):
    result, _, _ = run(tmp_path, responses={1: body(source=source)})
    btc = result["products"]["BTC-USD"]
    assert btc["eligible"] is False and reason in btc["reasons"]
    assert result["products"]["ETH-USD"]["eligible"] is True  # independent per asset


def test_request_after_window_is_not_sent_and_missing_is_preserved(tmp_path):
    result, get, out = run(tmp_path, start=E + 61)
    assert get.calls == []
    assert sorted(p.name for p in out.iterdir()) == ["observation.json"]
    for product in cap.PRODUCTS:
        assert result["products"][product] == {"requested": False, "eligible": False,
                                               "reasons": ["request_not_initiated_in_window"], "source_freshness": "UNKNOWN"}


def test_response_after_window_end_is_rejected_and_timeout_is_bounded_by_window(tmp_path):
    result, get, _ = run(tmp_path, start=E + 59.5, step=0.3)
    btc = result["products"]["BTC-USD"]
    assert btc["eligible"] is False and "response_not_received_by_window_end" in btc["reasons"]
    assert get.timeouts[0] <= 0.5 + 1e-9
    assert result["products"]["ETH-USD"]["requested"] is False  # initiated after E+60: never sent


@pytest.mark.parametrize("response, status, reason", [
    (body(bid="100.02", ask="100.01"), 200, "ask_below_bid"),
    (body(bid="0", ask="1"), 200, "invalid_number"),
    (body(bid="nan", ask="1"), 200, "invalid_number"),
    (body(bid="inf", ask="inf"), 200, "invalid_number"),
    ({"asks": [["1", "1", 1]], "time": "auto"}, 200, "missing_or_malformed_bids"),
    (b'{"bids": [', 200, "malformed_json"),
    (body(), 503, "request_incomplete"),
])
def test_invalid_quotes_or_responses_are_preserved_as_ineligible(tmp_path, response, status, reason):
    result, _, out = run(tmp_path, responses={1: response}, statuses={1: status})
    btc = result["products"]["BTC-USD"]
    assert btc["eligible"] is False and reason in btc["reasons"]
    assert (out / "01_raw.bin").exists() and (out / "01_receipt.json").exists()


def test_locked_book_ask_equal_bid_qualifies_per_section_4a(tmp_path):
    result, _, _ = run(tmp_path, responses={1: body(bid="100", ask="100")})
    assert result["products"]["BTC-USD"]["eligible"] is True
    assert result["products"]["BTC-USD"]["quote"]["half_spread_fraction"] == 0


def test_transport_failure_is_not_retried_and_second_asset_still_observed_once(tmp_path):
    result, get, _ = run(tmp_path, raise_on={1})
    assert get.calls == [BTC, ETH]
    assert result["products"]["BTC-USD"]["eligible"] is False
    assert "request_incomplete" in result["products"]["BTC-USD"]["reasons"]
    assert result["products"]["ETH-USD"]["eligible"] is True


def test_oversized_body_is_truncated_and_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(cap, "MONDAY_BODY", 40)
    def get(url, timeout, limit, sink):
        try:
            sink.write(json.dumps(body()).encode())
        except cap.Invalid:
            return 200, {}, "body_limit"
        return 200, {}, None
    clock = Clock(E + 0.2)
    result = cap.monday_quote(tmp_path, get=get, clock=clock, sync_probe=sync_yes)
    assert result["products"]["BTC-USD"]["eligible"] is False
    assert "request_incomplete" in result["products"]["BTC-USD"]["reasons"]


def test_second_run_for_same_boundary_refuses_before_any_request_and_preserves_original(tmp_path):
    run(tmp_path)
    out = tmp_path / "20261207T000000Z"
    before = {p.name: p.read_bytes() for p in out.iterdir()}
    clock = Clock(E + 10)
    get = Get(clock)
    with pytest.raises(FileExistsError):
        cap.monday_quote(tmp_path, get=get, clock=clock, sync_probe=sync_yes)
    assert get.calls == []
    assert {p.name: p.read_bytes() for p in out.iterdir()} == before


def test_cli_exit_codes_and_argument_isolation(tmp_path, monkeypatch, capsys):
    with pytest.raises(SystemExit):
        cap.main(["--monday-quote"])
    with pytest.raises(SystemExit):
        cap.main(["--monday-quote", "--capture", "--output-root", str(tmp_path)])
    monkeypatch.setattr(cap, "monday_quote", lambda root: (_ for _ in ()).throw(FileExistsError()))
    assert cap.main(["--monday-quote", "--output-root", str(tmp_path)]) == 3
    assert "boundary_already_observed" in capsys.readouterr().out


def test_clock_sync_probe_records_yes_no_and_unknown(monkeypatch):
    class Done:
        def __init__(self, out):
            self.returncode, self.stdout = 0, out
    for out, want in (("yes\n", True), ("no\n", False), ("", "UNKNOWN")):
        monkeypatch.setattr(cap.subprocess, "run", lambda *a, **k: Done(out))
        assert cap.clock_sync_probe()["synchronized"] == want
    def boom(*a, **k):
        raise FileNotFoundError()
    monkeypatch.setattr(cap.subprocess, "run", boom)
    probe = cap.clock_sync_probe()
    assert probe["synchronized"] == "UNKNOWN" and probe["error"] == "FileNotFoundError"


def test_existing_diagnostic_allowlist_unchanged_and_isolated_from_monday_urls():
    assert cap.URLS == {cap.BASE + "/products/" + p + s for p in cap.PRODUCTS
                        for s in ("", "/book?level=2", "/trades?limit=100")}
    assert cap.MONDAY_URLS == {BTC, ETH} and not (cap.MONDAY_URLS & cap.URLS)


def test_getters_enforce_their_own_allowlists(monkeypatch):
    class Opener:
        def open(self, *a, **k):
            pytest.fail("network")
    monkeypatch.setattr(cap.urllib.request, "build_opener", lambda *a: Opener())
    monkeypatch.setattr(cap.ssl.SSLContext, "load_verify_locations", lambda self, **k: None)
    diagnostic, monday = cap.public_getter(), cap.public_getter(urls=cap.MONDAY_URLS, cafile="/synthetic.pem")
    with pytest.raises(cap.Invalid):
        diagnostic(BTC, 5, 100, None)
    for url in (cap.BASE + "/products/BTC-USD/book?level=2", cap.BASE + "/products/BTC-USD/trades?limit=100",
                cap.BASE + "/products/SOL-USD/book?level=1"):
        with pytest.raises(cap.Invalid):
            monday(url, 5, 100, None)
