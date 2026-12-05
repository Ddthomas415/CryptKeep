"""Offline tests for the --quote / --bases option of the full-history mode (2026-12-05, 12-coin design).
Synthetic data, no network, and no configuration file is read."""
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from scripts.research import fetch_coinbase_listing_dates as fetch

TODAY = date(2026, 12, 5)
END = TODAY - timedelta(days=1)
START = "2019-01-01"


def span(a, b):
    a, b = date.fromisoformat(a), date.fromisoformat(b)
    return [a + timedelta(days=i) for i in range((b - a).days + 1)]


PRODUCTS = [
    {"id": "SUI-USD", "base_currency": "SUI", "quote_currency": "USD", "status": "online"},
    {"id": "PEPE-USD", "base_currency": "PEPE", "quote_currency": "USD", "status": "online"},
    {"id": "MATIC-USD", "base_currency": "MATIC", "quote_currency": "USD", "status": "delisted"},
    {"id": "BTC-USD", "base_currency": "BTC", "quote_currency": "USD", "status": "online"},  # not requested
    {"id": "SUI-USDT", "base_currency": "SUI", "quote_currency": "USDT", "status": "online"},  # other quote
    {"id": "BTC-EUR", "base_currency": "BTC", "quote_currency": "EUR", "status": "online"},
]
DAYS = {"SUI-USD": span("2023-05-18", END.isoformat()), "PEPE-USD": span("2024-11-13", END.isoformat()),
        "MATIC-USD": span("2021-03-11", "2025-10-14"), "BTC-EUR": span("2019-01-01", END.isoformat())}


class Fake:
    def __init__(self, products=PRODUCTS, days=DAYS):
        self.products, self.days, self.urls = products, days, []

    def __call__(self, url):
        self.urls.append(url)
        if url == fetch.PRODUCTS_URL:
            return 200, json.dumps(self.products).encode()
        parsed = urlparse(url)
        product = parsed.path.split("/")[2]
        q = parse_qs(parsed.query)
        a = datetime.fromisoformat(q["start"][0].replace("Z", "+00:00")).date()
        b = datetime.fromisoformat(q["end"][0].replace("Z", "+00:00")).date()
        rows = [[int(datetime(d.year, d.month, d.day, tzinfo=timezone.utc).timestamp()), 1, 2, 1, 2, 10]
                for d in sorted(self.days.get(product, []), reverse=True) if a <= d <= b]
        return 200, json.dumps(rows).encode()


class Clock:
    def __init__(self):
        self.t = 0.0

    def clock(self):
        return self.t

    def sleep(self, s):
        self.t += s


def run(out, fake, *extra):
    c = Clock()
    argv = ["--output-dir", str(out), "--start", START, *extra]
    return fetch.main_full_history(argv, get=fake, sleep=c.sleep, clock=c.clock, today=TODAY)


def test_usd_explicit_bases_targets_only_those_usd_products(tmp_path):
    fake = Fake()
    summary = run(tmp_path / "out", fake, "--bases", "SUI,PEPE,MATIC,XYZ", "--quote", "USD", "--max-requests", "150")
    res = json.loads((tmp_path / "out" / "results.json").read_text())
    pl = res["products_list"]
    assert [t["id"] for t in pl["targets"]] == ["MATIC-USD", "PEPE-USD", "SUI-USD"]
    assert pl["usd_products_returned"] == 4 and pl["bases_without_usd_product"] == ["XYZ"]
    assert "eur_products_returned" not in pl
    assert res["quote"] == "USD" and res["mandate_bases"] == ["SUI", "PEPE", "MATIC", "XYZ"]
    assert res["universe_sha256"] is None
    wins = fetch.windows_from(date.fromisoformat(START), END)
    assert summary["requests_total"] == 1 + 3 * len(wins) and summary["failed"] == []
    assert res["products"]["MATIC-USD"]["last"] == "2025-10-14"
    assert res["products"]["SUI-USD"]["first"] == "2023-05-18" and res["products"]["SUI-USD"]["missing_ranges"] == []
    assert not any("BTC-USD" in u or "SUI-USDT" in u or "BTC-EUR" in u for u in fake.urls)
    state = json.loads((tmp_path / "out" / "state.json").read_text())
    assert state["quote"] == "USD" and state["bases_source"] == "explicit --bases"
    for r in map(json.loads, (tmp_path / "out" / "requests.jsonl").read_text().splitlines()):
        assert hashlib.sha256((tmp_path / "out" / r["file"]).read_bytes()).hexdigest() == r["sha256"]


def test_twelve_coin_download_fits_the_150_request_cap():
    wins = fetch.windows_from(date.fromisoformat(START), END)
    assert 1 + 12 * len(wins) <= 150


def test_bases_mode_reads_no_file(tmp_path, monkeypatch):
    def refuse(self, *a, **k):
        if self.suffix in (".yaml", ".yml"):
            raise AssertionError("a configuration file was read")
        return original(self, *a, **k)
    original = Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", refuse)
    run(tmp_path / "out", Fake(), "--bases", "SUI", "--quote", "USD")


@pytest.mark.parametrize("extra", [
    (),                                                                      # neither
    ("--bases", "SUI", "--universe", "x.yaml", "--universe-sha256", "0" * 64),  # both
    ("--universe", "x.yaml"),                                                # universe without its hash
    ("--bases", "SUI", "--universe-sha256", "0" * 64),                       # hash without universe
])
def test_argument_combinations_refused(tmp_path, extra):
    with pytest.raises(SystemExit):
        run(tmp_path / "out", Fake(), *extra)


@pytest.mark.parametrize("bad", ["", "sui", "SUI,SUI", "S", "SUI,,PEPE", "SU-I", ",".join(f"C{i:02d}" for i in range(26))])
def test_invalid_bases_refused(tmp_path, bad):
    with pytest.raises(SystemExit):
        run(tmp_path / "out", Fake(), "--bases", bad, "--quote", "USD")


def test_quote_choices_limited(tmp_path):
    with pytest.raises(SystemExit):
        run(tmp_path / "out", Fake(), "--bases", "SUI", "--quote", "USDT")


def test_owner_cap_still_enforced_in_bases_mode(tmp_path):
    with pytest.raises(SystemExit):
        run(tmp_path / "out", Fake(), "--bases", "SUI", "--quote", "USD", "--max-requests", "501")


def test_resume_refuses_other_quote_or_bases(tmp_path):
    out = tmp_path / "out"
    first = run(out, Fake(), "--bases", "SUI,PEPE", "--quote", "USD", "--budget-seconds", "-1")
    assert first["stopped"] == "budget" and first["requests_total"] == 1
    for extra in (("--bases", "SUI,PEPE", "--quote", "EUR"), ("--bases", "SUI", "--quote", "USD")):
        with pytest.raises(SystemExit):
            run(out, Fake(), *extra)
    done = run(out, Fake(), "--bases", "SUI,PEPE", "--quote", "USD")
    assert done["products_remaining"] == 0 and done["failed"] == []
    assert sum(1 for u in json.loads((out / "state.json").read_text()) if u) > 0


def test_default_quote_is_eur_with_unchanged_key_names(tmp_path):
    run(tmp_path / "out", Fake(), "--bases", "BTC,SUI")
    pl = json.loads((tmp_path / "out" / "results.json").read_text())["products_list"]
    assert [t["id"] for t in pl["targets"]] == ["BTC-EUR"]
    assert pl["eur_products_returned"] == 1 and pl["bases_without_eur_product"] == ["SUI"]
