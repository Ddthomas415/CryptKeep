"""One public catalog refresh for the nine fixed Group A paper accounts."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import grp
import secrets
import stat
import time
import sys

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.refresh_market_rules import _existing_path, _paper_target, refresh_lock, refresh_rows
from services.control.group_a_systemd_policy import render_group_a_policy, refresh_reader_group
from services.alerts.group_a_observations import _directory
from services.markets.fetch_coinbase_ccxt import rules_from_catalog


@contextmanager
def public_catalog():
    import ccxt
    exchange = ccxt.coinbase({"enableRateLimit": True, "timeout": 10000})
    try:
        try:
            markets = exchange.load_markets()
        except (ccxt.NetworkError, OSError):
            def fetch(symbol):
                raise OSError("public_catalog_unavailable")
        else:
            def fetch(symbol):
                return rules_from_catalog(symbol, exchange, markets, ccxt.TICK_SIZE)
        yield fetch
    finally:
        close = getattr(exchange, "close", None)
        if callable(close):
            close()


@contextmanager
def status_directory(directory, status_gid):
    with _directory(directory.parts) as parent:
        info = os.fstat(parent)
        if (status_gid <= 0 or info.st_uid != os.geteuid() or info.st_gid != status_gid
                or stat.S_IMODE(info.st_mode) not in ((0o2750,) if sys.platform == "linux" else (0o750, 0o2750))):
            raise ValueError("status_directory_owner_group_or_mode")
        yield parent


def write_status(directory, row, *, status_gid):
    with status_directory(directory, status_gid) as parent:
        temp = ".rules_refresh_" + secrets.token_hex(16)
        fd = os.open(temp, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600, dir_fd=parent)
        try:
            with os.fdopen(fd, "w") as out:
                if os.fstat(fd).st_gid != status_gid:
                    raise ValueError("status_file_group_not_inherited")
                json.dump(row, out, allow_nan=False)
                out.flush()
                os.fchmod(fd, 0o640)
                os.fsync(fd)
            os.replace(temp, "rules_refresh.json", src_dir_fd=parent, dst_dir_fd=parent)
        finally:
            try:
                os.unlink(temp, dir_fd=parent)
            except FileNotFoundError:
                pass


def run(release, root, *, catalog=public_catalog, status_gid=None):
    policy = render_group_a_policy(release)
    if root.name != release or ".." in root.parts:
        raise ValueError("invalid_release_root")
    if status_gid is None:
        status_gid = grp.getgrnam(refresh_reader_group(release)).gr_gid
    prefix = policy.target.removesuffix(".target") + "-"
    targets = []
    for unit in policy.services:
        if not unit.endswith("-strategy.service"):
            continue
        account = unit.removeprefix(prefix).removesuffix("-strategy.service")
        state = root / account
        symbol = account.rsplit("-", 1)[1].upper() + "-USD"
        db, symbols = _paper_target(state, "coinbase", symbol)
        directory = state / "runtime/status"
        with status_directory(directory, status_gid):
            pass
        targets.append((account, db, symbols, directory))
    support = root / "support"
    _existing_path(support, directory=True)
    with refresh_lock(support / "rules_refresh.flock") as acquired:
        if not acquired:
            return {"ok": False, "reason": "already_running"}
        results = {}
        with catalog() as fetch:
            for account, db, symbols, directory in targets:
                with refresh_lock(db.parent / "rules_refresh.flock") as owned:
                    if not owned:
                        results[account] = "already_running"
                        continue
                    row, = refresh_rows(db, "coinbase", symbols, paper_fetch=fetch)
                    try:
                        write_status(directory, {"account": account, "release": release, "symbols": symbols,
                                             "last_attempt_ts": time.time(), "ok": row["ok"],
                                             "last_success_ts": row.get("last_success_ts"),
                                             "consecutive_failures": row.get("consecutive_failures")}, status_gid=status_gid)
                    except (OSError, ValueError):
                        results[account] = "status_write_failed"
                        continue
                    if row["ok"]:
                        results[account] = "ok"
                    elif (row.get("reason") in ("transport_failure", "refresh_or_usability_failed")
                          and type(row.get("consecutive_failures")) is int and row["consecutive_failures"] >= 1):
                        results[account] = "recorded_failure"
                    else:
                        results[account] = "receipt_failed"
        return {"ok": all(v == "ok" for v in results.values()), "accounts": results,
                "cycle_complete": all(v in ("ok", "recorded_failure") for v in results.values())}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("release")
    release = parser.parse_args().release
    try:
        result = run(release, Path("/srv/cryptkeep/state") / release)
    except Exception as exc:
        result = {"ok": False, "reason": type(exc).__name__}
    print(json.dumps(result))
    return 0 if result.get("cycle_complete") or result.get("reason") == "already_running" else 1


if __name__ == "__main__":
    raise SystemExit(main())
