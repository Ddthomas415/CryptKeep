from contextlib import contextmanager
import json
import time
import os
import stat
import pytest

from scripts.run_group_a_rules_refresh import run, refresh_lock
from services.alerts.group_a_observations import observe_group_a_status
from services.alerts.group_a_watch import WatchFinding
from services.control.group_a_systemd_policy import render_group_a_policy
from tests.test_paper_cash_entry import rules
from tests.test_refresh_paper_market_rules import config


def test_cycle_updates_nine_accounts_and_watcher_recovers(tmp_path, monkeypatch):
    import scripts.run_group_a_rules_refresh as runner
    release = "frozen421"
    root = tmp_path / release
    (root / "support").mkdir(parents=True)
    policy = render_group_a_policy(release)
    accounts = [u.removeprefix(f"cbp-group-a-{release}-").removesuffix("-strategy.service")
                for u in policy.services if u.endswith("-strategy.service")]
    for account in accounts:
        for directory in ("runtime/config", "runtime/status", "data"):
            (root/account/directory).mkdir(parents=True)
        os.chown(root/account/"runtime/status", -1, os.getegid())
        (root/account/"runtime/status").chmod(0o2750)
        cfg = config()
        cfg["strategy_runner"]["symbols"] = [account.split("-")[-1].upper()+"/USD"]
        (root/account/"runtime/config/user.yaml").write_text(json.dumps(cfg))
    cycles = []
    fail = False
    @contextmanager
    def catalog():
        cycles.append([])
        def fetch(symbol):
            cycles[-1].append(symbol)
            if fail:
                raise OSError("synthetic unavailable")
            return rules(symbol)
        yield fetch
    def watch(seconds=0):
        return set(observe_group_a_status(release,root,now_ms=int((time.time()+seconds)*1000)+1).alerts)
    lock = root/"support/rules_refresh.flock"
    def cycle():
        return run(release,root,catalog=catalog,status_gid=(root/accounts[0]/"runtime/status").stat().st_gid)
    with refresh_lock(lock):
        assert cycle()["reason"] == "already_running"
    assert not cycles
    inode = lock.stat().st_ino
    assert cycle()["ok"]
    scope = f"cbp-group-a-{release}-{accounts[0]}"
    stale, failing = (WatchFinding(scope,c) for c in ("rules_refresh_stale","rules_refresh_failing"))
    assert stale not in watch() and stale in watch(14401)
    fail = True
    for _ in range(2):
        result = cycle()
        assert not result["ok"]
        with monkeypatch.context() as m:
            m.setattr(runner, "run", lambda *args: result)
            m.setattr("sys.argv", ["runner", release])
            assert runner.main() == 0
    assert failing in watch()
    fail = False
    assert cycle()["ok"]
    assert failing not in watch() and stale not in watch()
    assert len(cycles) == 4 and all(len(c) == 9 for c in cycles)
    assert lock.stat().st_ino == inode
    publish = runner.write_status
    def fail_one(directory, row, **kwargs):
        if row["account"] == accounts[0]:
            raise PermissionError("fixture")
        publish(directory, row, **kwargs)
    monkeypatch.setattr(runner, "write_status", fail_one)
    result = cycle()
    assert len(cycles[-1]) == 9
    assert list(result["accounts"].values()).count("ok") == 8
    assert result["accounts"][accounts[0]] == "status_write_failed"
    monkeypatch.setattr(runner, "run", lambda *args: result)
    monkeypatch.setattr("sys.argv", ["runner", release])
    assert runner.main() == 1


def test_status_publication_is_group_readable_across_replacement(tmp_path, monkeypatch):
    from scripts.run_group_a_rules_refresh import write_status
    directory = tmp_path/"status"
    directory.mkdir(mode=0o700)
    os.chown(directory, -1, os.getegid())
    directory.chmod(0o2750)
    gid = directory.stat().st_gid
    db = tmp_path/"execution.sqlite"
    db.write_bytes(b"private fixture")
    db.chmod(0o600)
    for generation in (1, 2):
        write_status(directory, {"generation":generation}, status_gid=gid)
        target = directory/"rules_refresh.json"
        assert json.loads(target.read_bytes()) == {"generation":generation}
        assert stat.S_IMODE(target.stat().st_mode) == 0o640 and target.stat().st_gid == gid
    with pytest.raises(ValueError):
        write_status(directory, {}, status_gid=gid+1)
    directory.chmod(0o750)
    with monkeypatch.context() as m:
        m.setattr("sys.platform", "linux")
        with pytest.raises(ValueError):
            write_status(directory, {}, status_gid=gid)
    directory.chmod(0o2770)
    with pytest.raises(ValueError):
        write_status(directory, {}, status_gid=gid)
    assert json.loads(target.read_bytes()) == {"generation":2}
    assert stat.S_IMODE(db.stat().st_mode) == 0o600


def test_catalog_has_one_bounded_load_and_closes_on_failure(monkeypatch):
    import sys
    from types import SimpleNamespace
    from scripts.run_group_a_rules_refresh import public_catalog
    calls = []
    class Exchange:
        def __init__(self, options):
            assert options == {"timeout": 10000, "enableRateLimit": True}
        def load_markets(self):
            calls.append("load")
            raise OSError("offline")
        def close(self):
            calls.append("close")
    monkeypatch.setitem(sys.modules, "ccxt", SimpleNamespace(coinbase=Exchange, NetworkError=OSError))
    import pytest
    with public_catalog() as fetch:
        for symbol in ("BTC-USD", "ETH-USD"):
            with pytest.raises(OSError, match="public_catalog_unavailable"):
                fetch(symbol)
    assert calls == ["load","close"]


def test_reader_group_is_release_scoped_and_only_on_watcher():
    from services.control.group_a_unit_composition import compose_group_a_units, ENTRYPOINTS
    from services.control.group_a_systemd_policy import refresh_reader_group
    release = "frozen421"
    group = refresh_reader_group(release)
    assert group != refresh_reader_group("frozen422")
    units = compose_group_a_units(release, service_user="cbp-ga-paper", alert_user="cbp-ga-watch",
                                  runtime_sources={path: "a"*64 for path in ENTRYPOINTS})
    assert [name for name, body in units.files if f"SupplementaryGroups={group}\n" in body] == [
        f"cbp-group-a-{release}-watcher.service"]


def test_isolated_linux_two_user_status_boundary(tmp_path):
    """Opt-in only in a disposable root-capable Linux fixture, never the real release."""
    import sys
    if sys.platform != "linux" or os.geteuid() != 0 or os.environ.get("CBP_ISOLATED_UID_FIXTURE") != "1":
        pytest.skip("requires opt-in disposable Linux UID/GID fixture")
    from scripts.run_group_a_rules_refresh import write_status
    writer, reader, group = 60031, 60032, 60033
    status = tmp_path/"status"
    status.mkdir()
    os.chown(status, writer, group)
    status.chmod(0o2750)
    db = tmp_path/"execution.sqlite"
    db.write_bytes(b"private fixture")
    os.chown(db, writer, writer)
    db.chmod(0o600)
    tmp_path.chmod(0o711)

    def as_user(uid, groups, action):
        child = os.fork()
        if child == 0:
            try:
                os.chdir(tmp_path)
                os.setgroups(groups)
                os.setgid(uid)
                os.setuid(uid)
                action()
            except BaseException:
                os._exit(1)
            os._exit(0)
        assert os.waitpid(child, 0)[1] == 0

    from pathlib import Path
    for seq in (1, 2):
        as_user(writer, [], lambda: write_status(Path("status"), {"seq":seq}, status_gid=group))
        def read_only():
            assert json.loads(Path("status/rules_refresh.json").read_bytes()) == {"seq":seq}
            with pytest.raises(PermissionError):
                Path("execution.sqlite").read_bytes()
            with pytest.raises(PermissionError):
                Path("status/rules_refresh.json").open("w")
        as_user(reader, [group], read_only)
