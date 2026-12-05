#!/usr/bin/env python3
"""Render a release's deployment artifacts from its pinned run record (24 h assignment item 5).

The unit manifest (14 files: 6 units, 6 cutoff drop-ins, the cutoff service and timer) and the polkit stop rule are
rendered from one run record plus one provenance file (base commit, patch hashes, identity delta). Rendering the
drill's record reproduces the accepted R4 drill bytes exactly (manifest 4a729e0c..., rule 8bcfbbee...; tested).

  render_release.py render RECORD SHA256 PROVENANCE OUT_DIR   write the manifest and rule (exclusive create) into
                                                              OUT_DIR under the record's file names; print hashes
  render_release.py check  RECORD SHA256 PROVENANCE PKG_DIR   render in memory; exit 0 only if the record's pinned
                                                              hashes equal the rendered ones and PKG_DIR's files
                                                              are byte-identical to them
For a new release: write the record with any 64-hex placeholder hashes, render (the output does not depend on the
artifacts block), put the printed hashes into the final record, pin it, then check. Standard library only; no
network; render writes only the two new files in OUT_DIR."""
import hashlib, json, os, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent / "a1"))     # the one canonical run_record.py
import run_record

UNIT_DIR = "/etc/systemd/system"
PROV_KEYS = {"base_commit": str, "patches": dict, "identity_delta": str}
COMMIT = re.compile(r"[0-9a-f]{40}")
PATCH = re.compile(r"[A-Za-z0-9._-]{1,80}\.patch")
STATUS = {"drill": "OFFLINE_DRILL_CANDIDATE_NOT_AUTHORIZED_FOR_INSTALL_OR_START",
          "smoke24": "OFFLINE_SMOKE24_CANDIDATE_NOT_AUTHORIZED_FOR_INSTALL_OR_START"}
KINDWORD = {"drill": "drill", "smoke24": "24 h smoke"}

UNITS = {  # unit file name -> text; the six cutoff drop-ins are DROPIN
    "@P@-breakout-default-btc-paper.service": """\
[Unit]
PartOf=@P@.target
JobTimeoutSec=40s
Description=CryptKeep Group A breakout-default-btc paper
AssertPathIsDirectory=@A@
AssertPathExists=@A@/runtime/config/user.yaml

[Service]
Type=exec
User=@PAPER@
WorkingDirectory=@R@
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
UMask=0077
ReadWritePaths=@A@
ReadOnlyPaths=@A@/runtime/config/user.yaml
@UNSET@
BindReadOnlyPaths=@S@/support/publisher/runtime/snapshots:@A@/runtime/snapshots:norbind
Restart=no
KillMode=control-group
TimeoutStopSec=20s
ExecStart="/usr/bin/env" "-i" "PATH=/usr/bin:/bin" "CBP_STATE_DIR=@A@" "CBP_COMPONENT_VENUE=coinbase" "CBP_COMPONENT_SYMBOLS=BTC/USD" "CBP_LOG_COMPONENT=paper" "@R@/.venv/bin/python" "-B" "@R@/scripts/run_paper_engine.py" "run"
""",
    "@P@-breakout-default-btc-strategy.service": """\
[Unit]
PartOf=@P@.target
JobTimeoutSec=40s
Description=CryptKeep Group A breakout-default-btc strategy
AssertPathIsDirectory=@A@
AssertPathExists=@A@/runtime/config/user.yaml

[Service]
Type=exec
User=@PAPER@
WorkingDirectory=@R@
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
UMask=0077
ReadWritePaths=@A@
ReadOnlyPaths=@A@/runtime/config/user.yaml
@UNSET@
BindReadOnlyPaths=@S@/support/publisher/runtime/snapshots:@A@/runtime/snapshots:norbind
Restart=no
KillMode=control-group
TimeoutStopSec=20s
ExecStart="/usr/bin/env" "-i" "PATH=/usr/bin:/bin" "CBP_STATE_DIR=@A@" "CBP_COMPONENT_VENUE=coinbase" "CBP_COMPONENT_SYMBOLS=BTC/USD" "CBP_LOG_COMPONENT=strategy" "CBP_STRATEGY_NAME=breakout_donchian" "CBP_STRATEGY_ID=breakout_donchian" "CBP_STRATEGY_PRESET=breakout_default" "CBP_STRATEGY_SIGNAL_SOURCE=public_ohlcv_1h" "CBP_CAPTURE_RUNNER_DECISIONS=1" "CBP_CAPTURE_GROUP_A_FETCH_HEALTH=1" "@R@/.venv/bin/python" "-B" "@R@/scripts/run_strategy_runner.py" "run"
""",
    "@P@-cutoff.service": """\
[Unit]
Description=Stop only this paper smoke release
RefuseManualStart=yes
[Service]
Type=oneshot
User=@STOPU@
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
CapabilityBoundingSet=
Restart=no
TimeoutStartSec=75s
StandardOutput=journal
StandardError=journal
ExecStart=/usr/bin/systemctl --system --no-ask-password stop -- @SIX@
""",
    "@P@-cutoff.timer": """\
[Unit]
Description=Frozen single-account paper cutoff
[Timer]
OnCalendar=@CAL@
AccuracySec=1s
RandomizedDelaySec=0
Persistent=true
RemainAfterElapse=no
Unit=@P@-cutoff.service
""",
    "@P@-publisher.service": """\
[Unit]
PartOf=@P@.target
JobTimeoutSec=40s
Description=CryptKeep Group A public quote publisher
AssertPathIsDirectory=@S@/support/publisher/runtime/snapshots
AssertPathIsDirectory=@S@/support/publisher/runtime/locks

[Service]
Type=exec
User=@PAPER@
WorkingDirectory=@R@
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
UMask=0077
StandardOutput=null
ReadWritePaths=@S@/support/publisher/runtime/snapshots @S@/support/publisher/runtime/locks
@UNSET@
Restart=no
KillMode=control-group
TimeoutStopSec=20s
LogRateLimitIntervalSec=30s
LogRateLimitBurst=50
ExecStart="/usr/bin/env" "-i" "PATH=/usr/bin:/bin" "CBP_STATE_DIR=@S@/support/publisher" "CBP_COMPONENT_VENUE=coinbase" "CBP_COMPONENT_SYMBOLS=BTC/USD,ETH/USD,SOL/USD" "@R@/.venv/bin/python" "-B" "@R@/scripts/run_group_a_quote_publisher.py" "@REL@" "--smoke-btc"
""",
    "@P@-rules-refresh.service": """\
[Unit]
PartOf=@P@.target
Requisite=@P@.target
After=@P@.target
Description=Group A public market rules refresh
[Service]
Type=oneshot
User=@PAPER@
WorkingDirectory=@R@
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
UMask=0077
CapabilityBoundingSet=
LimitCORE=0
ReadWritePaths=@S@/support/rules_refresh.flock @A@/data @A@/runtime/status
@UNSET@
TimeoutStartSec=90s
TimeoutStopSec=20s
ExecStart="/usr/bin/env" "-i" "PATH=/usr/bin:/bin" "@R@/.venv/bin/python" "-I" "-B" "@R@/scripts/run_group_a_rules_refresh.py" "@REL@" "--smoke-btc"
""",
    "@P@-rules-refresh.timer": """\
[Unit]
PartOf=@P@.target
JobTimeoutSec=40s
[Timer]
OnActiveSec=2min
OnUnitActiveSec=2h
Unit=@P@-rules-refresh.service
""",
    "@P@.target": """\
[Unit]
Description=Single-account paper smoke
Wants=@P@-breakout-default-btc-strategy.service @P@-breakout-default-btc-paper.service @P@-publisher.service @P@-rules-refresh.timer
JobTimeoutSec=40s
""",
}

DROPIN = """\
[Unit]
Requisite=@P@-cutoff.timer
After=@P@-cutoff.timer
"""

RULE = """\
// CryptKeep @KINDWORD@ @REL@: @STOPU@ may STOP exactly these six units, nothing else.
// Install root:root 0644 in /etc/polkit-1/rules.d/. Remove at rollback.
polkit.addRule(function(action, subject) {
    if (action.id !== "org.freedesktop.systemd1.manage-units") { return polkit.Result.NOT_HANDLED; }
    if (subject.user !== "@STOPU@") { return polkit.Result.NOT_HANDLED; }
    var units = [
@RULE_UNITS@
    ];
    if (action.lookup("verb") === "stop" && units.indexOf(action.lookup("unit")) >= 0) { return polkit.Result.YES; }
    return polkit.Result.NO;
});
"""

UNSET = "UnsetEnvironment=GCONV_PATH GETCONF_DIR GLIBC_TUNABLES HOSTALIASES LD_ASSUME_KERNEL LD_AUDIT LD_BIND_NOT LD_BIND_NOW LD_DEBUG LD_DEBUG_OUTPUT LD_DYNAMIC_WEAK LD_HWCAP_MASK LD_LIBRARY_PATH LD_ORIGIN_PATH LD_PRELOAD LD_PROFILE LD_PROFILE_OUTPUT LD_SHOW_AUXV LD_TRACE_LOADED_OBJECTS LD_TRACE_PRELINKING LD_USE_LOAD_BIAS LD_VERBOSE LD_WARN LD_PREFER_MAP_32BIT_EXEC LOCALDOMAIN LOCPATH MALLOC_ARENA_MAX MALLOC_ARENA_TEST MALLOC_CHECK_ MALLOC_MMAP_MAX_ MALLOC_MMAP_THRESHOLD_ MALLOC_PERTURB_ MALLOC_TOP_PAD_ MALLOC_TRACE MALLOC_TRIM_THRESHOLD_ NIS_PATH NLSPATH RESOLV_HOST_CONF RES_OPTIONS TMPDIR TZDIR"


class RenderError(ValueError):
    pass


def load_provenance(path):
    try:
        p = json.loads(Path(path).read_bytes().decode("utf-8"), object_pairs_hook=run_record._no_dupes,
                       parse_constant=run_record._const)
    except (UnicodeDecodeError, json.JSONDecodeError, run_record.RecordError) as e:
        raise RenderError(f"provenance: {e}") from e
    if not isinstance(p, dict) or set(p) != set(PROV_KEYS) or any(type(p[k]) is not t for k, t in PROV_KEYS.items()):
        raise RenderError(f"provenance: keys must be exactly {sorted(PROV_KEYS)}")
    if not COMMIT.fullmatch(p["base_commit"]):
        raise RenderError("provenance: base_commit must be a 40-hex commit")
    if not p["patches"] or not all(PATCH.fullmatch(k) and isinstance(v, str) and run_record.SHA.fullmatch(v)
                                   for k, v in p["patches"].items()):
        raise RenderError("provenance: patches must map *.patch names to sha256")
    if not 0 < len(p["identity_delta"]) <= 400 or not p["identity_delta"].isprintable():
        raise RenderError("provenance: identity_delta must be 1-400 printable characters")
    return p


def fill(text, values):
    for k, v in values.items():
        text = text.replace(f"@{k}@", v)
    if "@" in text:
        raise RenderError("unfilled template marker")
    return text


def render(rec, prov):
    i, d = rec["inputs"], rec["derived"]
    kind, rel, p = i["kind"], i["release"], d["prefix"]
    want_rule = Path(d["rule_dest"]).name
    want_manifest = f"{kind}_unit_manifest_{rel}.json"
    if i["artifacts"]["rule"]["file"] != want_rule:
        raise RenderError(f"record rule file must be {want_rule}")
    if i["artifacts"]["manifest"]["file"] != want_manifest:
        raise RenderError(f"record manifest file must be {want_manifest}")
    values = {"UNSET": UNSET, "A": d["account_dir"], "S": d["state_dir"], "R": d["release_dir"], "P": p, "REL": rel,
              "PAPER": i["accounts"]["paper"], "STOPU": i["accounts"]["stop"], "CAL": d["cutoff_calendar"],
              "SIX": " ".join(d["six"]), "KINDWORD": KINDWORD[kind],
              "RULE_UNITS": ",\n".join(f'        "{u}"' for u in d["six"])}
    texts = {f"{UNIT_DIR}/{fill(name, {'P': p})}": fill(body, values) for name, body in UNITS.items()}
    for u in d["six"]:
        texts[f"{UNIT_DIR}/{u}.d/80-cutoff.conf"] = fill(DROPIN, values)
    if len(texts) != 14 or {f"{UNIT_DIR}/{u}" for u in [*d["six"], d["cutoff_timer"], d["cutoff_service"]]} - set(texts):
        raise RenderError("rendered unit set is not the six units, six drop-ins, cutoff timer and service")
    files = [{"path": path, "owner": "root:root", "mode": "0644",
              "sha256": hashlib.sha256(texts[path].encode()).hexdigest(), "utf8": texts[path]} for path in sorted(texts)]
    manifest = {"status": STATUS[kind], "base_commit": prov["base_commit"], "patches": prov["patches"],
                "identity_delta": prov["identity_delta"], "release": rel, "service_user": i["accounts"]["paper"],
                "stop_user": i["accounts"]["stop"], "anchor_utc": d["anchor_utc"], "cutoff_utc": d["cutoff_utc"],
                "outer_limit_utc": d["outer_limit_utc"], "stop_operands": d["six"], "files": files,
                "dropin_directories": [f"{UNIT_DIR}/{u}.d" for u in d["six"]]}   # key order as accepted in R4
    out = {want_manifest: (json.dumps(manifest, indent=2) + "\n").encode(),
           want_rule: fill(RULE, values).encode()}
    return out


def write_new(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o644)
    with os.fdopen(fd, "wb") as f:
        f.write(data); f.flush(); os.fsync(f.fileno())


def main(argv):
    if len(argv) != 6 or argv[1] not in ("render", "check"):
        print(__doc__, file=sys.stderr); return 2
    try:
        rec = run_record.load(argv[2], argv[3])
        out = render(rec, load_provenance(argv[4]))
    except (OSError, run_record.RecordError, RenderError) as e:
        print(f"STOP: {e}", file=sys.stderr); return 3
    pinned = {a["file"]: a["sha256"] for a in rec["inputs"]["artifacts"].values()}
    got = {name: hashlib.sha256(data).hexdigest() for name, data in out.items()}
    target = Path(argv[5])
    if argv[1] == "render":
        if not target.is_dir() or target.is_symlink():
            print("STOP: OUT_DIR must be an existing directory", file=sys.stderr); return 3
        try:
            for name, data in out.items():
                write_new(target / name, data)
        except OSError as e:
            print(f"STOP: {e}", file=sys.stderr); return 3
        for name in out:
            print(f"{got[name]}  {name}  {'= record' if pinned[name] == got[name] else 'NOT the record pin'}")
        return 0
    bad = [n for n in out if pinned[n] != got[n]]
    for n in out:
        try:
            if (target / n).read_bytes() != out[n]:
                bad.append(f"{n} (package bytes)")
        except OSError:
            bad.append(f"{n} (missing in package)")
    if bad:
        print("STOP: rendered artifacts differ: " + ", ".join(bad), file=sys.stderr); return 3
    for name in out:
        print(f"{got[name]}  {name}  = record = package")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
