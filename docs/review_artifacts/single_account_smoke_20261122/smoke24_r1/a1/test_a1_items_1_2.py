"""Offline tests for 24 h assignment items 1 and 2 (A1 health checker).

Item 1: Result is judged only for unit types that define it (a systemd 255 Target has no Result).
Item 2: the critical stop request does not depend on free space or on evidence writes; an evidence-write failure is
reported, never blocking; a failed request is itself critical. The ENOSPC cases use real size-limited tmpfs mounts
and need root (they are skipped, and counted as not run, otherwise).

Run: python3 -B test_a1_items_1_2.py [module_dir]   (module_dir defaults to this directory; pass the original A1
directory to show which cases fail before the change)."""
import importlib.util, json, os, subprocess, sys, tempfile, time
from pathlib import Path

MOD_DIR = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("smoke_health_under_test", MOD_DIR / "smoke_health.py")
h = importlib.util.module_from_spec(spec); spec.loader.exec_module(h)

REL = "sm261129d01"; p = f"cbp-smoke-{REL}"
SIX = [f"{p}-breakout-default-btc-paper.service", f"{p}-breakout-default-btc-strategy.service", f"{p}-publisher.service",
       f"{p}-rules-refresh.service", f"{p}-rules-refresh.timer", f"{p}.target"]
TIMER, CUT, TARGET, CRIT = f"{p}-cutoff.timer", f"{p}-cutoff.service", f"{p}.target", f"cbp-health-{REL}-critical-stop.service"
CUTOFF = 1796039880
results = []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("ok   " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


def realistic_units(strategy_result="success", strategy_active="active"):
    """What systemctl show --property=... returns under systemd 255: a Target has no Result and no NRestarts."""
    u = {}
    for x in SIX:
        u[x] = {"Id": x, "LoadState": "loaded", "ActiveState": "active", "SubState": "running", "Result": "success",
                "NRestarts": "0", "InactiveExitTimestamp": "@1796038680", "ActiveEnterTimestamp": "@1796038680"}
    u[f"{p}-rules-refresh.service"].update(ActiveState="inactive", SubState="dead")
    u[f"{p}-rules-refresh.timer"].pop("NRestarts")
    u[TARGET] = {"Id": TARGET, "LoadState": "loaded", "ActiveState": "active", "SubState": "active",
                 "InactiveExitTimestamp": "@1796038680", "ActiveEnterTimestamp": "@1796038680"}      # no Result key
    u[SIX[1]].update(Result=strategy_result, ActiveState=strategy_active)
    u[TIMER] = {"Id": TIMER, "LoadState": "loaded", "ActiveState": "active", "SubState": "waiting", "Result": "success",
                "NextElapseUSecRealtime": f"@{CUTOFF}"}
    u[CUT] = {"Id": CUT, "LoadState": "loaded", "ActiveState": "inactive", "SubState": "dead", "Result": "success"}
    u[CRIT] = {"Id": CRIT, "LoadState": "loaded", "ActiveState": "inactive", "SubState": "dead", "Result": "success"}
    return u


NOW = CUTOFF - 3600
FILES = {"strategy_status": NOW - 10, "paper_status": NOW - 5, "publisher_snapshot": NOW - 3}
RULES = {"ok": True, "last_success_ts": NOW - 120, "consecutive_failures": 0}


def ev(u):
    return h.evaluate(NOW, u, SIX, TIMER, TARGET, CUTOFF, FILES, RULES, 0.5, NOW - 300, CUT, CRIT)


def crit(phase, conds):
    return [c for c in conds if h.severity(c, phase) == "critical"]


# ---------------- item 1 ----------------
phase, conds = ev(realistic_units())
check("item1: healthy running release, target without Result -> no conditions", phase == "running" and conds == [], conds)
phase, conds = ev(realistic_units(strategy_result="exit-code", strategy_active="failed"))
check("item1: a failed service is still critical", f"unit_failed.{SIX[1]}" in crit(phase, conds), conds)
u = realistic_units(); u[TARGET]["LoadState"] = "not-found"
phase, conds = ev(u)
check("item1: target not loaded is still critical", f"unit_not_loaded.{TARGET}" in crit(phase, conds), conds)
u = realistic_units(); u[TARGET]["ActiveState"] = "inactive"
phase, conds = ev(u)
check("item1: target inactive while running is still critical", f"unit_not_active.{TARGET}" in crit(phase, conds), conds)
u = realistic_units(); del u[CRIT]["Result"]
phase, conds = ev(u)
check("item1: a service missing Result is still judged (critical_stop_failed)", "critical_stop_failed" in conds, conds)


# ---------------- item 2 ----------------
# The changed module takes a pinned run record (item 5); the original takes the release name. Both are driven here.
FAKE_REC = {"inputs": {"release": REL, "times": {"cutoff": CUTOFF}}, "derived": {"six": SIX}}
if hasattr(h, "load_record"):
    h.load_record = lambda path, sha: FAKE_REC
    ARGV = ["smoke_health.py", "check", "/nonexistent/run_record.json", "0" * 64]
else:
    ARGV = ["smoke_health.py", "check", REL]


def fake_env(root, strategy_failed=True):
    """Units dir with the frozen cutoff pair, a fake systemctl, and A1's log/stop-request folders under root."""
    root = Path(root)
    units_dir = root / "units"; units_dir.mkdir(parents=True, exist_ok=True)
    (units_dir / f"{p}-cutoff.timer").write_text("[Timer]\nOnCalendar=2026-11-30 11:58:00 UTC\n")
    (units_dir / f"{p}-cutoff.service").write_text(
        "[Service]\nExecStart=/usr/bin/systemctl --system --no-ask-password stop -- " + " ".join(SIX) + "\n")
    u = realistic_units(strategy_result="exit-code" if strategy_failed else "success",
                        strategy_active="failed" if strategy_failed else "active")
    blocks = "\n".join("\n".join(f"{k}={v}" for k, v in b.items()) + "\n" for b in u.values())
    show = root / "show.txt"; show.write_text(blocks)
    sc = root / "systemctl"; sc.write_text(f"#!/bin/sh\ncat '{show}'\n"); sc.chmod(0o755)
    return units_dir, sc


def run_main(tmp_root, fs_root, sends):
    """Run main() once with the module's paths redirected: evidence and stop requests on fs_root."""
    units_dir, sc = fake_env(tmp_root)
    log_dir = Path(fs_root) / "log"; req_dir = Path(fs_root) / "stop-request"
    for d in (log_dir, req_dir):
        d.mkdir(parents=True, exist_ok=True)
    st = Path(tmp_root) / "state"
    P = {"units_dir": units_dir, "strategy_status": st / "s", "paper_status": st / "p", "publisher_snapshot": st / "pub",
         "rules_status": st / "rules.json", "log_dir": log_dir, "release": st, "credential": st / "cred",
         "stop_request_dir": req_dir, "critical_unit": CRIT, "disk_path": Path(fs_root)}
    h.paths = lambda rec: dict(P)
    h.send = lambda rel, cond, *rest: (sends.append(cond), {"ok": True})[1]
    os.environ["SYSTEMCTL"] = str(sc)
    real_time = h.time.time
    h.time.time = lambda: float(NOW)
    try:
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                rc = h.main(ARGV)
            except Exception as e:                  # the pre-change code can crash here
                rc = f"raised {type(e).__name__}: {e}"
    finally:
        h.time.time = real_time
    out = buf.getvalue().strip().splitlines()
    try:
        summary = json.loads(out[-1]) if out else {}
    except ValueError:
        summary = {}
    return rc, summary, sorted(req_dir.iterdir()), log_dir


def fill(fs_root):
    """Fill a filesystem completely (data blocks), as the health user would see it."""
    fd = os.open(Path(fs_root) / "filler", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        while True:
            os.write(fd, b"\0" * 4096)              # unbuffered: no deferred flush can raise later
    except OSError:
        pass
    finally:
        os.close(fd)


def mount_tmpfs(path, opts):
    path.mkdir(parents=True, exist_ok=True)
    return subprocess.run(["mount", "-t", "tmpfs", "-o", opts, "tmpfs", str(path)], capture_output=True).returncode == 0


def umount(path):
    subprocess.run(["umount", str(path)], capture_output=True)


with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    # Baseline on an ordinary filesystem: a critical condition creates exactly one request, and evidence is written.
    sends = []
    rc, summ, reqs, log_dir = run_main(td / "base", td / "base_fs", sends)
    check("item2: ordinary disk, critical -> one stop request", len(reqs) == 1 and reqs[0].name.startswith("REQUEST-"), reqs)
    check("item2: ordinary disk, evidence written (RUN.jsonl, state.json)",
          (log_dir / "RUN.jsonl").exists() and (log_dir / "state.json").exists())
    check("item2: ordinary disk, critical alert sent", any(c.startswith("critical-auto-stop.unit_failed.") for c in sends), sends)

    # Unreadable state file must not block the check or the request.
    sends = []
    sf = td / "corrupt_fs" / "log"; sf.mkdir(parents=True); (sf / "state.json").write_text('{"errors": 0, "alerts": {')
    rc, summ, reqs, _ = run_main(td / "corrupt", td / "corrupt_fs", sends)
    check("item2: corrupt state.json -> request still made", len(reqs) == 1, f"rc={rc} reqs={reqs}")
    check("item2: corrupt state.json -> reported as state_unreadable", "state_unreadable" in (summ.get("conditions") or []), summ)

    # Free space unknown (statvfs fails): treated as critical, request made, alert sent in the same run.
    sends = []
    rc, summ, reqs, _ = run_main(td / "nodisk", td / "nodisk_fs", sends)
    P2 = h.paths(None); P2["disk_path"] = td / "does-not-exist"; h.paths = lambda rec: dict(P2)
    for r in reqs:
        r.unlink()
    sends.clear()
    import io, contextlib
    h.send = lambda rel, cond, *rest: (sends.append(cond), {"ok": True})[1]
    rt = h.time.time; h.time.time = lambda: float(NOW + 600)
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            rc2 = h.main(ARGV)
        except Exception as e:
            rc2 = f"raised {type(e).__name__}"
    h.time.time = rt
    reqs2 = sorted((td / "nodisk_fs" / "stop-request").iterdir())
    check("item2: free space unknown -> request made and disk_critical alerted in the same run",
          isinstance(rc2, int) and len(reqs2) == 1 and "critical-auto-stop.disk_critical" in sends, f"rc={rc2} sends={sends} reqs={reqs2}")

    if os.geteuid() != 0:
        print("SKIP item2 tmpfs ENOSPC cases: need root to mount tmpfs")
        results.append(("item2: tmpfs cases", False))
    else:
        # Full data blocks: request still created (zero-byte entry), evidence fails with ENOSPC, reported not raised.
        fs = td / "full"
        if not mount_tmpfs(fs, "size=256k,mode=0755"):
            check("item2: tmpfs mount", False)
        else:
            try:
                (fs / "log").mkdir(); (fs / "stop-request").mkdir()
                fill(fs)
                probe_ok = True
                try:
                    (fs / "log" / "probe").write_text("x" * 8192)
                except OSError as e:
                    probe_ok = e.errno != 28
                check("item2: tmpfs is really full (data write -> ENOSPC)", not probe_ok)
                sends = []
                rc, summ, reqs, log_dir = run_main(td / "full_env", fs, sends)
                check("item2: full disk -> exactly one REQUEST-* entry, no leftover temporary file",
                      len(reqs) == 1 and reqs[0].name.startswith("REQUEST-"), f"rc={rc} reqs={[r.name for r in reqs]}")
                check("item2: full disk -> request is a zero-byte entry", len(reqs) == 1 and reqs[0].stat().st_size == 0)
                ef = summ.get("evidence_write_failed") or []
                check("item2: full disk -> evidence failure reported (ENOSPC), not raised",
                      isinstance(rc, int) and any("No space left" in x for x in ef), f"rc={rc} summary={summ}")
                check("item2: full disk -> nonzero exit so the journal shows the failed check", rc == 1, rc)
                check("item2: full disk -> critical alert and evidence warning both sent",
                      any(c.startswith("critical-auto-stop.") for c in sends) and "warning.evidence_write_failed" in sends, sends)
                check("item2: full disk -> previous state file not corrupted",
                      not (log_dir / "state.json").exists() or json.loads((log_dir / "state.json").read_text()) is not None)
            finally:
                umount(fs)
        # No inode left: the request itself fails -> critical_stop_request_failed alert (manual stop needed).
        fs = td / "noinode"
        if not mount_tmpfs(fs, "size=256k,nr_inodes=3,mode=0755"):
            check("item2: tmpfs (nr_inodes) mount", False)
        else:
            try:
                (fs / "log").mkdir(); (fs / "stop-request").mkdir()
                n = 0
                while True:
                    try:
                        (fs / f"x{n}").touch(); n += 1
                    except OSError:
                        break
                sends = []
                rc, summ, reqs, _ = run_main(td / "noinode_env", fs, sends)
                check("item2: no inode -> no request could be created", len(reqs) == 0, reqs)
                check("item2: no inode -> failure is critical and alerted as manual stop needed",
                      "critical-manual-stop-needed.critical_stop_request_failed" in sends
                      and h.severity("critical_stop_request_failed", "running") == "critical", sends)
                check("item2: no inode -> request error recorded in output", bool(summ.get("critical_stop_request_error")), summ)
            finally:
                umount(fs)

# Alert names stay acceptable to the reviewed Slack sender's validator.
sys.path.insert(0, "/opt/mrev")
try:
    from services.alerts.group_a_slack import _valid_payload
    names = ["critical-manual-stop-needed.critical_stop_request_failed", "warning.evidence_write_failed",
             "warning.state_unreadable", f"critical-auto-stop.unit_failed.{SIX[1]}"]
    check("alert payloads accepted by the reviewed sender's validator",
          all(_valid_payload({"scope": h.token(f"smoke-{REL}"), "condition": h.token(n), "first_observed_ms": 1}) for n in names))
except ImportError:
    print("SKIP validator check: services.alerts.group_a_slack not importable from /opt/mrev")

passed = sum(ok for _, ok in results)
print(f"{passed}/{len(results)} passed")
sys.exit(0 if passed == len(results) else 1)
