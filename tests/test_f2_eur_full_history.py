"""Offline tests for the F2 full-history mode of fetch_coinbase_listing_dates.py (synthetic data, no network)."""
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from scripts.research import fetch_coinbase_listing_dates as fetch

ROOT = Path(__file__).resolve().parents[1]
UNIVERSE = ROOT / "config" / "candidate_universe.yaml"
UNI_SHA = hashlib.sha256(UNIVERSE.read_bytes()).hexdigest()
TODAY = date(2026, 12, 2)
END = TODAY - timedelta(days=1)


def span(a, b):
    a, b = date.fromisoformat(a), date.fromisoformat(b)
    return [a + timedelta(days=i) for i in range((b - a).days + 1)]


PRODUCTS = [
    {"id": "BTC-EUR", "base_currency": "BTC", "quote_currency": "EUR", "status": "online", "trading_disabled": False},
    {"id": "ETH-EUR", "base_currency": "ETH", "quote_currency": "EUR", "status": "online", "trading_disabled": False},
    {"id": "SOL-EUR", "base_currency": "SOL", "quote_currency": "EUR", "status": "online", "trading_disabled": False},
    {"id": "BTC-USD", "base_currency": "BTC", "quote_currency": "USD", "status": "online"},
    {"id": "SHIB-EUR", "base_currency": "SHIB", "quote_currency": "EUR", "status": "online"},  # outside the mandate
]


class FakeCoinbase:
    def __init__(self, days, products=PRODUCTS, script=None, products_status=200):
        self.days, self.products, self.script = days, products, dict(script or {})
        self.products_status, self.urls = products_status, []

    def __call__(self, url):
        self.urls.append(url)
        if url == fetch.PRODUCTS_URL:
            if self.products_status != 200:
                return self.products_status, b"unavailable"
            return 200, json.dumps(self.products).encode()
        parsed = urlparse(url)
        product = parsed.path.split("/")[2]
        key = (product, len([u for u in self.urls if f"/products/{product}/" in u]))
        if key in self.script:
            return self.script[key]
        q = parse_qs(parsed.query)
        assert q["granularity"] == ["86400"]
        a = datetime.fromisoformat(q["start"][0].replace("Z", "+00:00")).date()
        b = datetime.fromisoformat(q["end"][0].replace("Z", "+00:00")).date()
        rows = [[int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp()), 1, 2, 1, 2, 10]
                for d in sorted(self.days.get(product, []), reverse=True) if a <= d <= b]
        return 200, json.dumps(rows).encode()


class Clock:
    def __init__(self):
        self.t = 0.0
        self.sleeps = []

    def clock(self):
        return self.t

    def sleep(self, s):
        self.sleeps.append(s)
        self.t += s


def run(tmp_path, fake, clock=None, **kw):
    clock = clock or Clock()
    argv = ["--universe", str(UNIVERSE), "--universe-sha256", UNI_SHA, "--output-dir", str(tmp_path / "out")]
    for k, v in kw.items():
        argv += ["--" + k.replace("_", "-"), str(v)]
    return fetch.main_full_history(argv, get=fake, sleep=clock.sleep, clock=clock.clock, today=TODAY), clock


DAYS = {"BTC-EUR": span("2015-04-23", END.isoformat()), "ETH-EUR": span("2017-06-01", END.isoformat()),
        "SOL-EUR": [d for d in span("2021-06-01", END.isoformat()) if not date(2022, 3, 1) <= d <= date(2022, 3, 3)]}


def test_mandate_bases_reads_the_25():
    bases = fetch.mandate_bases(UNIVERSE.read_text())
    assert len(bases) == 25 and bases[0] == "BTC" and "WIF" in bases and "MATIC" in bases and "POL" not in bases


def test_full_history_targets_and_coverage(tmp_path):
    summary, clock = run(tmp_path, FakeCoinbase(DAYS))
    out = tmp_path / "out"
    res = json.loads((out / "results.json").read_text())
    pl = res["products_list"]
    assert [t["id"] for t in pl["targets"]] == ["BTC-EUR", "ETH-EUR", "SOL-EUR"]  # SHIB-EUR and BTC-USD excluded
    assert pl["eur_products_returned"] == 4 and pl["products_returned"] == 5
    assert "XRP" in pl["bases_without_eur_product"] and "BTC" not in pl["bases_without_eur_product"]
    wins = fetch.windows_from(fetch.FULL_START, END)
    assert summary["requests_total"] == 1 + 3 * len(wins)
    btc = res["products"]["BTC-EUR"]
    assert (btc["first"], btc["last"], btc["missing_ranges"], btc["days"]) == (
        "2015-04-23", END.isoformat(), [], len(DAYS["BTC-EUR"]))
    assert res["products"]["SOL-EUR"]["missing_ranges"] == [["2022-03-01", "2022-03-03"]]
    assert res["end_day"] == END.isoformat()
    log = [json.loads(line) for line in (out / "requests.jsonl").read_text().splitlines()]
    assert [r["n"] for r in log] == list(range(1, len(log) + 1))
    assert log[0]["url"] == fetch.PRODUCTS_URL and log[0]["file"] == "raw/00001_products.json"
    for r in log:
        body = (out / r["file"]).read_bytes()
        assert hashlib.sha256(body).hexdigest() == r["sha256"] and len(body) == r["bytes"]
    assert all(s >= 0 for s in clock.sleeps)


def test_rate_limit_under_three_per_second(tmp_path):
    starts = []
    clock = Clock()
    fake = FakeCoinbase(DAYS)

    def get(url):
        starts.append(clock.t)
        return fake(url)
    run(tmp_path, get, clock=clock)
    assert all(b - a >= fetch.MIN_INTERVAL - 1e-9 for a, b in zip(starts, starts[1:]))


def test_products_list_is_one_request_no_retry_and_stops(tmp_path):
    fake = FakeCoinbase(DAYS, products_status=503)
    summary, _ = run(tmp_path, fake)
    assert fake.urls == [fetch.PRODUCTS_URL]
    assert summary["products_list_error"] == "products_list_http_503" and summary["requests_total"] == 1
    res = json.loads((tmp_path / "out" / "results.json").read_text())
    assert res["products"] == {}


def test_request_cap_counts_products_list_and_stops(tmp_path):
    summary, _ = run(tmp_path, FakeCoinbase(DAYS), max_requests=10)
    assert summary["requests_total"] == 10 and summary["stopped"] == "request_cap"
    assert not (tmp_path / "out" / "results.json").exists()


def test_owner_cap_cannot_be_raised(tmp_path):
    with pytest.raises(SystemExit):
        run(tmp_path, FakeCoinbase(DAYS), max_requests=501)


def test_resume_after_budget_does_not_repeat_products_list(tmp_path):
    fake = FakeCoinbase(DAYS)
    summary, clock = run(tmp_path, fake, budget_seconds=0)
    # as in Step B, the budget is checked before each product, so one product completes first
    assert summary["stopped"] == "budget" and summary["products_done"] == 1
    summary2, _ = run(tmp_path, fake)
    assert fake.urls.count(fetch.PRODUCTS_URL) == 1
    assert summary2["products_remaining"] == 0 and (tmp_path / "out" / "results.json").exists()


def test_products_list_logged_but_state_missing_refuses_repeat(tmp_path):
    fake = FakeCoinbase(DAYS)
    run(tmp_path, fake, budget_seconds=0)
    state_path = tmp_path / "out" / "state.json"
    state = json.loads(state_path.read_text())
    state["products_list"] = None
    state_path.write_text(json.dumps(state))
    with pytest.raises(SystemExit):
        run(tmp_path, fake)
    assert fake.urls.count(fetch.PRODUCTS_URL) == 1


def test_transient_candle_failure_retried_then_product_failed(tmp_path):
    script = {("ETH-EUR", 1): (503, b"x"), ("ETH-EUR", 2): (503, b"x"), ("ETH-EUR", 3): (503, b"x")}
    summary, _ = run(tmp_path, FakeCoinbase(DAYS, script=script))
    res = json.loads((tmp_path / "out" / "results.json").read_text())
    assert res["products"]["ETH-EUR"]["error"] == "http_503_after_retries"
    assert summary["failed"] == ["ETH-EUR"]
    assert res["products"]["BTC-EUR"]["error"] is None


def test_universe_pin_enforced(tmp_path):
    with pytest.raises(SystemExit):
        fetch.main_full_history(["--universe", str(UNIVERSE), "--universe-sha256", "0" * 64,
                                 "--output-dir", str(tmp_path / "out")], get=FakeCoinbase(DAYS), today=TODAY)


def test_nonempty_output_dir_refused(tmp_path):
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "x").write_text("x")
    with pytest.raises(SystemExit):
        run(tmp_path, FakeCoinbase(DAYS))


def test_windows_from_covers_range_contiguously():
    wins = fetch.windows_from(date(2015, 1, 1), END)
    assert wins[0][0] == date(2015, 1, 1) and wins[-1][1] == END
    assert all((b[0] - a[1]).days == 1 for a, b in zip(wins, wins[1:]))
    assert all((w[1] - w[0]).days <= fetch.WINDOW_DAYS - 1 for w in wins)


def test_existing_step_b_entry_unchanged():
    assert fetch.windows(date(2026, 10, 19))[0][0] == fetch.START == date(2018, 12, 15)


def test_interrupted_products_request_is_never_repeated(tmp_path):
    """Review B1: an interruption after the marker is written must not lead to a second /products request."""
    class Boom(Exception):
        pass
    calls = []

    def get(url):
        calls.append(url)
        raise Boom()
    with pytest.raises(Boom):
        run(tmp_path, get)
    fake = FakeCoinbase(DAYS)
    with pytest.raises(SystemExit):
        run(tmp_path, fake)
    assert calls == [fetch.PRODUCTS_URL] and fake.urls == []


def test_saved_but_unlogged_products_body_is_never_repeated(tmp_path):
    fake = FakeCoinbase(DAYS)
    out = tmp_path / "out"
    run(tmp_path, fake, max_requests=1)          # products request only, then cap
    (out / "requests.jsonl").write_text("")       # simulate a crash before the log line
    state = json.loads((out / "state.json").read_text())
    state["products_list"] = None
    state.pop("products_list_sent")
    (out / "state.json").write_text(json.dumps(state))
    with pytest.raises(SystemExit):
        run(tmp_path, fake)
    assert fake.urls.count(fetch.PRODUCTS_URL) == 1


def test_zero_cap_does_not_crash(tmp_path):
    summary, _ = run(tmp_path, FakeCoinbase(DAYS), max_requests=0)
    assert summary["stopped"] == "request_cap" and summary["requests_total"] == 0
