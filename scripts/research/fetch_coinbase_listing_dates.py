"""ENTR-CB-1 Step B: first and last daily candle for each Coinbase product in the frozen identity map.

Frozen preregistration (sha256 a7fb3662...), section 4, Step B: "find the first and last daily candle
by binary search over 300-candle windows (about 6 requests per product), at most 3 requests per
second. Raw responses saved and hashed; no other data downloaded."

Public Coinbase Exchange candle endpoint only, no credentials. Every response body is saved byte for
byte with its SHA256, HTTP status, URL and UTC send/receive times (requests.jsonl, one line per
request, append-only). Hard cap on total requests; at most 3 requests per second; resumable across
invocations (state.json, written atomically) with a per-invocation time budget so each invocation
fits a short shell call. results.json is written once, only when every product is done.

Windows: 300 daily buckets each, start T00:00:00Z to (start + 299 days) T00:00:00Z, the form Step A
showed returns 300 candles with both end days included (research/coinbase_listing_probe_20261019,
requests 04, 10, 11). Windows run back to back from 2018-12-15 to the first invocation's UTC date.

Search per product:
- last: step back from the newest window until a window has candles ("anchor"); its latest candle
  is the last candle. Exact even if trading had gaps.
- first: binary search over windows 0..anchor for the earliest window with candles; its earliest
  candle is the first candle. Exact if the product traded at least once in every window between
  listing and the anchor. KNOWN LIMIT: a trading gap covering a whole 300-day window after listing
  can make the search return a later first date; every window queried and its candle count is
  recorded so this can be checked.
- first == 2018-12-15 means "on or before 2018-12-15" (flag first_at_search_start).
Retries: network error, HTTP 429 or 5xx are retried up to twice (2 s, then 6 s); each attempt is a
logged, counted request. Any other non-200 status, or a body that is not a JSON list, marks the
product as failed; the listing builder turns a failed product into "unknown".
"""
import argparse
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import time
import urllib.error
import urllib.request

BASE = "https://api.exchange.coinbase.com"
START = date(2018, 12, 15)
WINDOW_DAYS = 300
MIN_INTERVAL = 0.34  # seconds between request starts: under 3 per second
RETRY_WAITS = (2.0, 6.0)
SCHEMA_STATE = "entr-cb1-stepB-fetch-state-v1"
SCHEMA_RESULTS = "entr-cb1-stepB-candle-dates-v1"


def now():
    return datetime.now(timezone.utc).isoformat()


def windows(end_day):
    out, start = [], START
    while start <= end_day:
        out.append((start, min(start + timedelta(days=WINDOW_DAYS - 1), end_day)))
        start += timedelta(days=WINDOW_DAYS)
    return out


def candle_url(product, win):
    return (f"{BASE}/products/{product}/candles?granularity=86400"
            f"&start={win[0].isoformat()}T00:00:00Z&end={win[1].isoformat()}T00:00:00Z")


def http_get(url):
    request = urllib.request.Request(url, headers={"User-Agent": "cryptkeep-research-stepB/1",
                                                   "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return None, f"NETWORK_ERROR: {error}".encode()


class RequestCapReached(RuntimeError):
    pass


class ProductFailed(RuntimeError):
    pass


def write_json_atomic(path, doc):
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w") as stream:
        json.dump(doc, stream, indent=2, sort_keys=True)
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(tmp, path)


class Fetcher:
    def __init__(self, out, state, max_requests, get=http_get, sleep=time.sleep, clock=time.monotonic):
        self.out, self.state, self.max_requests = out, state, max_requests
        self.get, self.sleep, self.clock = get, sleep, clock
        self.last_start = None

    def _one(self, product, win):
        if self.state["requests"] >= self.max_requests:
            raise RequestCapReached(f"request cap {self.max_requests} reached")
        if self.last_start is not None:
            wait = MIN_INTERVAL - (self.clock() - self.last_start)
            if wait > 0:
                self.sleep(wait)
        self.last_start = self.clock()
        self.state["requests"] += 1
        n = self.state["requests"]
        url = candle_url(product, win)
        sent = now()
        status, body = self.get(url)
        name = f"{n:05d}_{product}_{win[0].isoformat()}.json"
        with open(self.out / "raw" / name, "xb") as stream:
            stream.write(body)
        record = {"n": n, "product": product, "window": [win[0].isoformat(), win[1].isoformat()],
                  "url": url, "http_status": status, "sent_utc": sent, "received_utc": now(),
                  "file": "raw/" + name, "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}
        with open(self.out / "requests.jsonl", "a") as log:
            log.write(json.dumps(record, sort_keys=True) + "\n")
        return status, body

    def window_days(self, product, win, trail):
        """Sorted candle days in one window; retries transient failures; raises ProductFailed."""
        for attempt in range(len(RETRY_WAITS) + 1):
            status, body = self._one(product, win)
            if status is None or status == 429 or (status is not None and status >= 500):
                if attempt < len(RETRY_WAITS):
                    self.sleep(RETRY_WAITS[attempt])
                    continue
                raise ProductFailed(f"http_{status}_after_retries")
            if status != 200:
                raise ProductFailed(f"http_{status}")
            try:
                rows = json.loads(body)
                if not isinstance(rows, list) or not all(isinstance(r, list) and r for r in rows):
                    raise ValueError("not a list of candle rows")
                days = sorted(datetime.fromtimestamp(int(r[0]), timezone.utc).date() for r in rows)
            except (ValueError, TypeError, OverflowError, OSError):
                raise ProductFailed("bad_body")
            if any(d < win[0] or d > win[1] for d in days):
                raise ProductFailed("candle_outside_window")
            trail.append([win[0].isoformat(), len(days)])
            return days
        raise AssertionError("unreachable")

    def product(self, product, wins):
        """{first, last, first_at_search_start, windows_queried, error} for one product."""
        trail = []
        try:
            anchor, last_days = None, []
            for k in range(len(wins) - 1, -1, -1):
                days = self.window_days(product, wins[k], trail)
                if days:
                    anchor, last_days = k, days
                    break
            if anchor is None:
                return {"first": None, "last": None, "first_at_search_start": False,
                        "windows_queried": trail, "error": None}
            lo, hi, first_days = 0, anchor, last_days
            while lo < hi:
                mid = (lo + hi) // 2
                days = self.window_days(product, wins[mid], trail)
                if days:
                    hi, first_days = mid, days
                else:
                    lo = mid + 1
        except ProductFailed as failure:
            return {"first": None, "last": None, "first_at_search_start": False,
                    "windows_queried": trail, "error": str(failure)}
        return {"first": first_days[0].isoformat(), "last": last_days[-1].isoformat(),
                "first_at_search_start": first_days[0] == START, "windows_queried": trail, "error": None}


def target_products(identity_map, products):
    """Products to fetch: every USD/USDC/USDT product of every mapped record, with /products status."""
    status = {p["id"]: p["status"] for p in products}
    todo = sorted({p["id"] for r in identity_map["records"].values() if r["status"] == "mapped"
                   for p in r["products"]})
    missing = [p for p in todo if p not in status]
    if missing:
        raise SystemExit(f"products missing from /products: {missing}")
    return todo, {p: status[p] for p in todo}


def logged_request_count(out):
    path = out / "requests.jsonl"
    if not path.exists():
        return 0
    lines = path.read_text().splitlines()
    for i, line in enumerate(lines, 1):
        if json.loads(line)["n"] != i:
            raise SystemExit("requests.jsonl is not a contiguous log")
    return len(lines)


def main(argv=None, get=http_get, sleep=time.sleep, clock=time.monotonic, today=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--map", type=Path, required=True)
    parser.add_argument("--map-sha256", required=True)
    parser.add_argument("--products", type=Path, required=True)
    parser.add_argument("--products-sha256", required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--max-requests", type=int, default=1600)
    parser.add_argument("--budget-seconds", type=float, default=120)
    args = parser.parse_args(argv)
    began = clock()
    for path, expected in ((args.map, args.map_sha256), (args.products, args.products_sha256)):
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise SystemExit(f"pinned input changed or unexpected: {path}")
    out = args.output_dir
    state_path = out / "state.json"
    if state_path.exists():
        state = json.loads(state_path.read_text())
        if (state.get("schema") != SCHEMA_STATE or state["map_sha256"] != args.map_sha256
                or state["products_sha256"] != args.products_sha256):
            raise SystemExit("state.json does not match the pinned inputs")
    else:
        out.mkdir(parents=True, exist_ok=True)
        if any(out.iterdir()):
            raise SystemExit("output directory is not empty and has no state.json")
        (out / "raw").mkdir()
        todo, status = target_products(json.loads(args.map.read_bytes()), json.loads(args.products.read_bytes()))
        end_day = today or datetime.now(timezone.utc).date()
        state = {"schema": SCHEMA_STATE, "end_day": end_day.isoformat(), "search_start": START.isoformat(),
                 "window_days": WINDOW_DAYS, "map_sha256": args.map_sha256,
                 "products_sha256": args.products_sha256, "max_requests": args.max_requests,
                 "requests": 0, "todo": todo, "product_status": status, "done": {}, "started_utc": now()}
        write_json_atomic(state_path, state)
    state["requests"] = logged_request_count(out)  # the log, not state.json, is the count of record
    for raw in sorted((out / "raw").iterdir()):  # body saved but process stopped before its log line
        if raw.name[:5].isdigit() and int(raw.name[:5]) > state["requests"]:
            raw.rename(raw.with_name("unlogged_" + raw.name))
            state.setdefault("unlogged_files", []).append("raw/unlogged_" + raw.name)
    wins = windows(date.fromisoformat(state["end_day"]))
    fetcher = Fetcher(out, state, args.max_requests, get=get, sleep=sleep, clock=clock)
    stopped = None
    try:
        for product in state["todo"]:
            if product in state["done"]:
                continue
            if clock() - began > args.budget_seconds:
                stopped = "budget"
                break
            result = fetcher.product(product, wins)
            result["product_status"] = state["product_status"][product]
            state["done"][product] = result
            write_json_atomic(state_path, state)
    except RequestCapReached:
        stopped = "request_cap"
    finally:
        write_json_atomic(state_path, state)
    remaining = [p for p in state["todo"] if p not in state["done"]]
    if not remaining and not (out / "results.json").exists():
        doc = {"schema": SCHEMA_RESULTS, "end_day": state["end_day"], "search_start": state["search_start"],
               "window_days": state["window_days"], "map_sha256": state["map_sha256"],
               "products_sha256": state["products_sha256"], "requests": state["requests"],
               "products": state["done"], "written_utc": now()}
        with open(out / "results.json", "x") as stream:
            json.dump(doc, stream, indent=2, sort_keys=True)
    summary = {"requests_total": state["requests"], "products_done": len(state["done"]),
               "products_remaining": len(remaining), "stopped": stopped,
               "failed": sorted(p for p, r in state["done"].items() if r["error"])}
    print(json.dumps(summary))
    return summary



# ---------------------------------------------------------------------------------------------------------------
# Owner exception F2 (2026-12-02): one-time full daily history for the Coinbase EUR products of the 25-symbol mandate.
# Additive only: everything above is unchanged. Same rate limit, retry rule, raw saving, append-only request log,
# request cap and resumable state as Step B. One products-list request (no retry), then every 300-day window from
# --start to the last completed UTC day for each target product. No screening or derived returns.
PRODUCTS_URL = f"{BASE}/products"
QUOTE = "EUR"
FULL_START = date(2015, 1, 1)
SCHEMA_FULL_STATE = "f2-eur-daily-full-history-state-v1"
SCHEMA_FULL_RESULTS = "f2-eur-daily-full-history-v1"
PRODUCT_FIELDS = ("id", "base_currency", "quote_currency", "status", "status_message", "trading_disabled",
                  "cancel_only", "post_only", "limit_only", "auction_mode", "base_increment", "quote_increment",
                  "min_market_funds")


def windows_from(start, end_day):
    out = []
    while start <= end_day:
        out.append((start, min(start + timedelta(days=WINDOW_DAYS - 1), end_day)))
        start += timedelta(days=WINDOW_DAYS)
    return out


def mandate_bases(text):
    """Base symbols of the 25-symbol supported universe: the tier1, tier2 and watchlist lists under `universe:`."""
    bases, section, tier = [], None, None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip()
        if not line.strip():
            continue
        if not line.startswith(" "):
            section, tier = line.rstrip(":").strip(), None
            continue
        if section != "universe":
            continue
        stripped = line.strip()
        if stripped.endswith(":"):
            tier = stripped[:-1]
        elif stripped.startswith("- ") and tier in ("tier1", "tier2", "watchlist"):
            bases.append(stripped[2:].strip().split("/")[0])
    if len(bases) != 25 or len(set(bases)) != 25:
        raise SystemExit(f"universe file does not hold 25 distinct symbols: {bases}")
    return bases


def explicit_bases(text):
    """Quote-currency option (2026-12-05, 12-coin design): an explicit comma-separated base list, used instead of
    reading the universe file. 1 to 25 distinct upper-case symbols of 2 to 10 letters or digits."""
    bases = [b.strip() for b in text.split(",")]
    if not 1 <= len(bases) <= 25 or len(set(bases)) != len(bases) or not all(
            2 <= len(b) <= 10 and b.isascii() and b.isalnum() and b == b.upper() for b in bases):
        raise SystemExit(f"--bases must be 1-25 distinct upper-case symbols: {text!r}")
    return bases


def missing_ranges(days):
    """Calendar days absent between the first and last candle day, as [start, end] ranges."""
    out = []
    for a, b in zip(days, days[1:]):
        if (b - a).days > 1:
            out.append([(a + timedelta(days=1)).isoformat(), (b - timedelta(days=1)).isoformat()])
    return out


class FullHistoryFetcher(Fetcher):
    def products_list(self):
        """Exactly one GET /products (no retry), logged and saved like every candle request."""
        if self.state["requests"] >= self.max_requests:
            raise RequestCapReached(f"request cap {self.max_requests} reached")
        self.last_start = self.clock()
        self.state["requests"] += 1
        n = self.state["requests"]
        sent = now()
        status, body = self.get(PRODUCTS_URL)
        name = f"{n:05d}_products.json"
        with open(self.out / "raw" / name, "xb") as stream:
            stream.write(body)
        record = {"n": n, "product": None, "window": None, "url": PRODUCTS_URL, "http_status": status,
                  "sent_utc": sent, "received_utc": now(), "file": "raw/" + name, "bytes": len(body),
                  "sha256": hashlib.sha256(body).hexdigest()}
        with open(self.out / "requests.jsonl", "a") as log:
            log.write(json.dumps(record, sort_keys=True) + "\n")
        if status != 200:
            raise ProductFailed(f"products_list_http_{status}")
        try:
            rows = json.loads(body)
            if not isinstance(rows, list) or not all(isinstance(r, dict) and isinstance(r.get("id"), str)
                                                      for r in rows):
                raise ValueError("not a list of products")
        except ValueError:
            raise ProductFailed("products_list_bad_body")
        return rows

    def full(self, product, wins):
        """Every window for one product: candle days, first, last, missing ranges, per-window counts."""
        trail, days = [], []
        try:
            for win in wins:
                days.extend(self.window_days(product, win, trail))
        except ProductFailed as failure:
            return {"first": None, "last": None, "days": len(days), "duplicate_days": None, "missing_ranges": None,
                    "windows_queried": trail, "error": str(failure)}
        days = sorted(days)
        duplicates = len(days) - len(set(days))
        days = sorted(set(days))
        return {"first": days[0].isoformat() if days else None, "last": days[-1].isoformat() if days else None,
                "days": len(days), "duplicate_days": duplicates, "missing_ranges": missing_ranges(days),
                "windows_queried": trail, "error": None}


def main_full_history(argv=None, get=http_get, sleep=time.sleep, clock=time.monotonic, today=None):
    parser = argparse.ArgumentParser(description="F2: full daily EUR history for the 25-symbol mandate")
    parser.add_argument("--universe", type=Path)
    parser.add_argument("--universe-sha256")
    parser.add_argument("--bases", help="comma-separated base symbols, instead of --universe (no file is read)")
    parser.add_argument("--quote", choices=("EUR", "USD"), default=QUOTE)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--max-requests", type=int, default=500)
    parser.add_argument("--budget-seconds", type=float, default=120)
    parser.add_argument("--start", default=FULL_START.isoformat())
    args = parser.parse_args(argv)
    if args.max_requests > 500:
        raise SystemExit("owner cap: at most 500 requests")
    if (args.bases is None) == (args.universe is None) or (args.universe is None) != (args.universe_sha256 is None):
        raise SystemExit("give either --universe with --universe-sha256, or --bases")
    quote = args.quote
    began = clock()
    if args.bases is not None:
        bases = explicit_bases(args.bases)
    else:
        universe_bytes = args.universe.read_bytes()
        if hashlib.sha256(universe_bytes).hexdigest() != args.universe_sha256:
            raise SystemExit(f"pinned input changed or unexpected: {args.universe}")
        bases = mandate_bases(universe_bytes.decode())
    out = args.output_dir
    state_path = out / "state.json"
    if state_path.exists():
        state = json.loads(state_path.read_text())
        if (state.get("schema") != SCHEMA_FULL_STATE or state["universe_sha256"] != args.universe_sha256
                or state.get("quote", QUOTE) != quote or state["mandate_bases"] != bases):
            raise SystemExit("state.json does not match the pinned inputs")
    else:
        out.mkdir(parents=True, exist_ok=True)
        if any(out.iterdir()):
            raise SystemExit("output directory is not empty and has no state.json")
        (out / "raw").mkdir()
        end_day = (today or datetime.now(timezone.utc).date()) - timedelta(days=1)  # last completed UTC day
        state = {"schema": SCHEMA_FULL_STATE, "quote": quote, "end_day": end_day.isoformat(),
                 "start": date.fromisoformat(args.start).isoformat(), "window_days": WINDOW_DAYS,
                 "universe_sha256": args.universe_sha256, "mandate_bases": bases,
                 "max_requests": args.max_requests, "requests": 0, "products_list": None, "todo": None,
                 "done": {}, "started_utc": now()}
        if args.bases is not None:
            state["bases_source"] = "explicit --bases"
        write_json_atomic(state_path, state)
    state["requests"] = logged_request_count(out)
    for raw in sorted((out / "raw").iterdir()):
        if raw.name[:5].isdigit() and int(raw.name[:5]) > state["requests"]:
            raw.rename(raw.with_name("unlogged_" + raw.name))
            state.setdefault("unlogged_files", []).append("raw/unlogged_" + raw.name)
    fetcher = FullHistoryFetcher(out, state, args.max_requests, get=get, sleep=sleep, clock=clock)
    stopped = None
    try:
        if state["products_list"] is None:
            if (state["requests"] > 0 or state.get("products_list_sent")
                    or any("products" in f.name for f in (out / "raw").iterdir())):
                raise SystemExit("products list already requested without a recorded result; not repeating it")
            state["products_list_sent"] = now()  # durable marker before the one request is sent
            write_json_atomic(state_path, state)
            try:
                rows = fetcher.products_list()
            except ProductFailed as failure:
                state["products_list"] = {"error": str(failure)}
                state["todo"] = []
                rows = None
            if rows is not None:
                eur = [r for r in rows if r.get("quote_currency") == quote and r.get("base_currency") in bases]
                q = quote.lower()  # key names for EUR are unchanged from 2026-12-02
                state["products_list"] = {
                    "error": None, "products_returned": len(rows),
                    f"{q}_products_returned": sum(1 for r in rows if r.get("quote_currency") == quote),
                    "targets": sorted(({k: r.get(k) for k in PRODUCT_FIELDS} for r in eur), key=lambda r: r["id"]),
                    f"bases_without_{q}_product": sorted(set(bases) - {r["base_currency"] for r in eur})}
                state["todo"] = sorted(r["id"] for r in eur)
            write_json_atomic(state_path, state)
        wins = windows_from(date.fromisoformat(state["start"]), date.fromisoformat(state["end_day"]))
        for product in state["todo"] or []:
            if product in state["done"]:
                continue
            if clock() - began > args.budget_seconds:
                stopped = "budget"
                break
            state["done"][product] = fetcher.full(product, wins)
            write_json_atomic(state_path, state)
    except RequestCapReached:
        stopped = "request_cap"
    finally:
        write_json_atomic(state_path, state)
    remaining = [p for p in (state["todo"] or []) if p not in state["done"]]
    if state["todo"] is not None and not remaining and not (out / "results.json").exists():
        doc = {"schema": SCHEMA_FULL_RESULTS, "quote": state["quote"], "start": state["start"], "end_day": state["end_day"],
               "window_days": WINDOW_DAYS, "universe_sha256": state["universe_sha256"],
               "mandate_bases": state["mandate_bases"], "requests": state["requests"],
               "products_list": state["products_list"], "products": state["done"], "written_utc": now()}
        with open(out / "results.json", "x") as stream:
            json.dump(doc, stream, indent=2, sort_keys=True)
    summary = {"requests_total": state["requests"], "products_done": len(state["done"]),
               "products_remaining": len(remaining), "stopped": stopped,
               "products_list_error": (state["products_list"] or {}).get("error"),
               "failed": sorted(p for p, r in state["done"].items() if r["error"])}
    print(json.dumps(summary))
    return summary


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["full-history"]:
        main_full_history(sys.argv[2:])
    else:
        main()
