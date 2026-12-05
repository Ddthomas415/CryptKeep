"""Sequence test for supervision_order.sh (24 h assignment item 3), in rehearsal mode with a fake systemctl.
Proves: pre-arm/arm -> Slack test -> owner confirmation -> critical-stop path + health timer -> target, and that
every out-of-order, repeated or unsafe step stops with exit 3 and starts nothing. Run: python3 -B test_supervision_order.py"""
import os, subprocess, sys, tempfile, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "supervision_order.sh"
REL = "sm24test001"; U = f"cbp-smoke-{REL}"
import hashlib, json
_a = 1797000000
RECORD = {"schema": "cryptkeep_smoke_run_record_v1", "kind": "smoke24", "release": REL, "smoke_root": "/srv/cryptkeep-smoke",
          "accounts": {"paper": "cbp-ga-paper", "stop": "cbp-smoke-stop", "health": "cbp-smoke-health"},
          "times": {"staging_cutoff": _a - 7200, "prearm_check_from": _a - 1800, "arm_from": _a - 900, "arm_until": _a - 60,
                    "anchor": _a, "cutoff": _a + 86280},
          "artifacts": {"manifest": {"file": "m.json", "sha256": "1" * 64}, "rule": {"file": "r.rules", "sha256": "2" * 64}},
          "journal": {"ledger": f"/root/cbp-{REL}-ledger.tsv", "receipt": f"/root/cbp-{REL}-receipt.log"}}
RAW = (json.dumps(RECORD, indent=1, sort_keys=True) + "\n").encode(); RSHA = hashlib.sha256(RAW).hexdigest()
FAKE = r'''#!/bin/bash
D=$(cd "$(dirname "$0")" && pwd); echo "$*" >> "$D/calls"
shift 2
case $1 in
  show) f="$D/state/$4.$3"
        if [ -f "$f" ]; then cat "$f"; else case $3 in ActiveState) echo inactive;; SubState) echo dead;; InactiveExitTimestampMonotonic) echo 0;; esac; fi;;
  start) shift
        for u in "$@"; do
          case $u in
            cbp-health-*-critical-stop.path|cbp-health-*.timer|*.target)
              echo active > "$D/state/$u.ActiveState"
              case $u in *.target) echo 4242 > "$D/state/$u.InactiveExitTimestampMonotonic";; esac;;
            cbp-health-*.service)
              if [ -f "$D/health/log/send_test_alert" ]; then
                rm "$D/health/log/send_test_alert"
                if [ -f "$D/slack_down" ]; then ok=false; else ok=true; fi
                printf '{"ts": %s, "test_alert_ok": %s}\n' "$(date +%s)" "$ok" >> "$D/health/log/RUN.jsonl"
              fi;;
            *) exit 1;;
          esac
        done;;
  *) exit 1;;
esac
'''
results = []
TS = lambda ago: time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(time.time() - ago))


def check(name, ok, detail=""):
    results.append(bool(ok)); print(("ok   " if ok else "FAIL ") + name + (f"  [{detail}]" if detail and not ok else ""))


def setup(d):
    d = Path(d)
    (d / "state").mkdir(); (d / "health" / "log").mkdir(parents=True); (d / "health" / "stop-request").mkdir()
    (d / "systemctl").write_text(FAKE); (d / "systemctl").chmod(0o755)
    (d / "health-ledger.tsv").write_text(TS(600) + "\tuser\tcbp-smoke-health\t998\n")
    (d / "r3-ledger.tsv").write_text(TS(500) + "\tnote\tSTAGE2_DONE\t-\n")
    (d / "record.json").write_bytes(RAW)
    return d


def step(d, name, *extra):
    env = dict(os.environ, ORDER_REHEARSAL_DIR=str(d))
    r = subprocess.run(["bash", str(SCRIPT), str(d / "record.json"), RSHA, name, *extra], env=env,
                       capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout + r.stderr


def starts(d):
    calls = (d / "calls").read_text().splitlines() if (d / "calls").exists() else []
    return [c.split(" ", 3)[3] for c in calls if c.split(" ")[2] == "start"]


def arm(d):
    with open(d / "r3-ledger.tsv", "a") as f:
        f.write(TS(300) + "\tnote\tARMED\t-\n")
    (d / "state" / f"{U}-cutoff.timer.ActiveState").write_text("active\n")
    (d / "state" / f"{U}-cutoff.timer.SubState").write_text("waiting\n")


with tempfile.TemporaryDirectory() as td:
    d = setup(td)
    rc, out = step(d, "start-supervision"); check("supervision before arming refused", rc == 3 and "needs ARMED" in out, out)
    rc, out = step(d, "start-target"); check("target before arming refused", rc == 3 and "needs ARMED" in out, out)
    rc, out = step(d, "test-alert"); check("Slack test before arming refused", rc == 3 and "needs ARMED" in out, out)
    check("nothing was started by refused steps", starts(d) == [], starts(d))
    with open(d / "r3-ledger.tsv", "a") as f:
        f.write(TS(300) + "\tnote\tARMED\t-\n")
    rc, out = step(d, "test-alert"); check("ARMED in ledger but cutoff timer not waiting: refused", rc == 3 and "cutoff timer" in out, out)
    (d / "state" / f"{U}-cutoff.timer.ActiveState").write_text("active\n")
    (d / "state" / f"{U}-cutoff.timer.SubState").write_text("waiting\n")
    (d / "slack_down").write_text("")
    rc, out = step(d, "test-alert"); check("undelivered test alert: refused, not recorded", rc == 3 and "did not report" in out, out)
    (d / "slack_down").unlink()
    rc, out = step(d, "start-supervision"); check("supervision before the Slack test refused", rc == 3 and "needs TEST_ALERT_SENT" in out, out)
    rc, out = step(d, "test-alert"); check("Slack test after arming accepted", rc == 0, out)
    rc, out = step(d, "test-alert"); check("Slack test does not repeat", rc == 3 and "already recorded" in out, out)
    rc, out = step(d, "start-supervision"); check("supervision before owner confirmation refused", rc == 3 and "needs TEST_ALERT_CONFIRMED" in out, out)
    rc, out = step(d, "confirm-test-alert"); check("confirmation without text refused", rc == 3, out)
    rc, out = step(d, "confirm-test-alert", "Damian, Slack channel, 09:10"); check("owner confirmation recorded", rc == 0, out)
    rc, out = step(d, "start-target"); check("target before supervision refused", rc == 3 and "needs SUPERVISION_STARTED" in out, out)
    (d / "health" / "stop-request" / "REQUEST-1").write_text("")
    rc, out = step(d, "start-supervision"); check("leftover stop request blocks starting the path", rc == 3 and "not empty" in out, out)
    (d / "health" / "stop-request" / "REQUEST-1").unlink()
    rc, out = step(d, "start-supervision"); check("supervision started after confirmation", rc == 0, out)
    rc, out = step(d, "start-target"); check("target started last", rc == 0, out)
    rc, out = step(d, "start-target"); check("target start does not repeat", rc == 3, out)
    s = starts(d)
    want = [f"cbp-health-{REL}.service", f"cbp-health-{REL}.service",
            f"cbp-health-{REL}-critical-stop.path cbp-health-{REL}.timer", f"{U}.target"]
    check("exact start sequence: test run(s), then path + timer, then target", s == want, s)
    calls = (d / "calls").read_text()
    check("no stop, restart or other verb issued", all(c.split(" ")[2] in ("show", "start") for c in calls.splitlines()))
    led = (d / "health-ledger.tsv").read_text()
    order = [l.split("\t")[2] for l in led.splitlines() if l.split("\t")[1] == "note"]
    check("ledger records the order", order == ["TEST_ALERT_SENT", "TEST_ALERT_CONFIRMED", "SUPERVISION_STARTED", "TARGET_STARTED"], order)

with tempfile.TemporaryDirectory() as td:
    d = setup(td); arm(d)
    (d / "state" / f"{U}.target.InactiveExitTimestampMonotonic").write_text("99\n")
    rc, out = step(d, "test-alert"); check("target already started once: refused", rc == 3 and "already started" in out, out)

with tempfile.TemporaryDirectory() as td:
    d = setup(td); arm(d)
    with open(d / "health-ledger.tsv", "a") as f:     # a confirmation recorded before the alert was sent
        f.write(TS(400) + "\tnote\tTEST_ALERT_SENT\t-\n" + TS(200) + "\tnote\tTEST_ALERT_CONFIRMED\tx\n")
    rc, out = step(d, "start-supervision"); check("recorded order broken (alert before arming): refused", rc == 3 and "order broken" in out, out)

with tempfile.TemporaryDirectory() as td:
    d = setup(td); arm(d)
    env = dict(os.environ, ORDER_REHEARSAL_DIR=str(d))
    r = subprocess.run(["bash", str(SCRIPT), str(d / "record.json"), "0" * 64, "test-alert"], env=env, capture_output=True, text=True)
    check("mismatched run-record hash: refused before anything", r.returncode == 3 and "run record rejected" in r.stderr
          and not (d / "calls").exists(), r.stderr)

print(f"{sum(results)}/{len(results)} passed"); sys.exit(0 if all(results) else 1)
