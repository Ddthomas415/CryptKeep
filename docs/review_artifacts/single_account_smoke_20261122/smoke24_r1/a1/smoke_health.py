#!/usr/bin/env python3
"""Read-only health check for one single-account paper smoke release (amendment A1).

Runs every 5 minutes from cbp-health-<release>.timer as the run record's unprivileged health account.
It reads: unit properties over D-Bus (systemctl show), file modification times of the processes'
status files, the rules-refresh status file (readable by the release reader group by design) and free
disk. It writes only to its own log directory and sends Slack alerts via the existing reviewed sender.
It cannot stop, start, restart or modify any unit or process: it has no polkit rule, no capabilities,
a different UID and a read-only view of the filesystem.

  smoke_health.py check RECORD SHA256        one check (what the timer runs)
  smoke_health.py test-alert RECORD SHA256   send one test alert (to confirm Slack delivery before a run)
RECORD is the frozen run record (run_record.py, item 5) installed beside this script; SHA256 pins its bytes.
Every release-specific path and unit name comes from it (item 4: R4 isolated layout under /srv/cryptkeep-smoke).
"""
import json, os, re, shutil, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))   # -I drops the script directory; run_record.py sits beside us
import run_record

FRESH_S = 15 * 60          # status files must have been rewritten within 15 min while running
RULES_TTL_S = 6 * 3600     # services/markets/rules.py DEFAULT_TTL_S
GAP_S = 12 * 60            # a previous check older than this means checks were missed
REALERT_S = 30 * 60        # repeat an unresolved alert every 30 min
STOP_BUDGET_S = 75         # cutoff service TimeoutStartSec
DISK_MIN_FREE = 0.10       # warning below 10% free
DISK_CRIT_FREE = 0.05      # critical below 5% free (SQLite write risk)
STALE_CRIT_S = 30 * 60     # a status file not rewritten for 30 min means a hung component: critical
MISSING_GRACE_S = 15 * 60  # a status file still missing 15 min after the target became active: critical
RESTOP_S = 120             # re-request a critical stop only if units are still active after this long

# Severity. CRITICAL -> immediate automatic stop request plus alert. WARNING -> alert, 30-min response window.
CRITICAL = ("unit_failed.", "unit_not_active.", "unit_restarted.", "unit_not_loaded.", "stale_critical.",
            "missing_critical.", "cutoff_timer_not_armed", "cutoff_time_changed", "cutoff_late.",
            "cutoff_service_failed", "disk_critical", "critical_stop_failed", "critical_stop_request_failed")
# systemd 255 unit types whose D-Bus interface defines Result. A Target (and Slice, Device) has none, so a missing
# Result on those types is not a failure (item 1). Every other check (LoadState, ActiveState) still applies to them.
RESULT_TYPES = (".service", ".timer", ".path", ".socket", ".mount", ".swap", ".automount", ".scope")


def has_result(unit):
    return unit.endswith(RESULT_TYPES)


def severity(cond, phase):
    if phase == "pre":
        return "warning"   # target never started: nothing is running, so nothing to stop (e.g. the test alert before arming)
    if cond.startswith("unit_failed.") and (cond.endswith("rules-refresh.service") or phase == "post"):
        return "warning"   # a failed refresh run fails closed (no trading on expired rules); after cutoff all are stopped anyway
    return "critical" if cond.startswith(CRITICAL) else "warning"
MESSAGE = "CryptKeep Group A paper alert"   # the reviewed sender accepts only this message text


def paths(rec):
    d = rec["derived"]; st = Path(d["state_dir"]); acct = Path(d["account_dir"]); base = Path(d["health_base"])
    return {
        "units_dir": Path("/etc/systemd/system"),
        "strategy_status": acct / "runtime/flags/strategy_runner.status.json",
        "paper_status": acct / "runtime/flags/paper_engine.status.json",
        "publisher_snapshot": st / "support/publisher/runtime/snapshots/system_status.latest.json",
        "rules_status": acct / "runtime/status/rules_refresh.json",
        "log_dir": base / "log",
        "release": Path(d["release_dir"]),
        "credential": Path(f"/run/credentials/{d['health_units']['service']}/slack-webhook"),
        "stop_request_dir": base / "stop-request",
        "critical_unit": d["health_units"]["critical_service"],
        "disk_path": Path(rec["inputs"]["smoke_root"]),
    }


def load_record(path, sha):
    return run_record.load(path, sha)


def frozen_plan(rel, units_dir, rec=None):
    """Cutoff time and the six stop operands, read from the installed reviewed unit files. With a run record, they
    must equal the record's cutoff and six operands, or the check fails (it is an error, alerted from the 2nd run)."""
    p = f"cbp-smoke-{rel}"
    timer = (units_dir / f"{p}-cutoff.timer").read_text()
    svc = (units_dir / f"{p}-cutoff.service").read_text()
    cal = re.search(r"^OnCalendar=(\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d):(\d\d) UTC$", timer, re.M)
    exe = re.search(r"^ExecStart=/usr/bin/systemctl --system --no-ask-password stop -- (.+)$", svc, re.M)
    if not cal or not exe:
        raise ValueError("frozen cutoff units unreadable")
    import calendar
    cutoff = calendar.timegm(tuple(int(x) for x in cal.groups()) + (0, 0, 0))
    six = exe.group(1).split()
    if len(six) != 6:
        raise ValueError("cutoff stop list is not six units")
    if rec is not None and (cutoff != rec["inputs"]["times"]["cutoff"] or six != rec["derived"]["six"]):
        raise ValueError("installed cutoff units differ from the run record")
    return cutoff, six, f"{p}-cutoff.timer", f"{p}-cutoff.service", f"{p}.target"


def systemctl_show(units):
    props = "Id,LoadState,ActiveState,SubState,Result,NRestarts,InactiveExitTimestamp,ActiveEnterTimestamp,NextElapseUSecRealtime"
    out = subprocess.run([os.environ.get("SYSTEMCTL", "systemctl"), "show", "--timestamp=unix", "--property=" + props, *units],
                         capture_output=True, text=True, timeout=20)
    if out.returncode != 0:
        raise RuntimeError("systemctl show failed")
    blocks, cur = [], {}
    for line in out.stdout.splitlines():
        if not line.strip():
            if cur: blocks.append(cur); cur = {}
            continue
        k, _, v = line.partition("="); cur[k] = v
    if cur: blocks.append(cur)
    res = {b.get("Id"): b for b in blocks}
    if set(res) != set(units):
        raise RuntimeError("systemctl show returned an incomplete unit set")
    return res


def unix(v):
    """systemctl --timestamp=unix prints '@<epoch>'; accept the default 'Mon 2026-11-30 11:58:00 UTC' form too."""
    v = (v or "").strip()
    if v.startswith("@"):
        return float(v[1:])
    m = re.fullmatch(r"(?:[A-Z][a-z]{2} )?(\d{4})-(\d\d)-(\d\d) (\d\d):(\d\d):(\d\d) UTC", v)
    if m:
        import calendar
        return float(calendar.timegm(tuple(int(x) for x in m.groups()) + (0, 0, 0)))
    return None


def evaluate(now, units, six, timer, target, cutoff, files, rules, disk_free, prev_run, cutsvc=None, critunit=None):
    """Pure: returns (phase, sorted alert conditions). Every unknown is an alert, never silence."""
    c = set()
    started = unix(units[target].get("InactiveExitTimestamp")) is not None
    phase = "post" if now >= cutoff else ("running" if started else "pre")
    if prev_run is not None and now - prev_run > GAP_S:
        c.add("health_checks_missed")
    for u in six:
        if units[u].get("LoadState") != "loaded":
            c.add("unit_not_loaded." + u)
        if has_result(u) and units[u].get("Result") not in ("success",):
            c.add("unit_failed." + u)
        if units[u].get("NRestarts") not in ("0", "", None):
            c.add("unit_restarted." + u)
    if phase == "running":
        for u in six:
            if u.endswith("rules-refresh.service"):
                continue                       # oneshot: inactive between refreshes is normal
            if units[u].get("ActiveState") != "active":
                c.add("unit_not_active." + u)
        for name in ("strategy_status", "paper_status", "publisher_snapshot"):
            m = files.get(name)
            act = unix(units[target].get("ActiveEnterTimestamp"))
            if m is None:
                c.add(("missing_critical." if act is not None and now - act > MISSING_GRACE_S else "missing.") + name)
            elif now - m > STALE_CRIT_S:
                c.add("stale_critical." + name)
            elif now - m > FRESH_S:
                c.add("stale." + name)
        if rules is None:
            c.add("rules_status_unreadable")
        else:
            ls = rules.get("last_success_ts")
            if not isinstance(ls, (int, float)) or not 0 <= now - ls <= RULES_TTL_S:
                c.add("rules_not_fresh")
            if (rules.get("consecutive_failures") or 0) >= 2:
                c.add("rules_refresh_failing")
    if phase in ("pre", "running"):
        if units[timer].get("ActiveState") != "active":
            c.add("cutoff_timer_not_armed")
        nxt = unix(units[timer].get("NextElapseUSecRealtime"))
        if nxt is None or abs(nxt - cutoff) > 1:
            c.add("cutoff_time_changed")
    if phase == "post" and now >= cutoff + STOP_BUDGET_S:
        for u in six:
            if units[u].get("ActiveState") not in ("inactive", "failed"):
                c.add("cutoff_late.unit_still_running." + u)
    if units.get(cutsvc, {}).get("Result") not in ("success",):
        c.add("cutoff_service_failed")
    if critunit and units.get(critunit, {}).get("Result") not in ("success",):
        c.add("critical_stop_failed")
    if disk_free is None or disk_free < DISK_CRIT_FREE:
        c.add("disk_critical")
    elif disk_free < DISK_MIN_FREE:
        c.add("disk_low")
    return phase, sorted(c)


def token(s):
    return re.sub(r"[^a-z0-9_.-]", "-", s.lower())[:140]


def send(rel, cond, first_ms, cred, release_dir):
    sys.path.insert(0, str(release_dir))
    from services.alerts.group_a_slack import send_group_a_slack
    url = cred.read_text().strip()
    return send_group_a_slack(cfg={"alerts": {"enabled": True, "slack_webhook_url": url}}, level="error",
                              message=MESSAGE, payload={"scope": token(f"smoke-{rel}"), "condition": token(cond),
                                                        "first_observed_ms": int(first_ms)})


def mtime(p):
    try:
        return p.stat().st_mtime
    except OSError:
        return None


def request_stop(stop_dir, now):
    """Create the critical-stop request (item 2). A zero-byte exclusive create needs a directory entry and an inode
    but no data block, and writes no evidence, so it does not depend on free space or on any evidence write. The
    path unit (DirectoryNotEmpty=) fires on the entry alone; nothing reads the request's contents."""
    req = stop_dir / f"REQUEST-{int(now)}-{os.getpid()}"
    fd = os.open(req, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    os.close(fd)
    return req


def load_state(state_f):
    """A missing, truncated or unreadable state file must never prevent the check (or a stop request)."""
    try:
        s = json.loads(state_f.read_text())
        if isinstance(s, dict) and isinstance(s.get("alerts"), dict):
            return s, None
        return {"errors": 0, "alerts": {}}, "state_invalid"
    except FileNotFoundError:
        return {"errors": 0, "alerts": {}}, None
    except (OSError, ValueError):
        return {"errors": 0, "alerts": {}}, "state_unreadable"


def write_evidence(state_f, log_dir, state, record):
    """Evidence second, best effort: a failure (e.g. ENOSPC) is returned and reported, never raised."""
    failed = []
    try:
        tmp = state_f.with_suffix(".tmp"); tmp.write_text(json.dumps(state)); os.replace(tmp, state_f)
    except OSError as e:
        failed.append("state:" + (e.strerror or type(e).__name__))
    try:
        with open(log_dir / "RUN.jsonl", "a") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
    except OSError as e:
        failed.append("run_log:" + (e.strerror or type(e).__name__))
    return failed


def alert_name(cond, phase):
    sev = severity(cond, phase)
    if cond == "critical_stop_request_failed" and sev == "critical":
        return "critical-manual-stop-needed." + cond        # the automatic stop could not be requested: run item E
    return ("critical-auto-stop." if sev == "critical" else "warning.") + cond


def main(argv):
    if len(argv) != 4 or argv[1] not in ("check", "test-alert"):
        return 2
    mode = argv[1]
    try:
        rec = load_record(argv[2], argv[3])
    except (OSError, run_record.RecordError) as e:
        print(json.dumps({"error": "run_record", "detail": str(e)})); return 3
    rel = rec["inputs"]["release"]
    P = paths(rec); log_dir = P["log_dir"]; state_f = log_dir / "state.json"; now = time.time()
    def send_(rel_, cond, first_ms, cred):        # the reviewed sender is imported from this release's tree
        return send(rel_, cond, first_ms, cred, P["release"])
    state, state_problem = load_state(state_f)
    if mode == "test-alert":
        r = send_(rel, "test_alert_please_confirm_receipt", now * 1000, P["credential"])
        print(json.dumps({"test_alert": r})); return 0 if r.get("ok") else 1
    record = {"ts": now, "release": rel}
    flag = log_dir / "send_test_alert"            # operator: touch this file as root, then start the health service once
    if flag.exists():
        try:
            r = send_(rel, "test_alert_please_confirm_receipt", now * 1000, P["credential"]); record["test_alert_ok"] = bool(r.get("ok"))
        except Exception:
            record["test_alert_ok"] = False
        try:
            flag.unlink()
        except OSError:
            record["test_alert_flag_not_removed"] = True
    try:
        cutoff, six, timer, cutsvc, target = frozen_plan(rel, P["units_dir"], rec)
        units = systemctl_show([*six, timer, cutsvc, P["critical_unit"]])
        files = {k: mtime(P[k]) for k in ("strategy_status", "paper_status", "publisher_snapshot")}
        try:
            rules = json.loads(P["rules_status"].read_text())
        except (OSError, ValueError):
            rules = None
        try:
            du = shutil.disk_usage(P["disk_path"]); disk_free = du.free / du.total
        except OSError:
            disk_free = None                           # unknown free space is treated as critical by evaluate()
        phase, conds = evaluate(now, units, six, timer, target, cutoff, files, rules, disk_free, state.get("last_run"), cutsvc,
                                P["critical_unit"])
        critical = [x for x in conds if severity(x, phase) == "critical"]
        record["critical"] = critical
        if critical:
            # Request first: nothing above writes, and evidence is written only after this block.
            still_active = any(units[u].get("ActiveState") in ("active", "activating", "reloading") for u in six)
            last = state.get("critical_stop_requested_at")
            if last is None or (still_active and now - last >= RESTOP_S):
                try:
                    req = request_stop(P["stop_request_dir"], now)
                    state["critical_stop_requested_at"] = now; record["critical_stop_requested"] = str(req)
                except OSError as e:                    # a failed request is itself critical; retried next check
                    record["critical_stop_request_error"] = e.strerror or type(e).__name__
                    conds = sorted(set(conds) | {"critical_stop_request_failed"})
        if state_problem:
            conds = sorted(set(conds) | {state_problem})
        state["errors"] = 0
        record.update(phase=phase, conditions=conds, disk_free=None if disk_free is None else round(disk_free, 4), file_mtimes=files,
                      units={u: {k: units[u].get(k) for k in ("ActiveState", "SubState", "Result", "NRestarts")} for u in units})
    except Exception as e:          # a failed check is itself an alert condition from the 2nd consecutive failure
        state["errors"] = state.get("errors", 0) + 1
        conds = ["health_check_error"] if state["errors"] >= 2 else []
        record.update(phase="unknown", conditions=conds, error=type(e).__name__)
    state["last_run"] = now
    sent = {}
    for cond in conds:
        last = state["alerts"].get(cond)
        if last is None or now - last >= REALERT_S:
            try:
                r = send_(rel, alert_name(cond, record.get("phase", "unknown")), now * 1000, P["credential"]); ok = bool(r.get("ok"))
            except Exception:
                ok = False
            sent[cond] = ok
            if ok:
                state["alerts"][cond] = now
    for cond in list(state["alerts"]):
        if cond not in conds:
            del state["alerts"][cond]          # cleared: a recurrence alerts again immediately
    record["alerts_sent"] = sent
    evidence_failed = write_evidence(state_f, log_dir, state, record)
    if evidence_failed:
        # Reported, never blocking: the stop request (if any) was already made above. The journal keeps the line
        # printed below; Slack gets one warning (repeated each check while the state file cannot be written).
        try:
            sent["evidence_write_failed"] = bool(send_(rel, "warning.evidence_write_failed", now * 1000, P["credential"]).get("ok"))
        except Exception:
            sent["evidence_write_failed"] = False
    print(json.dumps({"phase": record.get("phase"), "conditions": conds, "alerts_sent": sent,
                      "critical_stop_requested": record.get("critical_stop_requested"),
                      "critical_stop_request_error": record.get("critical_stop_request_error"),
                      "evidence_write_failed": evidence_failed}))
    return 1 if "error" in record or evidence_failed or "critical_stop_request_error" in record \
        or (sent and not all(sent.values())) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
