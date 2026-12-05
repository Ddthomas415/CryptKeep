"""Claude T1 review probes (2026-11-21). Not part of the repo. Run from the worktree root as a non-root user."""
from contextlib import contextmanager
import json, os, sqlite3, time
import pytest
import scripts.run_group_a_rules_refresh as rr
from services.control.group_a_systemd_policy import render_group_a_policy
from tests.test_paper_cash_entry import rules
from tests.test_refresh_paper_market_rules import config

def _setup(tmp_path, release="frozen421"):
    root = tmp_path / release; (root/"support").mkdir(parents=True)
    p = render_group_a_policy(release)
    accounts = [u.removeprefix(f"cbp-group-a-{release}-").removesuffix("-strategy.service") for u in p.services if u.endswith("-strategy.service")]
    for a in accounts:
        for d in ("runtime/config","runtime/status","data"): (root/a/d).mkdir(parents=True)
        os.chown(root/a/"runtime/status", -1, os.getegid()); (root/a/"runtime/status").chmod(0o2750)
        cfg = config(); cfg["strategy_runner"]["symbols"] = [a.split("-")[-1].upper()+"/USD"]
        (root/a/"runtime/config/user.yaml").write_text(json.dumps(cfg))
    return release, root, accounts

@contextmanager
def good_catalog():
    yield lambda s: rules(s)

def _attempted(root, a):
    db = root/a/"data/execution.sqlite"
    if not db.exists(): return False
    c = sqlite3.connect(db)
    try: return c.execute("select count(*) from market_rules_refresh_status").fetchone()[0] > 0
    except sqlite3.OperationalError: return False
    finally: c.close()

def test_probe_A_one_status_write_failure_aborts_remaining_accounts(tmp_path, monkeypatch):
    release, root, accounts = _setup(tmp_path)
    real = rr.write_status; calls = []
    def flaky(directory, row, *, status_gid):
        calls.append(row["account"])
        if len(calls) == 1: raise ValueError("status_file_group_not_inherited")
        return real(directory, row, status_gid=status_gid)
    monkeypatch.setattr(rr, "write_status", flaky)
    gid = (root/accounts[0]/"runtime/status").stat().st_gid
    with pytest.raises(ValueError):
        rr.run(release, root, catalog=good_catalog, status_gid=gid)
    refreshed = [a for a in accounts if _attempted(root, a)]
    print("refreshed accounts:", len(refreshed), "of", len(accounts))
    assert len(refreshed) == len(accounts), f"only {len(refreshed)}/9 refreshed after one status-write failure"

def test_probe_B_status_dir_0750_without_setgid_passes_precheck(tmp_path):
    release, root, accounts = _setup(tmp_path)
    d = root/accounts[0]/"runtime/status"; d.chmod(0o750)
    with rr.status_directory(d, d.stat().st_gid):
        pass   # precheck accepts 0o750 (no setgid); on Linux files then take the writer's egid unless it equals the dir gid

def test_probe_C_single_transport_failure_exits_nonzero(tmp_path, monkeypatch, capsys):
    release, root, accounts = _setup(tmp_path)
    @contextmanager
    def down():
        def f(s): raise OSError("down")
        yield f
    gid = (root/accounts[0]/"runtime/status").stat().st_gid
    out = rr.run(release, root, catalog=down, status_gid=gid)
    rc = 0 if out["ok"] or out.get("reason") == "already_running" else 1
    print("run result ok:", out["ok"], "-> main exit code", rc)
    assert rc == 0, "first transient failure exits 1 -> systemd OnFailure terminal alert before the watcher's 2-failure rule"

def test_probe_D_realistic_0750_dir_with_status_group_not_primary(tmp_path):
    """Run as a non-root user who is a SUPPLEMENTARY member of the status group (STATUS_GID env)."""
    release, root, accounts = _setup(tmp_path)
    g = int(os.environ["STATUS_GID"])
    for a in accounts:
        d = root/a/"runtime/status"; os.chown(d, -1, g); d.chmod(0o750)   # owner=writer, group=status group, no setgid
    try:
        rr.run(release, root, catalog=good_catalog, status_gid=g); err = None
    except ValueError as e:
        err = str(e)
    refreshed = [a for a in accounts if _attempted(root, a)]
    print("error:", err, "| refreshed:", len(refreshed), "/ 9")
    assert err is None and len(refreshed) == 9
