#!/usr/bin/env python3
"""E1 v5 evaluation of collector output (frozen registration PREREGISTRATION_v5_EUR_20261201.md).

  validate  Validation days and data health (v5 section 7): section 4/4a fields present, section 5 coverage,
            receipt hashes, byte-identical deterministic replay of the normalisation. No costs or fills.
  analyze   The single end analysis over the 56 study days (v3 sections 5, 6, 8; v5 sections 3, 5, 6).

Every qualification rule is applied here, from the raw stored responses; the collector's own notes
(trades_summary.json, parsed_ok) are never trusted. Standard library only; deterministic output.
"""
import argparse
import calendar
import datetime as dt
import hashlib
import json
import math
import os
import random
import re
import sys
from decimal import Decimal, InvalidOperation, ROUND_FLOOR, getcontext

getcontext().prec = 60

VERSION = "e1-eval-v5-1"
REGISTRATION = "PREREGISTRATION_v5_EUR_20261201.md"
REGISTRATION_SHA256 = "1c26104e4fe508e4a97be908b68e432c86c3d149788933ad982d8c6d207e1c9b"
PRODUCTS = ("BTC-EUR", "ETH-EUR", "BTC-USD", "ETH-USD")
PANELS = {"E": ("BTC-EUR", "ETH-EUR"), "U": ("BTC-USD", "ETH-USD")}
SEEDS = {"E": 20261201, "U": 20261011}
NS = 1_000_000_000
T0_TARGET, T0_TOLERANCE, REQUEST_DELAY = 30 * NS, 120 * NS, NS // 2
A_OFFSET, T1_OFFSET = 2 * NS, 3600 * NS
INIT_WINDOW, RESPONSE_LIMIT, SRC_BEFORE, SRC_AFTER = NS, 5 * NS, NS, 5 * NS
TRADES_START, TRADES_DEADLINE, PAGE_ATTEMPTS = 60 * NS, 1800 * NS, 3
META_WINDOW = 60 * NS          # implementation parameter: metadata request initiated within 60 s of its anchor
FLAGS = ("trading_disabled", "cancel_only", "post_only", "limit_only", "auction_mode")
NOTIONAL = Decimal(500)
MAKER, TAKER, TAKER_SENS = Decimal("0.0025"), Decimal("0.0050"), Decimal("0.0090")
RESAMPLES, PRIMARY_BLOCK, SENS_BLOCKS = 10_000, 7, (3, 14)
THRESHOLD, DEGRADED_RATE, STUDY_DAYS = -10.0, 0.10, 56
SCENARIOS = ("strict", "queue", "optimistic")
BOOK_URL = "https://api.coinbase.com/api/v3/brokerage/market/product_book?product_id={p}&limit=50"
META_URL = "https://api.exchange.coinbase.com/products/{p}"
TRADES_URL_RE = r"^https://api\.exchange\.coinbase\.com/products/{p}/trades\?limit=1000(&after=[0-9]+)?$"
# Reasons meaning a book or metadata response did not arrive complete and well formed (validation, v3 section 7).
STRUCTURAL = ("MISSING", "DUPLICATE", "HTTP_OR_TRANSPORT", "BODY", "PRODUCT_ID", "URL_MISMATCH",
              "BOOK_EMPTY_OR_MALFORMED", "BOOK_MALFORMED", "BOOK_UNORDERED", "BOOK_CROSSED", "FAILED", "IDENTITY")
TIME_RE = re.compile(r"^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(?:\.(\d{1,9}))?Z$")
RECEIPT_RE = re.compile(r"^(\d{4})_([A-Za-z0-9_]+)\.json$")
TRADES_RE = re.compile(r"^trades_r(\d{4})_a(\d)$")


def parse_time_ns(value):
    if not isinstance(value, str):
        return None
    m = TIME_RE.match(value)
    if not m:
        return None
    y, mo, d, h, mi, s, frac = m.groups()
    try:
        dt.datetime(int(y), int(mo), int(d), int(h), int(mi), int(s))
    except ValueError:
        return None
    return calendar.timegm((int(y), int(mo), int(d), int(h), int(mi), int(s), 0, 0, 0)) * NS + int((frac or "").ljust(9, "0"))


def day_start_ns(day):
    return calendar.timegm(dt.date.fromisoformat(day).timetuple()) * NS


def dec(value, positive=False, nonneg=False):
    if not isinstance(value, str):
        return None
    try:
        d = Decimal(value)
    except InvalidOperation:
        return None
    if not d.is_finite() or (positive and d <= 0) or (nonneg and d < 0):
        return None
    return d


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False).encode()


# ---------------------------------------------------------------- loading
def load_product_day(root, day, product):
    base = os.path.join(root, day, product)
    if not os.path.isdir(base):
        return None
    receipts, files, hash_errors = [], {}, []
    for name in sorted(os.listdir(base)):
        path = os.path.join(base, name)
        if name.endswith(".body"):
            continue
        with open(path, "rb") as fh:
            raw = fh.read()
        try:
            obj = json.loads(raw)
        except ValueError:
            hash_errors.append(name)
            continue
        m = RECEIPT_RE.match(name)
        if not m:
            files[name] = obj
            continue
        body_path = os.path.join(base, m.group(1) + "_" + m.group(2) + ".body")
        body = None
        if os.path.isfile(body_path):
            with open(body_path, "rb") as fh:
                body = fh.read()
        if body is None or obj.get("body_file") != os.path.basename(body_path) or \
                hashlib.sha256(body).hexdigest() != obj.get("sha256") or len(body) != obj.get("bytes"):
            hash_errors.append(name)
            continue
        if obj.get("label") != m.group(2) or type(obj.get("request_ns")) is not int or type(obj.get("receipt_ns")) is not int:
            hash_errors.append(name)
            continue
        receipts.append(dict(obj, _seq=int(m.group(1)), _body=body))
    return {"receipts": receipts, "files": files, "hash_errors": hash_errors}


def by_label(pd, label):
    return [r for r in pd["receipts"] if r["label"] == label]


# ---------------------------------------------------------------- qualification rules
def check_book(recs, anchor, product, tag):
    out = {"present": False, "source_time_present": False, "qualifies": False, "reasons": []}
    if len(recs) != 1:
        out["reasons"].append(tag + ":MISSING" if not recs else tag + ":DUPLICATE")
        return out
    r = recs[0]
    out.update(present=True, request_ns=r["request_ns"], receipt_ns=r["receipt_ns"])
    reasons = out["reasons"]
    if r.get("url") != BOOK_URL.format(p=product):
        reasons.append(tag + ":URL_MISMATCH")
    if r.get("error") is not None or r.get("http_status") != 200:
        reasons.append(tag + ":HTTP_OR_TRANSPORT")
    try:
        body = json.loads(r["_body"])
        pb = body["pricebook"]
        assert isinstance(pb, dict)
    except (ValueError, KeyError, TypeError, AssertionError, UnicodeDecodeError):
        reasons.append(tag + ":BODY")
        return out
    t_s = parse_time_ns(pb.get("time"))
    out["t_s_ns"] = t_s
    out["source_time_present"] = t_s is not None
    if t_s is None:
        reasons.append(tag + ":NO_SOURCE_TIME")
    if pb.get("product_id") != product:
        reasons.append(tag + ":PRODUCT_ID")
    if not anchor <= r["request_ns"] <= anchor + INIT_WINDOW:
        reasons.append(tag + ":INITIATION_WINDOW")
    if r["receipt_ns"] - r["request_ns"] > RESPONSE_LIMIT or r["receipt_ns"] < r["request_ns"]:
        reasons.append(tag + ":RESPONSE_OVER_5S")
    if t_s is not None:
        if not anchor - SRC_BEFORE <= t_s <= anchor + SRC_AFTER:
            reasons.append(tag + ":SOURCE_TIME_WINDOW")
        if t_s > r["receipt_ns"]:
            reasons.append(tag + ":SOURCE_TIME_AFTER_RECEIPT")
    sides = {}
    for side in ("bids", "asks"):
        levels = pb.get(side)
        parsed = []
        if not isinstance(levels, list) or not levels:
            reasons.append(tag + ":BOOK_EMPTY_OR_MALFORMED")
            return out
        for lv in levels:
            if not isinstance(lv, dict):
                reasons.append(tag + ":BOOK_MALFORMED")
                return out
            price, size = dec(lv.get("price"), positive=True), dec(lv.get("size"), positive=True)
            if price is None or size is None:
                reasons.append(tag + ":BOOK_MALFORMED")
                return out
            parsed.append((lv["price"], lv["size"], price, size))
        prices = [x[2] for x in parsed]
        ordered = all(a > b for a, b in zip(prices, prices[1:])) if side == "bids" else \
            all(a < b for a, b in zip(prices, prices[1:]))
        if not ordered:
            reasons.append(tag + ":BOOK_UNORDERED")
        sides[side] = parsed
    if sides["bids"][0][2] >= sides["asks"][0][2]:
        reasons.append(tag + ":BOOK_CROSSED")
    out["bids"] = [[x[0], x[1]] for x in sides["bids"]]
    out["asks"] = [[x[0], x[1]] for x in sides["asks"]]
    out["qualifies"] = not reasons
    return out


def check_clock(obj, tag):
    k = (obj or {}).get("kernel") or {}
    sync = k.get("synchronized", "MISSING")
    rec = {"synchronized": sync if sync in (True, False) else "UNKNOWN",
           "maxerror_us": k.get("maxerror_us"), "esterror_us": k.get("esterror_us")}
    rec["known"] = sync in (True, False)
    rec["reasons"] = [] if sync is True else [tag + (":NOT_SYNCHRONIZED" if sync is False else ":UNKNOWN")]
    return rec


def check_meta(pd, anchor_name, anchor, product):
    recs = sorted((r for r in pd["receipts"] if r["label"].startswith("meta_%s_a" % anchor_name)), key=lambda r: r["_seq"])
    tag = "meta_" + anchor_name
    out = {"reasons": []}
    good = None
    for r in recs:
        if r.get("http_status") == 200 and r.get("error") is None:
            try:
                body = json.loads(r["_body"])
            except (ValueError, UnicodeDecodeError):
                continue
            if isinstance(body, dict):
                good = (r, body)
                break
    if good is None:
        out["reasons"].append(tag + (":MISSING" if not recs else ":FAILED"))
        return out
    r, m = good
    if r.get("url") != META_URL.format(p=product):
        out["reasons"].append(tag + ":URL_MISMATCH")
    if not anchor <= r["request_ns"] <= anchor + META_WINDOW:
        out["reasons"].append(tag + ":WINDOW")
    if m.get("id") != product or m.get("base_currency") != product[:-4] or m.get("quote_currency") != product[-3:]:
        out["reasons"].append(tag + ":IDENTITY")
    if m.get("status") != "online":
        out["reasons"].append(tag + ":STATUS_NOT_ONLINE")
    for f in FLAGS:
        if m.get(f) is not False:
            out["reasons"].append(tag + ":FLAG_" + f)
    rules = {"base_increment": dec(m.get("base_increment"), positive=True),
             "quote_increment": dec(m.get("quote_increment"), positive=True),
             "min_market_funds": dec(m.get("min_market_funds"), nonneg=True)}
    if any(v is None for v in rules.values()):
        out["reasons"].append(tag + ":RULES_INVALID")
    out["status"] = m.get("status")
    out["flags"] = {f: m.get(f) for f in FLAGS}
    out["rules"] = {k: m.get(k) for k in rules}
    return out


def parse_trades(body):
    try:
        data = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(data, list):
        return None
    out = []
    for t in data:
        if not isinstance(t, dict) or type(t.get("trade_id")) is not int:
            return None
        ns = parse_time_ns(t.get("time"))
        if ns is None or t.get("side") not in ("buy", "sell") or dec(t.get("price"), positive=True) is None \
                or dec(t.get("size"), positive=True) is None:
            return None
        out.append({"id": t["trade_id"], "ns": ns, "time": t["time"], "price": t["price"], "size": t["size"],
                    "side": t["side"]})
    return out


def check_coverage(pd, t0, t1, product):
    """v5 section 5: covers [T0, T1] only with a trade before actual T0, a trade after T1 and every ID between,
    from requests that started at or after T1 + 60 s, each within 3 attempts, all received by T1 + 30 min."""
    out = {"reasons": [], "complete": False}
    groups = {}
    for r in pd["receipts"]:
        m = TRADES_RE.match(r["label"])
        if m:
            groups.setdefault(int(m.group(1)), []).append((int(m.group(2)), r))
    if not groups:
        out["reasons"].append("trades:MISSING")
        return out
    deadline = t1 + TRADES_DEADLINE
    held = {}
    url_re = re.compile(TRADES_URL_RE.format(p=re.escape(product)))
    for req_no in sorted(groups):
        attempts = sorted(groups[req_no], key=lambda x: x[0])
        if len(attempts) > PAGE_ATTEMPTS or [a for a, _ in attempts] != list(range(1, len(attempts) + 1)):
            out["reasons"].append("trades:ATTEMPT_SEQUENCE")
        ok = None
        for _, r in attempts:
            if not url_re.match(r.get("url") or ""):
                out["reasons"].append("trades:URL_MISMATCH")
                continue
            if r["request_ns"] < t1 + TRADES_START:
                out["reasons"].append("trades:FETCH_TOO_EARLY")
            if r.get("http_status") == 200 and r.get("error") is None and r["receipt_ns"] <= deadline \
                    and 0 <= r["receipt_ns"] - r["request_ns"] <= RESPONSE_LIMIT:
                parsed = parse_trades(r["_body"])
                if parsed is not None:
                    ok = parsed
                    break
        if ok is None:
            out["reasons"].append("trades:REQUEST_FAILED")
            continue
        for t in ok:
            prev = held.get(t["id"])
            if prev is not None and prev != t:
                out["reasons"].append("trades:CONFLICTING_DUPLICATE")
            held[t["id"]] = t
    out["held"] = len(held)
    before = [t for t in held.values() if t["ns"] < t0]
    after = [t for t in held.values() if t["ns"] > t1]
    if not before:
        out["reasons"].append("trades:NO_TRADE_BEFORE_T0")
    if not after:
        out["reasons"].append("trades:NO_TRADE_AFTER_T1")
    if before and after:
        b0, b1 = max(t["id"] for t in before), min(t["id"] for t in after)
        out["boundary_ids"] = [b0, b1]
        if b0 >= b1:
            out["reasons"].append("trades:ORDER_ANOMALY")
        else:
            missing = sum(1 for i in range(b0 + 1, b1) if i not in held)
            out["missing_ids"] = missing
            if missing:
                out["reasons"].append("trades:ID_GAP")
            if any(t0 <= t["ns"] <= t1 and not b0 < t["id"] < b1 for t in held.values()):
                out["reasons"].append("trades:ORDER_ANOMALY")
        out["window"] = [held[i] for i in sorted(held) if b0 <= i <= b1]
    out["reasons"] = sorted(set(out["reasons"]))
    out["complete"] = not out["reasons"]
    return out


def evaluate_product_day(root, day, product):
    """All v5 qualification rules for one product-day. 'excluded' lists every reason (empty = qualifies)."""
    pd = load_product_day(root, day, product)
    res = {"day": day, "product": product}
    if pd is None:
        res.update(excluded=["NO_DATA"], fields_present=False, fields_missing=["ALL"], coverage={"complete": False},
                   structure_complete=False, structural_failures=["NO_DATA"])
        return res
    reasons = ["HASH_MISMATCH:" + n for n in pd["hash_errors"]]
    if "SKIPPED_T0_LATE.json" in pd["files"]:
        reasons.append("T0_LATE")
    t0recs = by_label(pd, "book_T0")
    if len(t0recs) != 1:
        res.update(excluded=sorted(set(reasons + ["book_T0:MISSING"])), fields_present=False,
                   fields_missing=["book_T0"], coverage={"complete": False}, structure_complete=False,
                   structural_failures=["book_T0:MISSING"])
        return res
    t0 = t0recs[0]["request_ns"] - REQUEST_DELAY
    a, t1 = t0 + A_OFFSET, t0 + T1_OFFSET
    if abs(t0 - (day_start_ns(day) + T0_TARGET)) > T0_TOLERANCE:
        reasons.append("T0_TOLERANCE")
    note = pd["files"].get("actual_t0.json") or {}
    if note.get("actual_t0_ns") != t0:
        reasons.append("ACTUAL_T0_RECORD_MISMATCH")
    books = {"T0": check_book(t0recs, t0, product, "book_T0"),
             "A": check_book(by_label(pd, "book_A"), a, product, "book_A"),
             "T1": check_book(by_label(pd, "book_T1"), t1, product, "book_T1")}
    clocks = {k: check_clock(pd["files"].get("clock_%s.json" % k), "clock_" + k) for k in ("T0", "T1")}
    meta = {"T0": check_meta(pd, "T0", t0, product), "T1": check_meta(pd, "T1", t1, product)}
    cov = check_coverage(pd, t0, t1, product)
    for part in list(books.values()) + list(clocks.values()) + list(meta.values()):
        reasons.extend(part["reasons"])
    reasons.extend(cov["reasons"])
    missing = []
    for k, b in books.items():
        if not b["present"]:
            missing.append("book_%s" % k)
        elif not b["source_time_present"]:
            missing.append("book_%s:source_time" % k)
    for k, c in clocks.items():
        if not c["known"]:
            missing.append("clock_%s:sync_status" % k)
    structural = sorted(r for part in list(books.values()) + list(meta.values()) for r in part["reasons"]
                        if r.split(":", 1)[1] in STRUCTURAL)
    res.update(actual_t0_ns=t0, a_ns=a, t1_ns=t1, books=books, clocks=clocks, meta=meta, coverage=cov,
               structure_complete=not structural, structural_failures=structural,
               excluded=sorted(set(reasons)), fields_present=not missing and not pd["hash_errors"],
               fields_missing=missing + ["hash:" + n for n in pd["hash_errors"]])
    return res


# ---------------------------------------------------------------- validate
def normalise_day(root, day):
    return canon({"version": VERSION, "registration_sha256": REGISTRATION_SHA256, "day": day,
                  "products": [evaluate_product_day(root, day, p) for p in PRODUCTS]})


def validate(root, days):
    report = {"version": VERSION, "registration_sha256": REGISTRATION_SHA256, "script_sha256": own_sha256(),
              "days": [], "note": "validation: no costs or fills computed (v5 section 7)"}
    for day in days:
        first, second = normalise_day(root, day), normalise_day(root, day)
        data = json.loads(first)
        run_end = _read_json(os.path.join(root, day, "run_end.json"))
        prods = []
        for pdres in data["products"]:
            cov = pdres.get("coverage", {})
            prods.append({"product": pdres["product"], "fields_present": pdres["fields_present"],
                          "fields_missing": pdres["fields_missing"], "coverage_complete": cov.get("complete", False),
                          "books_and_metadata_complete": pdres["structure_complete"],
                          "structural_failures": pdres["structural_failures"],
                          "would_qualify": not pdres["excluded"],
                          "coverage_held": cov.get("held"), "coverage_missing_ids": cov.get("missing_ids"),
                          "would_exclude_for": pdres["excluded"]})
        # Owner decision D6 (2026-12-01): every product-day must also fully qualify under the product-day rules.
        day_ok = bool(first == second and run_end is not None and not run_end.get("thread_errors")
                      and all(p["fields_present"] and p["coverage_complete"] and p["books_and_metadata_complete"]
                              and p["would_qualify"] for p in prods))
        report["days"].append({"day": day, "replay_identical": first == second,
                               "normalized_sha256": hashlib.sha256(first).hexdigest(),
                               "run_end_present": run_end is not None,
                               "thread_errors": (run_end or {}).get("thread_errors"),
                               "products": prods, "day_pass": day_ok})
    consecutive = len(days) == 3 and all(
        dt.date.fromisoformat(days[i + 1]) - dt.date.fromisoformat(days[i]) == dt.timedelta(days=1) for i in range(2))
    report["three_consecutive_days"] = consecutive
    report["validation"] = "PASS" if consecutive and all(d["day_pass"] for d in report["days"]) else \
        ("FAIL" if any(not d["day_pass"] for d in report["days"]) else "INCOMPLETE")
    return report


def _read_json(path):
    try:
        with open(path, "rb") as fh:
            return json.loads(fh.read())
    except (OSError, ValueError):
        return None


def own_sha256():
    with open(os.path.abspath(__file__), "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


# ---------------------------------------------------------------- analysis (costs and fills)
def walk(levels, qty):
    """Consume qty from best-first [(price, size)]; returns quote value, or None if depth is insufficient."""
    left, value = qty, Decimal(0)
    for price, size in levels:
        take = min(left, size)
        value += take * price
        left -= take
        if left == 0:
            return value
    return None


def cost_bps(components, q, mid0, s):
    """v3 section 8: 10000 * [s * (sum(x P) - q mid0) + sum(quote fee)] / (q mid0); components (quote value, rate)."""
    total = sum((v for v, _ in components), Decimal(0))
    fees = sum((v * r for v, r in components), Decimal(0))
    return float(Decimal(10000) * (s * (total - q * mid0) + fees) / (q * mid0))


def levels_of(book, side):
    return [(Decimal(p), Decimal(z)) for p, z in book[side]]


def event(pdres, side, q_override=None):
    """One hypothetical order (side 'BUY' or 'SELL'). Returns dict with 'excluded' reasons or the paired costs."""
    ev = {"day": pdres["day"], "product": pdres["product"], "side": side}
    if pdres["excluded"]:
        ev["excluded"] = list(pdres["excluded"])
        return ev
    b0, ba, b1 = pdres["books"]["T0"], pdres["books"]["A"], pdres["books"]["T1"]
    rules = pdres["meta"]["T0"]["rules"]
    inc, qinc, minf = Decimal(rules["base_increment"]), Decimal(rules["quote_increment"]), Decimal(rules["min_market_funds"])
    bid0, ask0 = Decimal(b0["bids"][0][0]), Decimal(b0["asks"][0][0])
    mid0 = (bid0 + ask0) / 2
    reasons = []
    if q_override is None:
        q = ((NOTIONAL / mid0) / inc).to_integral_value(rounding=ROUND_FLOOR) * inc
        if q <= 0:
            reasons.append("Q_NOT_POSITIVE")
        elif q * mid0 < minf:
            reasons.append("Q_BELOW_MIN_MARKET_FUNDS")
    else:
        q = q_override
        if q <= 0:
            reasons.append("Q_NOT_POSITIVE")
    s, limit = (1, bid0) if side == "BUY" else (-1, ask0)
    if limit % qinc != 0:
        reasons.append("LIMIT_NOT_ON_QUOTE_INCREMENT")
    opp = "asks" if side == "BUY" else "bids"
    same = "bids" if side == "BUY" else "asks"
    if not reasons:
        taker_value = walk(levels_of(ba, opp), q)
        if taker_value is None:
            reasons.append("ARRIVAL_DEPTH")
        if walk(levels_of(b1, opp), q) is None:
            reasons.append("T1_DEPTH")
    if reasons:
        ev["excluded"] = reasons
        return ev
    arr_best_opp = Decimal(ba[opp][0][0])
    rejected = limit >= arr_best_opp if side == "BUY" else limit <= arr_best_opp
    a_ns, t1_ns = pdres["a_ns"], pdres["t1_ns"]
    prints = [t for t in pdres["coverage"]["window"] if a_ns < t["ns"] < t1_ns]
    maker_side = "buy" if side == "BUY" else "sell"
    through = any((Decimal(t["price"]) < limit) if side == "BUY" else (Decimal(t["price"]) > limit) for t in prints)
    at_or_through = any((Decimal(t["price"]) <= limit) if side == "BUY" else (Decimal(t["price"]) >= limit) for t in prints)
    same_levels = levels_of(ba, same)
    beyond = limit < same_levels[-1][0] if side == "BUY" else limit > same_levels[-1][0]
    if beyond:
        q_a = None
    else:
        q_a = sum((z for p, z in same_levels if p == limit), Decimal(0))
    v_at = sum((Decimal(t["size"]) for t in prints if Decimal(t["price"]) == limit and t["side"] == maker_side), Decimal(0))
    f = {"strict": Decimal(1 if through else 0), "optimistic": Decimal(1 if at_or_through else 0)}
    if through:
        f["queue"] = Decimal(1)
    elif q_a is None:
        f["queue"] = None
    else:
        f["queue"] = min(Decimal(1), max(Decimal(0), (v_at - q_a) / q))
    if rejected:   # modeled post-only rejection: no maker fill in any scenario, full T1 taker fallback (v3 section 4)
        f = {k: Decimal(0) for k in f}
    t1_opp = levels_of(b1, opp)

    def maker_cost(fill, taker_rate):
        comps = []
        filled = fill * q
        if filled > 0:
            comps.append((filled * limit, MAKER))
        resid = q - filled
        if resid > 0:
            comps.append((walk(t1_opp, resid), taker_rate))
        return cost_bps(comps, q, mid0, s)

    ev.update(q=str(q), mid0=str(mid0), limit=str(limit), rejected=rejected, q_a=None if q_a is None else str(q_a),
              v_at=str(v_at), prints=len(prints))
    for fee_name, rate in (("base", TAKER), ("t90", TAKER_SENS)):
        taker = cost_bps([(taker_value, rate)], q, mid0, s)
        ev["taker_" + fee_name] = taker
        for sc in SCENARIOS:
            if f[sc] is None:
                ev["maker_%s_%s" % (sc, fee_name)] = ev["D_%s_%s" % (sc, fee_name)] = None
                continue
            m = maker_cost(f[sc], rate)
            ev["maker_%s_%s" % (sc, fee_name)] = m
            ev["D_%s_%s" % (sc, fee_name)] = m - taker
    for sc in SCENARIOS:
        ev["f_" + sc] = None if f[sc] is None else str(f[sc])
    if not rejected:
        ev["maker_f0"] = maker_cost(Decimal(0), TAKER)
        ev["maker_f1"] = maker_cost(Decimal(1), TAKER)
    return ev


def quantile(sorted_vals, p):
    if not sorted_vals:
        return None
    h = (len(sorted_vals) - 1) * p
    lo = math.floor(h)
    hi = min(lo + 1, len(sorted_vals) - 1)
    return sorted_vals[lo] + (h - lo) * (sorted_vals[hi] - sorted_vals[lo])


def bootstrap(day_values, block, seed):
    """Circular day-block bootstrap: day_values is a list (one per calendar day) of event values. Each resample
    concatenates ceil(n/block) blocks of consecutive days (circular) from uniform random starts, truncated to n days,
    and takes the pooled mean over its valid events. Empty resamples are counted, never zero-filled.
    95% interval: linear-interpolated 2.5th and 97.5th percentiles of the non-empty resample means."""
    n = len(day_values)
    sums = [sum(v) for v in day_values]
    counts = [len(v) for v in day_values]
    rng = random.Random(seed)
    means, empty = [], 0
    nblocks = math.ceil(n / block)
    for _ in range(RESAMPLES):
        idx = []
        for _b in range(nblocks):
            start = rng.randrange(n)
            idx.extend((start + j) % n for j in range(block))
        idx = idx[:n]
        c = sum(counts[i] for i in idx)
        if c == 0:
            empty += 1
            continue
        means.append(sum(sums[i] for i in idx) / c)
    means.sort()
    return {"block": block, "seed": seed, "resamples": RESAMPLES, "empty_resamples": empty,
            "ci95_lower": quantile(means, 0.025), "ci95_upper": quantile(means, 0.975)}


def _mean(vals):
    return sum(vals) / len(vals) if vals else None


def analyze_panel(root, panel, days, ledger=None):
    products = PANELS[panel]
    seed = SEEDS[panel]
    events = []
    for day in days:
        for p in products:
            pdres = evaluate_product_day(root, day, p)
            for side in ("BUY", "SELL"):
                events.append(event(pdres, side))
    valid = [e for e in events if "excluded" not in e]
    nominal = len(days) * len(products) * 2
    excluded = nominal - len(valid)
    rate = excluded / nominal
    degraded = rate > DEGRADED_RATE

    def per_day(key):
        return [[e[key] for e in valid if e["day"] == d and e.get(key) is not None] for d in days]

    primary = bootstrap(per_day("D_strict_base"), PRIMARY_BLOCK, seed)
    mean_d = _mean([e["D_strict_base"] for e in valid])
    if not valid or primary["empty_resamples"] > 0:
        verdict, basis = "INCONCLUSIVE", "empty resamples (v5 section 6)" if valid else "no valid paired events"
    elif primary["ci95_upper"] < THRESHOLD:
        verdict, basis = ("INCONCLUSIVE", "DEGRADED panel cannot be MAKER SUPPORTED") if degraded else \
            ("MAKER SUPPORTED", "95% CI upper bound below -10 bps")
    elif primary["ci95_lower"] > THRESHOLD:
        verdict, basis = "MAKER NOT WORTH IT", "95% CI lower bound above -10 bps"
    else:
        verdict, basis = "INCONCLUSIVE", "95% CI contains -10 bps"
    res = {"panel": panel, "products": list(products), "seed": seed, "nominal_events": nominal,
           "valid_events": len(valid), "excluded_events": excluded, "exclusion_rate": rate, "degraded": degraded,
           "primary": dict(primary, scenario="strict", fees="maker 25 / taker 50 bps", mean_D=mean_d),
           "verdict": verdict, "verdict_basis": basis,
           "block_sensitivity": [bootstrap(per_day("D_strict_base"), b, seed) for b in SENS_BLOCKS],
           "secondary": {}, "fills": {}, "by_product_side": {}, "exclusions": {}}
    for sc in ("queue", "optimistic"):
        key = "D_%s_base" % sc
        vals = [e[key] for e in valid if e[key] is not None]
        res["secondary"][sc] = dict(bootstrap(per_day(key), PRIMARY_BLOCK, seed), mean_D=_mean(vals), n=len(vals),
                                    unavailable=sum(1 for e in valid if e[key] is None),
                                    note="secondary: cannot upgrade the primary result")
    res["taker_90bps_sensitivity"] = dict(bootstrap(per_day("D_strict_t90"), PRIMARY_BLOCK, seed),
                                          mean_D=_mean([e["D_strict_t90"] for e in valid]),
                                          note="reporting only, no verdict (v5 section 3)")
    for sc in SCENARIOS:
        fs = [Decimal(e["f_" + sc]) for e in valid if e["f_" + sc] is not None]
        res["fills"][sc] = {"n": len(fs), "mean_fraction": float(sum(fs) / len(fs)) if fs else None,
                            "any_fill": sum(1 for x in fs if x > 0), "full_fill": sum(1 for x in fs if x == 1)}
    res["fills"]["post_only_rejected"] = sum(1 for e in valid if e["rejected"])
    for p in products:
        for side in ("BUY", "SELL"):
            sub = [e for e in valid if e["product"] == p and e["side"] == side]
            res["by_product_side"]["%s %s" % (p, side)] = {
                "n": len(sub), **{"mean_D_" + sc: _mean([e["D_%s_base" % sc] for e in sub if e["D_%s_base" % sc] is not None])
                                  for sc in SCENARIOS}}
    makers = sorted(e["maker_strict_base"] for e in valid)
    res["maker_cost_p95_bps"] = quantile(makers, 0.95)
    elig = [e for e in valid if not e["rejected"]]
    res["fill_envelope"] = {"eligible_events": len(elig),
                            "mean_maker_cost_no_fill": _mean([e["maker_f0"] for e in elig]),
                            "mean_maker_cost_full_fill": _mean([e["maker_f1"] for e in elig]),
                            "mean_D_no_fill": _mean([e["maker_f0"] - e["taker_base"] for e in elig]),
                            "mean_D_full_fill": _mean([e["maker_f1"] - e["taker_base"] for e in elig])}
    ex = [e for e in events if "excluded" in e]
    by = {"reason": {}, "day": {}, "product": {}, "side": {}}
    for e in ex:
        for r in e["excluded"]:
            by["reason"][r] = by["reason"].get(r, 0) + 1
        for k in ("day", "product", "side"):
            by[k][e[k]] = by[k].get(e[k], 0) + 1
    res["exclusions"] = by
    if panel == "U":
        res["monday_subset"] = monday_subset(root, days, ledger)
    return res, events


def monday_subset(root, days, ledger):
    """Panel U descriptive Monday subset (v3 section 2): ledger-derived quantities, same rules, no verdict."""
    if ledger is None:
        return {"status": "NOT PROVIDED"}
    rows = []
    for item in ledger:
        day, p, side = item.get("date"), item.get("product"), item.get("side")
        q = dec(item.get("base_quantity"), positive=True)
        if day not in days or p not in PANELS["U"] or side not in ("BUY", "SELL") or q is None:
            rows.append({"input": item, "excluded": ["OUTSIDE_STUDY_OR_INVALID"]})
            continue
        rows.append(event(evaluate_product_day(root, day, p), side, q_override=q))
    ok = [r for r in rows if "excluded" not in r]
    return {"status": "DESCRIPTIVE ONLY", "rows": rows, "n_valid": len(ok),
            "mean_D_strict": _mean([r["D_strict_base"] for r in ok])}


def analyze(root, start, ledger=None):
    days = [(dt.date.fromisoformat(start) + dt.timedelta(days=i)).isoformat() for i in range(STUDY_DAYS)]
    out = {"version": VERSION, "registration": REGISTRATION, "registration_sha256": REGISTRATION_SHA256,
           "script_sha256": own_sha256(), "study_days": [days[0], days[-1]], "labels": "All fills CF-MODELLED",
           "panels": {}, "events": {}}
    for panel in ("E", "U"):
        res, events = analyze_panel(root, panel, days, ledger if panel == "U" else None)
        out["panels"][panel] = res
        out["events"][panel] = events
    out["decision_bearing"] = "Panel E only; Panel U is research context and never changes Panel E (v5 section 6)"
    return out


def _write_new(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("validate")
    v.add_argument("--root", required=True)
    v.add_argument("--day", action="append", required=True)
    v.add_argument("--out")
    a = sub.add_parser("analyze")
    a.add_argument("--root", required=True)
    a.add_argument("--start", required=True, help="study day 1 (UTC date)")
    a.add_argument("--out", required=True)
    a.add_argument("--monday-ledger")
    args = ap.parse_args(argv)
    if args.cmd == "validate":
        report = validate(args.root, args.day)
        data = json.dumps(report, sort_keys=True, indent=1).encode() + b"\n"
        if args.out:
            _write_new(args.out, data)
        else:
            sys.stdout.buffer.write(data)
        print("validation:", report["validation"], file=sys.stderr)
        return 0 if report["validation"] == "PASS" else 1
    ledger = None
    if args.monday_ledger:
        with open(args.monday_ledger, "rb") as fh:
            ledger = json.loads(fh.read())
    out = analyze(args.root, args.start, ledger)
    _write_new(args.out, json.dumps(out, sort_keys=True, indent=1, allow_nan=False).encode() + b"\n")
    for panel in ("E", "U"):
        r = out["panels"][panel]
        print("Panel %s: %s (%s); valid %d/%d; degraded %s" % (panel, r["verdict"], r["verdict_basis"],
              r["valid_events"], r["nominal_events"], r["degraded"]), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
