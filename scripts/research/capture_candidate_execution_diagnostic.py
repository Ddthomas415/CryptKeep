"""Offline by default. Public diagnostic, not orders, E1 qualification or fill evidence.

Live use requires a separately authorized parent enforcing a 75-second process
deadline. Socket timeouts and local deadline checks are cooperative, not that bound.
"""
import argparse
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_FLOOR
from email.utils import parsedate_to_datetime
import hashlib
import json
import math
from pathlib import Path
import ssl
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request

BASE = "https://api.exchange.coinbase.com"
PRODUCTS = ("BTC-USD", "ETH-USD")
PER_BODY, TOTAL_BODY, MAX_GETS = 1 << 20, 10 << 20, 10
FLAGS = ("trading_disabled", "cancel_only", "post_only", "limit_only", "auction_mode")
HEADERS = ("date", "content-type", "cb-before", "cb-after", "age", "cache-control",
           "expires", "last-modified", "via", "cf-cache-status", "x-cache")
URLS = {BASE + "/products/" + p + suffix for p in PRODUCTS
        for suffix in ("", "/book?level=2", "/trades?limit=100")}
# v3.3 section 4a Monday mode only: exactly these two level-1 books; the diagnostic's URLS are unchanged.
MONDAY_URLS = frozenset(BASE + "/products/" + p + "/book?level=1" for p in PRODUCTS)
MONDAY_WINDOW_SECONDS, MONDAY_SOURCE_MAX_AGE_SECONDS, MONDAY_BODY = 60, 10, 64 << 10
SYSTEM_CA_BUNDLE = "/etc/ssl/certs/ca-certificates.crt"


class Invalid(ValueError):
    pass


def public_headers(headers):
    return {k.lower(): v[:256] for k, v in headers.items()
            if isinstance(k, str) and k.lower() in HEADERS and isinstance(v, str)}


def utc_seconds(value):
    if not isinstance(value, str):
        return None
    try:
        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.utcoffset() != timezone.utc.utcoffset(stamp):
            return None
        return stamp.timestamp()
    except (ValueError, OverflowError, OSError):
        return None


def response_freshness(record, source_time=None):
    headers = public_headers(record.get("headers", {}))
    requested, received = [utc_seconds(record.get(k)) for k in ("request_utc", "receipt_utc")]
    source = utc_seconds(source_time)
    issues, date_seconds, age = [], None, headers.get("age")
    try:
        parsed = parsedate_to_datetime(headers.get("date", ""))
        if parsed.utcoffset() != timezone.utc.utcoffset(parsed):
            raise ValueError()
        date_seconds = parsed.timestamp()
    except (ValueError, TypeError, OverflowError, OSError):
        issues.append("http_date_missing_or_invalid")
    if age is None or not age.isascii() or not age.isdecimal():
        age = None
        issues.append("age_missing_or_invalid")
    else:
        age = int(age)
    if source is None:
        issues.append("source_time_missing_or_invalid")
    elif received is not None and source > received:
        issues.append("source_time_after_receipt")
    wall = received - requested if received is not None and requested is not None else None
    duration = record.get("duration_seconds")
    if type(duration) not in (int, float) or not math.isfinite(duration) or duration < 0:
        duration = None
    if wall is None or wall < 0:
        issues.append("invalid_local_time_order")
    return {"clock_alignment": "UNVERIFIED", "freshness_qualification": "UNVERIFIED",
            "reported_age_seconds": age,
            "http_date_minus_receipt_seconds": date_seconds - received if date_seconds is not None and received is not None else None,
            "source_time_minus_receipt_seconds": source - received if source is not None and received is not None else None,
            "local_wall_elapsed_seconds": wall,
            "wall_minus_monotonic_seconds": wall - duration if wall is not None and duration is not None else None,
            "issues": issues, "meaning": "reported timestamp differences; not calibrated age or network latency"}


def trade_window_diagnostics(prints, interval):
    result = {"interval_coverage": "UNVERIFIED", "source_clock_alignment": "UNVERIFIED",
              "page_count": 1, "row_count": len(prints) if isinstance(prints, list) else None,
              "invalid_timestamp_rows": 0, "duplicate_id_rows": 0, "conflicting_id_rows": 0,
              "in_window_prints": None, "returned_range_reaches_start": None,
              "returned_range_reaches_end": None, "oldest_returned_time": None,
              "newest_returned_time": None, "issues": [],
              "meaning": "returned timestamp range only; no complete-tape or freshness claim"}
    if not isinstance(prints, list):
        result["issues"].append("invalid_trade_page")
        return result
    if len(prints) > 100:
        result["issues"].append("trade_page_over_limit")
    times, ids = [], {}
    for row in prints[:100]:
        stamp = utc_seconds(row.get("time")) if isinstance(row, dict) else None
        if stamp is None:
            result["invalid_timestamp_rows"] += 1
        else:
            times.append(stamp)
        if isinstance(row, dict) and type(row.get("trade_id")) is int:
            identity = row["trade_id"]
            signature = tuple(row.get(k) for k in ("time", "price", "size", "side"))
            if identity in ids:
                result["duplicate_id_rows"] += 1
                result["conflicting_id_rows"] += signature != ids[identity]
            else:
                ids[identity] = signature
    if len(interval) != 2 or any(type(t) not in (int, float) or not math.isfinite(t) for t in interval) or interval[0] > interval[1]:
        result["issues"].append("invalid_local_window")
        return result
    start, end = interval
    result["in_window_prints"] = sum(start <= t <= end for t in times)
    if times:
        oldest, newest = min(times), max(times)
        result.update(oldest_returned_time=datetime.fromtimestamp(oldest, timezone.utc).isoformat(),
                      newest_returned_time=datetime.fromtimestamp(newest, timezone.utc).isoformat(),
                      returned_range_reaches_start=oldest <= start,
                      returned_range_reaches_end=newest >= end)
        if newest < start:
            result["issues"].append("newest_before_window_start")
        if oldest > start:
            result["issues"].append("returned_range_does_not_reach_start")
        if newest < end:
            result["issues"].append("returned_range_does_not_reach_end")
    else:
        result["issues"].append("no_valid_trade_timestamps")
    return result


def positive(value):
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        raise Invalid("invalid_number")
    try:
        value = float(value)
    except (ValueError, OverflowError):
        raise Invalid("invalid_number") from None
    if not math.isfinite(value) or value <= 0:
        raise Invalid("invalid_number")
    return value


def metadata(value, product):
    if not isinstance(value, dict) or any(value.get(k) != v for k, v in (
            ("id", product), ("base_currency", product[:-4]), ("quote_currency", "USD"))):
        raise Invalid("metadata_identity")
    status = value.get("status")
    known = status in ("online", "offline", "internal", "delisted") and all(
        type(value.get(k)) is bool for k in FLAGS)
    return {"status": status if status in ("online", "offline", "internal", "delisted") else "UNKNOWN",
            "eligibility": (status == "online" and not any(value.get(k) is True for k in FLAGS)) if known else None,
            "eligibility_basis": "declared_online_and_all_modes_known; not order acceptance",
            "product_rules": {k: value.get(k) for k in ("base_increment", "quote_increment", "min_market_funds")},
            "flags": {k: value.get(k) if type(value.get(k)) is bool else None for k in FLAGS}}


def book(value):
    if not isinstance(value, dict) or value.get("auction_mode") not in (None, False) or (
            "auction_mode" in value and type(value["auction_mode"]) is not bool):
        raise Invalid("auction_or_invalid_book")
    if value.get("auction"):
        raise Invalid("auction_or_invalid_book")
    result = {}
    for side in ("bids", "asks"):
        rows = value.get(side)
        if not isinstance(rows, list) or not rows:
            raise Invalid("missing_book_side")
        levels = []
        for row in rows:
            if not isinstance(row, list) or len(row) != 3 or type(row[2]) is not int or row[2] <= 0:
                raise Invalid("invalid_book_level")
            levels.append((positive(row[0]), positive(row[1])))
        if len({p for p, _ in levels}) != len(levels):
            raise Invalid("duplicate_book_price")
        result[side] = sorted(levels, reverse=side == "bids")
    bid, ask = result["bids"][0][0], result["asks"][0][0]
    if bid >= ask:
        raise Invalid("crossed_or_locked_book")
    mid = bid + (ask - bid) / 2
    depth = {side: sum(p * q for p, q in result[side] if abs(p / mid - 1) <= .001)
             for side in ("bids", "asks")}
    if not all(math.isfinite(v) for v in depth.values()):
        raise Invalid("nonfinite_depth")
    return {**result, "mid": mid, "spread_bps": (ask - bid) / mid * 10000,
            "half_spread_fraction": (ask - bid) / (2 * mid),
            "auction_mode": value.get("auction_mode"),
            "source_time": value.get("time") if isinstance(value.get("time"), str) else None,
            "sequence": value.get("sequence") if type(value.get("sequence")) is int else None,
            "visible_usd_within_10bps_of_mid": depth}


def walk(levels, qty):
    qty = positive(qty)
    remaining, gross = qty, 0.0
    for price, size in levels:
        take = min(remaining, size)
        gross += price * take
        remaining -= take
        if remaining <= 0:
            break
    if remaining > 0 or not math.isfinite(gross):
        raise Invalid("insufficient_visible_depth")
    return gross


def cost(gross, qty, reference_mid, side, fee):
    gross, qty, reference_mid = positive(gross), positive(qty), positive(reference_mid)
    if side not in ("buy", "sell") or isinstance(fee, bool) or not isinstance(fee, (float, int)) or not 0 <= fee < 1:
        raise Invalid("invalid_model_cost_inputs")
    reference = qty * reference_mid
    price_cost = (gross - reference) * (1 if side == "buy" else -1)
    fees = gross * fee
    if not all(math.isfinite(v) for v in (gross, reference, price_cost, fees)) or reference <= 0:
        raise Invalid("nonfinite_model_cost")
    return {"gross_notional_usd": gross, "price_cost_usd": price_cost, "fee_usd": fees,
            "total_cost_usd": price_cost + fees, "cost_bps": (price_cost + fees) / reference * 10000}


def analyse(meta, books, prints, interval):
    if meta["eligibility"] is not True:
        raise Invalid("ineligible_or_unknown_metadata")
    t0, arrival, final = books
    rules = meta["product_rules"]
    try:
        increment, tick, minimum = [Decimal(str(positive(rules[k]))) for k in
                                    ("base_increment", "quote_increment", "min_market_funds")]
        quantity = (Decimal(500) / Decimal(str(t0["mid"])) / increment).to_integral_value(rounding=ROUND_FLOOR) * increment
    except (ArithmeticError, KeyError):
        raise Invalid("unknown_product_rules") from None
    qty, models = positive(str(quantity)), {}
    if quantity * Decimal(str(t0["mid"])) < minimum:
        raise Invalid("below_product_minimum")
    for side, take_side, rest_side in (("buy", "asks", "bids"), ("sell", "bids", "asks")):
        limit = t0[rest_side][0][0]
        if Decimal(str(limit)) % tick:
            raise Invalid("off_tick_limit")
        resting = limit < arrival["asks"][0][0] if side == "buy" else limit > arrival["bids"][0][0]
        immediate = cost(walk(arrival[take_side], qty), qty, t0["mid"], side, .005)
        fallback = cost(walk(final[take_side], qty), qty, t0["mid"], side, .005)
        notionals = [immediate["gross_notional_usd"], fallback["gross_notional_usd"]]
        if resting:
            notionals.append(limit * qty)
        if any(Decimal(str(notional)) < minimum for notional in notionals):
            raise Invalid("execution_below_product_minimum")
        models[side] = {"qty_base": qty, "t0_limit": limit, "maker_non_crossing_at_arrival": resting,
                       "maker_eligibility": "CONDITIONAL_NOT_FILL_PROOF" if resting else "HYPOTHETICAL_POST_ONLY_REJECTION",
                       "arrival_taker": immediate, "no_maker_fill_final_taker": fallback,
                       "optimistic_full_maker": cost(limit * qty, qty, t0["mid"], side, .0025) if resting else None,
                       "observed_trade_through": "NOT_INFERRED_WITH_UNVERIFIED_SOURCE_CLOCK_ALIGNMENT"}
    if not isinstance(prints, list) or not 0 < len(prints) <= 100:
        raise Invalid("missing_or_invalid_trade_page")
    prices, ids, selected = [], set(), []
    for row in prints:
        if not isinstance(row, dict) or row.get("side") not in ("buy", "sell") or type(row.get("trade_id")) is not int:
            raise Invalid("invalid_trade")
        if row["trade_id"] in ids:
            raise Invalid("duplicate_trade")
        ids.add(row["trade_id"])
        p, _ = positive(row.get("price")), positive(row.get("size"))
        if not isinstance(row.get("time"), str):
            raise Invalid("invalid_trade_time")
        try:
            stamp = datetime.fromisoformat(row["time"].replace("Z", "+00:00"))
        except ValueError:
            raise Invalid("invalid_trade_time") from None
        if stamp.utcoffset() != timezone.utc.utcoffset(stamp):
            raise Invalid("trade_time_not_utc")
        if interval[0] <= stamp.timestamp() <= interval[1]:
            prices.append(p)
            selected.append({"trade_id": row["trade_id"], "time": stamp.isoformat(),
                             "price": p, "size": positive(row["size"]), "maker_side": row["side"]})
    if not prices:
        raise Invalid("no_reported_trades_in_local_window")
    mean = statistics.mean(prices)
    return {"status": "COMPLETE", "metadata": meta, "books": books, "reference_usd": 500,
            "hypothetical_models": models, "maker_fee_bps": 25, "taker_fee_bps": 50,
            "fees_provisional_not_account_verified": True,
            "assumptions": ["maker fractions 0 and 1 are assumptions, not probabilities",
                            "maker best case ignores queue, cancellations and intervening book changes",
                            "visible depth is not guaranteed; basic increments/minimum only, not full order validation"],
            "mid_move_t0_arrival_bps": (arrival["mid"] / t0["mid"] - 1) * 10000,
            "mid_move_t0_final_bps": (final["mid"] / t0["mid"] - 1) * 10000,
            "trade_page_rows": len(prints), "window_prints": len(prices), "selected_reported_trades": selected,
            "trade_price_dispersion_bps": statistics.pstdev(prices) / mean * 10000,
            "trade_side_semantics": "Coinbase Exchange maker side, not aggressor side",
            "trade_page_coverage": "UNVERIFIED", "source_clock_alignment": "UNVERIFIED",
            "volatility_scope": "short local observation only; not annualized or a historical regime"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def public_getter(urls=URLS, cafile=None):
    if cafile is None:
        import certifi
        cafile = certifi.where()
    # Explicit context avoids SSLKEYLOGFILE/default-context environment hooks.
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cafile=cafile)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect(),
        urllib.request.HTTPSHandler(context=context))

    def get(url, timeout, limit, sink):
        if url not in urls or not 0 < timeout <= 5 or not 0 < limit <= PER_BODY:
            raise Invalid("unsafe_request")
        req = urllib.request.Request(url, method="GET", headers={"User-Agent": "CryptKeep-public-diagnostic/1",
                                                               "Accept": "application/json", "Accept-Encoding": "identity"})
        response, status, headers, failure = None, None, {}, None
        deadline = time.monotonic() + timeout
        try:
            try:
                response = opener.open(req, timeout=timeout)
            except urllib.error.HTTPError as error:
                response = error
            status = response.code
            headers = {k: response.headers.get(k) for k in HEADERS}
            while sink.count < limit:
                if time.monotonic() >= deadline:
                    raise TimeoutError()
                raw = response.read(min(65536, limit - sink.count))
                if not raw:
                    break
                sink.write(raw)
            if time.monotonic() >= deadline:
                failure = "request_deadline"
        except Exception:
            failure = "transport_failure"
        finally:
            if response is not None:
                response.close()
        return status, headers, failure
    return get


def write_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, sort_keys=True, allow_nan=False)
        stream.write("\n")


class Body:
    def __init__(self, stream, limit):
        self.stream, self.limit, self.count = stream, limit, 0

    def write(self, raw):
        part = raw[:self.limit - self.count]
        if self.stream.write(part) != len(part):
            raise Invalid("short_body_write")
        self.count += len(part)
        if len(part) != len(raw):
            raise Invalid("body_limit")


def capture(output, *, get=None, clock=time):
    output = Path(output)
    output.mkdir(mode=0o700, exist_ok=False)
    result = {"status": "INCOMPLETE", "qualification": "OFF_WINDOW_PUBLIC_DIAGNOSTIC_NOT_E1_OR_FILL_PROOF",
              "orders_submitted": False, "e1_qualified": False, "products": {}, "requests": [],
              "evidence_labels": ["OBSERVED_PUBLIC_MARKET_DATA_WITH_VALIDATION_LIMITS", "CF-MODELLED"],
              "actual_account_fills": "UNVERIFIED", "trade_page_coverage": "UNVERIFIED"}
    used = 0

    def request(product, suffix, label):
        nonlocal used
        if len(result["requests"]) >= MAX_GETS or used >= TOTAL_BODY:
            raise Invalid("capture_budget")
        url, index = BASE + "/products/" + product + suffix, len(result["requests"]) + 1
        if url not in URLS:
            raise Invalid("unsafe_request")
        record = {"url": url, "product": product, "label": label, "method": "GET",
                  "request_utc": datetime.fromtimestamp(clock.time(), timezone.utc).isoformat()}
        write_json(output / f"{index:02d}_intent.json", record)
        result["requests"].append(record)
        started, failure, status, headers = clock.monotonic(), None, None, {}
        limit = min(PER_BODY, TOTAL_BODY - used)
        raw_path = output / f"{index:02d}_raw.bin"
        try:
            with raw_path.open("xb", buffering=0) as stream:
                sink = Body(stream, limit)
                status, headers, failure = get(url, 5, limit, sink)
        except (Exception, KeyboardInterrupt):
            failure = "request_failure"
        raw = raw_path.read_bytes()
        used += len(raw)
        received = clock.time()
        duration = clock.monotonic() - started
        if received < datetime.fromisoformat(record["request_utc"]).timestamp() or not math.isfinite(duration) or duration < 0:
            failure = "invalid_local_clock"
        elif duration > 5:
            failure = "request_deadline"
        record.update(receipt_utc=datetime.fromtimestamp(received, timezone.utc).isoformat(),
            duration_seconds=duration, http_status=status, failure=failure,
            headers=public_headers(headers),
            raw_file=raw_path.name, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
            body_at_cap_or_truncated=len(raw) >= limit)
        record["freshness_diagnostics"] = response_freshness(record)
        write_json(output / f"{index:02d}_receipt.json", record)
        if failure or status != 200 or len(raw) >= limit:
            raise Invalid("request_incomplete")
        return json.loads(raw), received

    def timed_book(value):
        observed = book(value)
        observed["timing_diagnostics"] = response_freshness(result["requests"][-1], observed["source_time"])
        return observed

    try:
        get = get or public_getter()
        for product in PRODUCTS:
            value, _ = request(product, "", "metadata")
            meta = metadata(value, product)
            result["products"][product] = {"status": "INCOMPLETE", "metadata": meta}
            if meta["eligibility"] is not True:
                raise Invalid("ineligible_or_unknown_metadata")
            value, start = request(product, "/book?level=2", "t0")
            books = [timed_book(value)]
            result["products"][product]["observed_books"] = books
            for label in ("arrival", "final"):
                clock.sleep(2)
                value, end = request(product, "/book?level=2", label)
                books.append(timed_book(value))
            prints, _ = request(product, "/trades?limit=100", "trades")
            diagnostics = trade_window_diagnostics(prints, (start, end))
            result["products"][product]["trade_window_diagnostics"] = diagnostics
            observed = analyse(meta, books, prints, (start, end))
            observed["trade_window_diagnostics"] = diagnostics
            result["products"][product] = observed
        result["status"] = "COMPLETE"
    except (Exception, KeyboardInterrupt) as exc:
        result["reason"] = str(exc) if isinstance(exc, Invalid) else "capture_or_validation_incomplete"
    result.update(stored_payload_bytes=used, get_count=len(result["requests"]),
                  timing_basis="T0 local receipt; sleeps 2s then 2s; not exact source-clock or Monday-open alignment")
    write_json(output / "report.json", result)
    return result


def _iso(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat()


def monday_boundary(now):
    """Most recent Monday 00:00:00 UTC at or before ``now`` (epoch seconds)."""
    day = datetime.fromtimestamp(now, timezone.utc)
    return (day.replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=day.weekday())).timestamp()


def level1_quote(value):
    """Top of book from a level-1 response. Section 4a: bid and ask finite and positive, ask >= bid."""
    if not isinstance(value, dict):
        raise Invalid("malformed_book")
    top = {}
    for side in ("bids", "asks"):
        rows = value.get(side)
        if not isinstance(rows, list) or not rows or not isinstance(rows[0], list) or len(rows[0]) < 2:
            raise Invalid("missing_or_malformed_" + side)
        top[side] = positive(rows[0][0])
    bid, ask = top["bids"], top["asks"]
    if ask < bid:
        raise Invalid("ask_below_bid")
    mid = (ask + bid) / 2
    half = (ask - bid) / (2 * mid)
    return {"bid": bid, "ask": ask, "mid": mid, "half_spread_fraction": half, "half_spread_percent": 100 * half,
            "source_time_present": "time" in value, "source_time": value.get("time"),
            "sequence": value.get("sequence") if type(value.get("sequence")) is int else None,
            "auction_mode": value.get("auction_mode") if type(value.get("auction_mode")) is bool else None}


def monday_verdict(record, quote, boundary):
    """Frozen v3.3 section 4a eligibility for one asset-week. ``quote`` is a level1_quote dict or a reason string."""
    end, reasons, freshness = boundary + MONDAY_WINDOW_SECONDS, [], "UNKNOWN"
    requested, received = utc_seconds(record.get("request_utc")), utc_seconds(record.get("receipt_utc"))
    if requested is None or not boundary <= requested <= end:
        reasons.append("request_not_initiated_in_window")
    if received is None or received > end:
        reasons.append("response_not_received_by_window_end")
    if record.get("failure") or record.get("http_status") != 200 or record.get("body_at_cap_or_truncated") is not False:
        reasons.append("request_incomplete")
    if isinstance(quote, str):
        reasons.append(quote)
    elif quote["source_time_present"]:
        source = utc_seconds(quote["source_time"]) if isinstance(quote["source_time"], str) else None
        if source is None:
            reasons.append("source_time_malformed")
        elif received is None:
            reasons.append("source_time_unverifiable")
        elif source > received:
            reasons.append("source_time_after_receipt")
        elif received - source > MONDAY_SOURCE_MAX_AGE_SECONDS:
            reasons.append("source_time_stale")
        else:
            freshness = "WITHIN_10S"
    return {"eligible": not reasons, "reasons": reasons, "source_freshness": freshness}


def clock_sync_probe():
    record = {"method": "timedatectl show -p NTPSynchronized --value",
              "timesyncd_flag_present": Path("/run/systemd/timesync/synchronized").exists()}
    try:
        done = subprocess.run(["/usr/bin/timedatectl", "show", "-p", "NTPSynchronized", "--value"],
                              capture_output=True, text=True, timeout=3, env={"PATH": "/usr/bin:/bin", "LC_ALL": "C"})
        record.update(returncode=done.returncode, value=done.stdout.strip()[:16])
    except Exception as exc:
        record.update(returncode=None, value=None, error=type(exc).__name__)
    record["synchronized"] = True if record.get("value") == "yes" else False if record.get("value") == "no" else "UNKNOWN"
    return record


def _ca_bundle():
    try:
        import certifi
        return certifi.where(), "certifi"
    except ImportError:
        return SYSTEM_CA_BUNDLE, "system"


def monday_quote(root, *, get=None, clock=time, sync_probe=clock_sync_probe):
    """One asset-week observation set for frozen v3.3 section 4a: exactly two level-1 GETs, no retry."""
    started = clock.time()
    boundary = monday_boundary(started)
    end = boundary + MONDAY_WINDOW_SECONDS
    output = Path(root) / datetime.fromtimestamp(boundary, timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output.mkdir(mode=0o700, exist_ok=False)  # one folder per boundary: a second run refuses before any request
    result = {"schema": "v3_3_section_4a_monday_quote_v1", "boundary_utc": _iso(boundary), "window_end_utc": _iso(end),
              "started_utc": _iso(started), "orders_submitted": False, "credentials_used": False, "retries": 0,
              "qualification": "SECTION_4A_SPREAD_OBSERVATION_NOT_MEASURED_SLIPPAGE_DEPTH_OR_FILLS",
              "python": sys.version.split()[0], "products": {}, "requests": []}
    try:
        result["source_sha256"] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    except OSError:
        result["source_sha256"] = None
    if get is None:
        try:
            cafile, basis = _ca_bundle()
            result["ca_bundle"] = basis
            get = public_getter(urls=MONDAY_URLS, cafile=cafile)
        except Exception as exc:
            result["transport_error"] = type(exc).__name__
    for index, product in enumerate(PRODUCTS, 1):
        url = BASE + "/products/" + product + "/book?level=1"
        now = clock.time()
        if get is None or now > end:
            reason = "transport_unavailable" if get is None else "request_not_initiated_in_window"
            result["products"][product] = {"requested": False, "eligible": False, "reasons": [reason],
                                           "source_freshness": "UNKNOWN"}
            continue
        record = {"url": url, "product": product, "label": "monday_level1", "method": "GET", "request_utc": _iso(now)}
        write_json(output / f"{index:02d}_intent.json", record)
        result["requests"].append(record)
        begun, failure, status, headers = clock.monotonic(), None, None, {}
        raw_path = output / f"{index:02d}_raw.bin"
        try:
            with raw_path.open("xb", buffering=0) as stream:
                sink = Body(stream, MONDAY_BODY)
                status, headers, failure = get(url, min(5.0, max(end - now, 0.001)), MONDAY_BODY, sink)
        except (Exception, KeyboardInterrupt):
            failure = "request_failure"
        raw = raw_path.read_bytes()
        received, duration = clock.time(), clock.monotonic() - begun
        if received < now or not math.isfinite(duration) or duration < 0:
            failure = "invalid_local_clock"
        record.update(receipt_utc=_iso(received), duration_seconds=duration, http_status=status, failure=failure,
                      headers=public_headers(headers), raw_file=raw_path.name, bytes=len(raw),
                      sha256=hashlib.sha256(raw).hexdigest(), body_at_cap_or_truncated=len(raw) >= MONDAY_BODY)
        try:
            quote = level1_quote(json.loads(raw))
        except Invalid as exc:
            quote = str(exc)
        except (ValueError, UnicodeDecodeError, RecursionError):
            quote = "malformed_json"
        source = quote.get("source_time") if isinstance(quote, dict) and isinstance(quote.get("source_time"), str) else None
        record["freshness_diagnostics"] = response_freshness(record, source)
        write_json(output / f"{index:02d}_receipt.json", record)
        verdict = monday_verdict(record, quote, boundary)
        result["products"][product] = {"requested": True, "receipt": f"{index:02d}_receipt.json", **verdict,
                                       "quote": quote if isinstance(quote, dict) else None}
    result["clock_sync"] = sync_probe()
    result["finished_utc"] = _iso(clock.time())
    write_json(output / "observation.json", result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--monday-quote", action="store_true",
                        help="frozen v3.3 section 4a: two level-1 books, once per Monday boundary")
    parser.add_argument("--output-root", type=Path)
    args = parser.parse_args(argv)
    if args.monday_quote:
        if args.capture or args.output is not None or args.output_root is None:
            parser.error("--monday-quote requires only --output-root")
        if sys.version_info < (3, 11):
            print('{"status":"REFUSED","reason":"python_3_11_required_for_source_timestamps"}')
            return 3
        try:
            result = monday_quote(args.output_root)
        except FileExistsError:
            print('{"status":"REFUSED","reason":"boundary_already_observed","orders_submitted":false}')
            return 3
        except Exception:
            print('{"status":"INCOMPLETE","reason":"evidence_write_failure","orders_submitted":false}')
            return 2
        eligible = {p: result["products"][p]["eligible"] for p in PRODUCTS}
        print(json.dumps({"boundary_utc": result["boundary_utc"], "eligible": eligible, "orders_submitted": False}))
        return 0 if all(eligible.values()) else 1
    if not args.capture:
        print('{"status":"OFFLINE","orders_submitted":false}')
        return 0
    if args.output is None:
        parser.error("--capture requires --output pointing to a new folder")
    try:
        result = capture(args.output)
        print(json.dumps({k: result[k] for k in ("status", "get_count", "orders_submitted")}))
        return 0 if result["status"] == "COMPLETE" else 2
    except Exception:
        print('{"status":"INCOMPLETE","reason":"exclusive_output_or_report_failure"}')
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
