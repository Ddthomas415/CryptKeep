#!/usr/bin/env python3
"""Frozen run record for one single-account paper smoke release (24 h assignment item 5).

One JSON record, pinned by its SHA-256, supplies every release-specific input. Every value that can be derived from
those inputs is derived here and only here, so no script repeats a release literal. A record whose bytes do not
match the pinned hash, whose keys differ from the schema, or whose values break an invariant stops the caller.

  run_record.py verify RECORD SHA256          print the inputs and derived values as JSON
  run_record.py get    RECORD SHA256 KEY      print one value (dotted key, e.g. derived.prefix)
  run_record.py shell  RECORD SHA256          print shell assignments (each value validated and quoted)
Standard library only; no network, no writes."""
import hashlib, json, re, shlex, sys, time
from pathlib import Path

SCHEMA = "cryptkeep_smoke_run_record_v1"
KINDS = ("drill", "smoke24")
WINDOW = 23 * 3600 + 58 * 60      # CUTOFF_REVIEW.md: cutoff = anchor + 23 h 58 min for every release window
SMOKE_ROOT = "/srv/cryptkeep-smoke"                         # R4 isolated layout; parents checked on the host (O-204)
ACCOUNT = re.compile(r"cbp-[a-z0-9-]{3,28}")
RELEASE = re.compile(r"[a-z0-9]{8,40}")
SHA = re.compile(r"[0-9a-f]{64}")
ROOT_FILE = re.compile(r"/root/[A-Za-z0-9._-]{1,120}")
PKG_FILE = re.compile(r"[A-Za-z0-9._-]{1,120}")
KEYS = {
    "schema": str, "kind": str, "release": str, "smoke_root": str,
    "accounts": {"paper": str, "stop": str, "health": str},
    "times": {"staging_cutoff": int, "prearm_check_from": int, "arm_from": int, "arm_until": int, "anchor": int,
              "cutoff": int},
    "artifacts": {"manifest": {"file": str, "sha256": str}, "rule": {"file": str, "sha256": str}},
    "journal": {"ledger": str, "receipt": str},
}
# Fixed offsets of the reviewed cutoff proof (cutoff_proof.py), relative to the cutoff.
BASELINE = (-1200, -1080)
WATCH = (-123, -117)
OUTER = 120
PREARM_MARGIN = 600          # stage3_prearm.sh: now < cutoff - 600


class RecordError(ValueError):
    pass


def _no_dupes(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise RecordError(f"duplicate key {k}")
        out[k] = v
    return out


def _const(x):
    raise RecordError(f"non-finite number {x}")


def _shape(obj, spec, where="record"):
    if not isinstance(obj, dict) or set(obj) != set(spec):
        raise RecordError(f"{where}: keys must be exactly {sorted(spec)}")
    for k, t in spec.items():
        if isinstance(t, dict):
            _shape(obj[k], t, f"{where}.{k}")
        elif type(obj[k]) is not t:                       # bool is not accepted where int is required
            raise RecordError(f"{where}.{k}: must be {t.__name__}")


def utc(ts):
    return time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(ts))


def iso(ts):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(ts))


def derive(r):
    rel = r["release"]; root = r["smoke_root"]; t = r["times"]; p = f"cbp-smoke-{rel}"
    health_base = f"{root}/smoke-health/{rel}"
    d = {
        "prefix": p,
        "prefixes": [p, f"cbp-group-a-{rel}"],
        "reader_group": "cbp-rs-" + hashlib.sha256(rel.encode()).hexdigest()[:20],
        "release_dir": f"{root}/releases/{rel}",
        "state_dir": f"{root}/state/{rel}",
        "account_dir": f"{root}/state/{rel}/breakout-default-btc",
        "rule_dest": f"/etc/polkit-1/rules.d/49-cbp-smoke-{rel}-stop.rules",
        "rule_temp_prefix": f".cbp-smoke-{rel}-",
        "target": f"{p}.target",
        "six": [f"{p}-breakout-default-btc-paper.service", f"{p}-breakout-default-btc-strategy.service",
                f"{p}-publisher.service", f"{p}-rules-refresh.service", f"{p}-rules-refresh.timer", f"{p}.target"],
        "cutoff_timer": f"{p}-cutoff.timer",
        "cutoff_service": f"{p}-cutoff.service",
        "cutoff_calendar": utc(t["cutoff"]),
        "anchor_utc": iso(t["anchor"]),
        "cutoff_utc": iso(t["cutoff"]),
        "outer_limit_utc": iso(t["cutoff"] + OUTER),
        "baseline_window": [t["cutoff"] + BASELINE[0], t["cutoff"] + BASELINE[1]],
        "watch_window": [t["cutoff"] + WATCH[0], t["cutoff"] + WATCH[1]],
        "outer": t["cutoff"] + OUTER,
        "journal_since": utc(t["prearm_check_from"]),
        "health_base": health_base,
        "health_ledger": f"/root/cbp-health-{rel}-ledger.tsv",
        "health_units": {"service": f"cbp-health-{rel}.service", "timer": f"cbp-health-{rel}.timer",
                         "path": f"cbp-health-{rel}-critical-stop.path",
                         "critical_service": f"cbp-health-{rel}-critical-stop.service"},
        "slack_credential": f"/etc/cryptkeep/smoke/{rel}/slack-webhook.cred",
    }
    return d


def validate(r):
    _shape(r, KEYS)
    if r["schema"] != SCHEMA:
        raise RecordError("schema")
    if r["kind"] not in KINDS:
        raise RecordError("kind")
    if not RELEASE.fullmatch(r["release"]):
        raise RecordError("release")
    if r["smoke_root"] != SMOKE_ROOT:
        raise RecordError("smoke_root must be the R4 isolated layout")
    names = list(r["accounts"].values())
    if len(set(names)) != 3 or not all(ACCOUNT.fullmatch(n) for n in names):
        raise RecordError("accounts must be three distinct cbp-* names")
    for a in r["artifacts"].values():
        if not PKG_FILE.fullmatch(a["file"]) or not SHA.fullmatch(a["sha256"]):
            raise RecordError("artifact file name or sha256")
    j = r["journal"]
    if j["ledger"] == j["receipt"] or not all(ROOT_FILE.fullmatch(x) for x in j.values()):
        raise RecordError("journal paths must be two distinct files directly under /root")
    t = r["times"]
    if not all(1_700_000_000 < v < 4_000_000_000 for v in t.values()):
        raise RecordError("times must be plausible UTC epoch seconds")
    if not t["staging_cutoff"] <= t["prearm_check_from"] < t["arm_from"] < t["arm_until"] <= t["cutoff"] - PREARM_MARGIN:
        raise RecordError("need staging_cutoff <= prearm_check_from < arm_from < arm_until <= cutoff - 600")
    if t["cutoff"] - t["anchor"] != WINDOW:
        raise RecordError("cutoff must be anchor + 23 h 58 min")
    if r["kind"] == "smoke24" and t["arm_until"] > t["anchor"]:
        raise RecordError("smoke24: arming must close before the anchor (the target starts at the anchor)")
    return r


def load(path, expected_sha256):
    if not SHA.fullmatch(expected_sha256 or ""):
        raise RecordError("expected sha256 missing or malformed")
    raw = Path(path).read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise RecordError("record bytes do not match the pinned sha256")
    try:
        r = json.loads(raw.decode("utf-8"), object_pairs_hook=_no_dupes, parse_constant=_const)
    except UnicodeDecodeError as e:
        raise RecordError("record is not UTF-8") from e
    except json.JSONDecodeError as e:
        raise RecordError(f"record is not JSON: {e}") from e
    validate(r)
    return {"inputs": r, "derived": derive(r), "sha256": expected_sha256}


def lookup(rec, key):
    cur = rec
    for part in key.split("."):
        if not isinstance(cur, dict) or part not in cur:
            raise RecordError(f"unknown key {key}")
        cur = cur[part]
    return cur


SHELL = {  # shell name -> dotted key; only scalar values, each validated above
    "REL": "inputs.release", "KIND": "inputs.kind", "SMOKE_ROOT": "inputs.smoke_root", "PAPER": "inputs.accounts.paper",
    "STOPU": "inputs.accounts.stop", "HEALTHU": "inputs.accounts.health", "RS": "derived.reader_group",
    "R": "derived.release_dir", "S": "derived.state_dir", "A": "derived.account_dir", "RULE_DEST": "derived.rule_dest",
    "PREFIX": "derived.prefix", "STAGING_CUTOFF": "inputs.times.staging_cutoff",
    "PREARM_CHECK_FROM": "inputs.times.prearm_check_from", "ARM_FROM": "inputs.times.arm_from",
    "ARM_UNTIL": "inputs.times.arm_until", "ANCHOR": "inputs.times.anchor", "FIRE": "inputs.times.cutoff",
    "LEDGER": "inputs.journal.ledger", "RECEIPT": "inputs.journal.receipt", "MANIFEST": "inputs.artifacts.manifest.file",
    "MANIFEST_SHA": "inputs.artifacts.manifest.sha256", "RULE_FILE": "inputs.artifacts.rule.file",
    "RULE_SHA": "inputs.artifacts.rule.sha256", "HEALTH_BASE": "derived.health_base",
    "HEALTH_LEDGER": "derived.health_ledger", "SLACK_CRED": "derived.slack_credential",
    "TARGET": "derived.target", "CUTOFF_TIMER": "derived.cutoff_timer", "CUTOFF_SERVICE": "derived.cutoff_service",
    "HS": "derived.health_units.service", "HT": "derived.health_units.timer", "CP": "derived.health_units.path",
    "CS": "derived.health_units.critical_service",
}


def main(argv):
    if len(argv) < 4 or argv[1] not in ("verify", "get", "shell"):
        print(__doc__, file=sys.stderr); return 2
    try:
        rec = load(argv[2], argv[3])
        if argv[1] == "verify":
            print(json.dumps(rec, indent=1, sort_keys=True))
        elif argv[1] == "get":
            v = lookup(rec, argv[4]) if len(argv) > 4 else None
            if v is None:
                raise RecordError("key required")
            print(v if isinstance(v, (str, int)) else json.dumps(v))
        else:
            for name, key in SHELL.items():
                print(f"{name}={shlex.quote(str(lookup(rec, key)))}")
        return 0
    except (OSError, RecordError) as e:
        print(f"STOP: run record: {e}", file=sys.stderr); return 3


if __name__ == "__main__":
    sys.exit(main(sys.argv))
