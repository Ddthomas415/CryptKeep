import os
from pathlib import Path
import subprocess
import sys

import pytest


@pytest.mark.skipif(not os.environ.get("CBP_T2_COMBINED_RENDERER"), reason="requires offline combined renderer")
def test_combined_stop_command(monkeypatch):
    import runpy
    from scripts import run_group_a_ctl as ctl

    render = runpy.run_path(os.environ["CBP_T2_COMBINED_RENDERER"])["render_group_a_policy"]
    release = "frozen42"
    policy = render(release)
    prefix = f"cbp-group-a-{release}"
    timer = prefix + "-rules-refresh.timer"
    refresh = prefix + "-rules-refresh.service"
    text = dict(policy.files)[policy.target]
    wants, = [l[6:].split() for l in text.splitlines() if l.startswith("Wants=")]
    assert timer in wants and refresh not in wants
    assert "JobTimeoutSec=40s" in text and "[Install]" not in text
    expected = {policy.target, timer, *policy.services, *policy.failure_services}
    assert len(expected) == 46 and len(policy.services) == len(policy.failure_services) == 22
    assert refresh in expected and f"{prefix}-failed@{refresh[:-8]}.service" in expected
    calls = []
    def fake(argv, **kwargs):
        calls.append(argv)
        rows = [f"Id={u}\nLoadState=loaded\nActiveState={'active' if u == timer else 'inactive'}" for u in expected]
        return subprocess.CompletedProcess(argv, 0, "\n\n".join(rows))
    monkeypatch.setattr(ctl, "render_group_a_policy", render)
    rc, receipt = ctl.control("stop", release, command=fake)
    assert calls[0] == policy.stop_argv and set(calls[0][4:]) == expected
    assert rc == 2 and receipt["states"][timer] == "active"


@pytest.mark.skipif(sys.platform != "linux" or os.geteuid() != 0 or
                    os.environ.get("CBP_ISOLATED_UID_FIXTURE") != "1",
                    reason="requires opt-in disposable Linux root fixture")
def test_distinct_inbox_principals(tmp_path):
    from services.alerts.group_a_stop_inbox import mark, read, acknowledge, acknowledged

    writer, watcher, other, readers = 60041, 60042, 60043, 60044
    inbox, cursor = tmp_path/"inbox", tmp_path/"cursor"
    inbox.mkdir()
    inbox.chmod(0o755)
    cursor.mkdir()
    os.chown(cursor, watcher, watcher)
    cursor.chmod(0o700)
    slot = inbox/"stop_failed.slot"
    slot.write_bytes(b"0"*32)
    os.chown(slot, writer, readers)
    slot.chmod(0o640)
    tmp_path.chmod(0o711)
    def exercise(uid):
        # Enter fixture before dropping privileges; reopen both child paths afterwards.
        os.chdir(tmp_path)
        os.setgroups([readers] if uid == watcher else [])
        os.setgid(uid)
        os.setuid(uid)
        fd = os.open("inbox", os.O_RDONLY | os.O_DIRECTORY)
        if uid == writer:
            mark(fd)
            with pytest.raises(PermissionError):
                os.open("cursor", os.O_RDONLY | os.O_DIRECTORY)
        elif uid == watcher:
            token = read(fd)
            assert token is not None
            with pytest.raises(PermissionError):
                mark(fd)
            with pytest.raises(PermissionError):
                Path("inbox/stop_failed.slot").unlink()
            private = os.open("cursor", os.O_RDONLY | os.O_DIRECTORY)
            acknowledge(private, token)
            assert acknowledged(private) == token
        else:
            with pytest.raises(PermissionError):
                read(fd)
    for uid in (writer, watcher, other):
        pid = os.fork()
        if not pid:
            try:
                exercise(uid)
            except BaseException:
                import traceback
                traceback.print_exc()
                os._exit(1)
            os._exit(0)
        assert os.waitpid(pid, 0)[1] == 0
