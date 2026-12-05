"""Offline tests of smoke_health.evaluate() (pure) and the alert-repeat rule. Run: python3 test_smoke_health.py"""
import copy, sys
sys.path.insert(0, ".")
import smoke_health as h
REL = "sm261129d01"; p = f"cbp-smoke-{REL}"
SIX = [f"{p}-breakout-default-btc-paper.service", f"{p}-breakout-default-btc-strategy.service", f"{p}-publisher.service",
       f"{p}-rules-refresh.service", f"{p}-rules-refresh.timer", f"{p}.target"]
TIMER, CUT, TARGET = f"{p}-cutoff.timer", f"{p}-cutoff.service", f"{p}.target"
CUTOFF = 1796039880.0
def units(active=True, started=True):
    u = {x: {"LoadState": "loaded", "ActiveState": "active" if active else "inactive", "Result": "success", "NRestarts": "0",
             "InactiveExitTimestamp": "@1796038680" if started else "",
             "ActiveEnterTimestamp": "@1796038680" if started else ""} for x in SIX}
    u[f"{p}-rules-refresh.service"]["ActiveState"] = "inactive"
    u[TIMER] = {"LoadState": "loaded", "ActiveState": "active", "Result": "success", "NextElapseUSecRealtime": "@1796039880"}
    u[CUT] = {"LoadState": "loaded", "ActiveState": "inactive", "Result": "success"}
    return u
NOW = CUTOFF - 600
FILES = {"strategy_status": NOW - 10, "paper_status": NOW - 5, "publisher_snapshot": NOW - 3}
RULES = {"ok": True, "last_success_ts": NOW - 120, "consecutive_failures": 0}
def run(now=NOW, u=None, files=None, rules=RULES, disk=0.5, prev=None):
    prev = now - 300 if prev is None else prev
    return h.evaluate(now, u or units(), SIX, TIMER, TARGET, CUTOFF, FILES if files is None else files, rules, disk, prev, CUT)
cases = []
def case(name, result, want_phase, want):
    phase, conds = result
    ok = phase == want_phase and (conds == [] if want == [] else all(any(c.startswith(w) for c in conds) for w in want))
    cases.append(ok); print(("ok  " if ok else "BAD ") + f"{name}: {phase} {conds}")
case("healthy running", run(), "running", [])
case("before start, timer armed", run(u=units(active=False, started=False)), "pre", [])
u = units(); u[SIX[1]].update(ActiveState="failed", Result="exit-code")
case("strategy crashed", run(u=u), "running", ["unit_failed." + SIX[1], "unit_not_active." + SIX[1]])
u = units(); u[SIX[0]]["NRestarts"] = "1"
case("paper restarted", run(u=u), "running", ["unit_restarted." + SIX[0]])
case("paper status stale (16 min)", run(files=dict(FILES, paper_status=NOW - 16 * 60)), "running", ["stale.paper_status"])
case("publisher snapshot missing", run(files=dict(FILES, publisher_snapshot=None)), "running", ["missing.publisher_snapshot"])
case("rules never succeeded", run(rules={"ok": False, "last_success_ts": None, "consecutive_failures": 2}), "running", ["rules_not_fresh", "rules_refresh_failing"])
case("rules from the future", run(rules=dict(RULES, last_success_ts=NOW + 3600)), "running", ["rules_not_fresh"])
case("rules status unreadable", run(rules=None), "running", ["rules_status_unreadable"])
case("disk 5% free", run(disk=0.05), "running", ["disk_low"])
u = units(); u[TIMER]["ActiveState"] = "inactive"
case("cutoff timer disarmed", run(u=u), "running", ["cutoff_timer_not_armed"])
u = units(); u[TIMER]["NextElapseUSecRealtime"] = "@1796043480"
case("cutoff moved", run(u=u), "running", ["cutoff_time_changed"])
case("checks missed (last 20 min ago)", run(prev=NOW - 1200), "running", ["health_checks_missed"])
case("after cutoff +60 s, still stopping: no alert yet", run(now=CUTOFF + 60, u=units()), "post", [])
case("after cutoff +80 s, still running", run(now=CUTOFF + 80, u=units()), "post", ["cutoff_late.unit_still_running"])
u = units(active=False); u[CUT]["Result"] = "exit-code"
case("cutoff service failed (e.g. denied)", run(now=CUTOFF + 90, u=u), "post", ["cutoff_service_failed"])
case("after cutoff, all stopped", run(now=CUTOFF + 90, u=units(active=False)), "post", [])
# payload accepted by the reviewed sender's validator, for every condition token
sys.path.insert(0, "/opt/mrev"); from services.alerts.group_a_slack import _valid_payload
toks = ["unit_failed." + SIX[1], "cutoff_late.unit_still_running." + SIX[5], "test_alert_please_confirm_receipt", "health_checks_missed"]
ok = all(_valid_payload({"scope": h.token(f"smoke-{REL}"), "condition": h.token(t), "first_observed_ms": 1796039880000}) for t in toks)
cases.append(ok); print(("ok  " if ok else "BAD ") + "alert payloads accepted by the reviewed Slack sender's validator")

# ---- severity: critical -> automatic stop request; warning -> 30-min response window ----
sev = lambda c, ph="running": h.severity(c, ph)
checks = [
 ("strategy crashed is critical", sev("unit_failed." + SIX[1]) == "critical"),
 ("unit not active is critical", sev("unit_not_active." + SIX[0]) == "critical"),
 ("unexpected restart is critical", sev("unit_restarted." + SIX[0]) == "critical"),
 ("failed rules-refresh run is a warning (fails closed)", sev("unit_failed." + SIX[3]) == "warning"),
 ("status file stale 15-30 min is a warning", sev("stale.paper_status") == "warning"),
 ("status file stale over 30 min is critical", sev("stale_critical.paper_status") == "critical"),
 ("rules not fresh is a warning", sev("rules_not_fresh") == "warning"),
 ("disk 5-10% is a warning, under 5% critical", sev("disk_low") == "warning" and sev("disk_critical") == "critical"),
 ("cutoff disarmed while running is critical", sev("cutoff_timer_not_armed") == "critical"),
 ("late cutoff is critical", sev("cutoff_late.unit_still_running." + SIX[0], "post") == "critical"),
 ("missed health checks is a warning", sev("health_checks_missed") == "warning"),
 ("before start everything is a warning (nothing to stop)", sev("cutoff_timer_not_armed", "pre") == "warning"),
 ("after cutoff a failed unit is a warning", sev("unit_failed." + SIX[1], "post") == "warning"),
]
for name, ok in checks:
    cases.append(ok); print(("ok  " if ok else "BAD ") + name)
case("status stale 35 min while running", run(files=dict(FILES, paper_status=NOW - 35 * 60)), "running", ["stale_critical.paper_status"])
case("disk 3% free", run(disk=0.03), "running", ["disk_critical"])
for v, want in (("@1796039880", 1796039880.0), ("Mon 2026-11-30 11:58:00 UTC", 1796039880.0), ("2026-11-30 11:58:00 UTC", 1796039880.0), ("n/a", None), ("", None)):
    ok = h.unix(v) == want; cases.append(ok); print(("ok  " if ok else "BAD ") + f"timestamp parse {v!r} -> {h.unix(v)}")
print(f"{sum(cases)}/{len(cases)} as expected"); sys.exit(0 if all(cases) else 1)
