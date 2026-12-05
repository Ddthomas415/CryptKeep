from __future__ import annotations
import os
import sqlite3, time, json
from dataclasses import asdict
from pathlib import Path
from typing import Optional

from services.os.app_paths import data_dir, ensure_dirs
from services.markets.models import MarketRules

def _exec_db_from_trading_yaml(path: str = "config/trading.yaml") -> str:
    env_db = os.environ.get("EXEC_DB_PATH") or os.environ.get("CBP_DB_PATH")
    if env_db:
        return str(env_db)
    try:
        import yaml
        cfg = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
        ex = (cfg.get("execution") or {})
        ensure_dirs()
        return str(ex.get("db_path") or (data_dir() / "execution.sqlite"))
    except Exception:
        ensure_dirs()
        return str(data_dir() / "execution.sqlite")

def _connect(exec_db: str) -> sqlite3.Connection:
    Path(exec_db).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(exec_db, timeout=30)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL;")
    c.execute("PRAGMA synchronous=NORMAL;")
    return c

def ensure_schema(exec_db: str) -> None:
    with _connect(exec_db) as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS market_rules_cache(
          venue TEXT NOT NULL,
          canonical_symbol TEXT NOT NULL,
          updated_ts REAL NOT NULL,
          rules_json TEXT NOT NULL,
          PRIMARY KEY (venue, canonical_symbol)
        );
        """)
        c.execute("CREATE INDEX IF NOT EXISTS idx_mrc_updated ON market_rules_cache(updated_ts);")

def upsert(exec_db: str, rules: MarketRules) -> None:
    ensure_schema(exec_db)
    payload = json.dumps(asdict(rules), ensure_ascii=False)
    with _connect(exec_db) as c:
        c.execute(
            "INSERT INTO market_rules_cache(venue, canonical_symbol, updated_ts, rules_json) VALUES(?,?,?,?) "
            "ON CONFLICT(venue, canonical_symbol) DO UPDATE SET updated_ts=excluded.updated_ts, rules_json=excluded.rules_json",
            (rules.venue, rules.canonical_symbol, float(time.time()), payload)
        )

def record_refresh_attempt(exec_db, venue, symbol, *, ok, reason_code):
    now = time.time()
    with _connect(exec_db) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS market_rules_refresh_status(
            venue TEXT NOT NULL, symbol TEXT NOT NULL, attempted_ts REAL NOT NULL,
            ok INTEGER NOT NULL, reason_code TEXT NOT NULL, consecutive_failures INTEGER NOT NULL,
            last_success_ts REAL, PRIMARY KEY(venue,symbol))""")
        c.execute("""INSERT INTO market_rules_refresh_status VALUES(?,?,?,?,?,?,?)
            ON CONFLICT(venue,symbol) DO UPDATE SET attempted_ts=excluded.attempted_ts,
            ok=excluded.ok, reason_code=excluded.reason_code,
            consecutive_failures=CASE WHEN excluded.ok THEN 0 ELSE consecutive_failures+1 END,
            last_success_ts=COALESCE(excluded.last_success_ts,last_success_ts)""",
            (venue,symbol,now,int(ok),reason_code,int(not ok),now if ok else None))
        return _refresh_status(c, venue, symbol)


def _refresh_status(connection, venue, symbol):
    row = connection.execute(
        "SELECT consecutive_failures,last_success_ts FROM market_rules_refresh_status WHERE venue=? AND symbol=?",
        (venue, symbol),
    ).fetchone()
    if row is None:
        raise ValueError("missing_refresh_receipt")
    return dict(row)


def refresh_status(exec_db, venue, symbol):
    with _connect(exec_db) as c:
        return _refresh_status(c, venue, symbol)


def get(exec_db: str, venue: str, canonical_symbol: str) -> Optional[MarketRules]:
    ensure_schema(exec_db)
    with _connect(exec_db) as c:
        r = c.execute(
            "SELECT rules_json FROM market_rules_cache WHERE venue=? AND canonical_symbol=?",
            (venue.lower().strip(), canonical_symbol.upper().strip())
        ).fetchone()
        if not r:
            return None
        d = json.loads(str(r["rules_json"]))
        return MarketRules(**d)

def is_fresh(exec_db: str, venue: str, canonical_symbol: str, ttl_s: float) -> bool:
    ensure_schema(exec_db)
    with _connect(exec_db) as c:
        r = c.execute(
            "SELECT updated_ts FROM market_rules_cache WHERE venue=? AND canonical_symbol=?",
            (venue.lower().strip(), canonical_symbol.upper().strip())
        ).fetchone()
        if not r:
            return False
        return (float(time.time()) - float(r["updated_ts"])) <= float(ttl_s)

def any_fresh(exec_db: str, ttl_s: float) -> bool:
    ensure_schema(exec_db)
    with _connect(exec_db) as c:
        r = c.execute("SELECT MAX(updated_ts) AS mx FROM market_rules_cache").fetchone()
        if not r or r["mx"] is None:
            return False
        return (float(time.time()) - float(r["mx"])) <= float(ttl_s)

def default_exec_db() -> str:
    return _exec_db_from_trading_yaml()
