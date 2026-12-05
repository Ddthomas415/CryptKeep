import sys, os, shutil, tempfile, hashlib, json, yaml
from pathlib import Path
repo = Path(sys.argv[1]); out = Path(sys.argv[2])
sys.path.insert(0, str(repo))
os.chdir(repo)
import socket
def _no_net(*a, **k): raise RuntimeError("network_forbidden_in_validation")
socket.socket.connect = _no_net
from scripts.refresh_market_rules import _paper_target
prof_dir = repo / "docs/review_artifacts/paper_profile_candidate_20261114/profiles"
base = Path(tempfile.mkdtemp(dir=os.path.expanduser("~/shim/profval")))
results = []; loaded = {}
for p in sorted(prof_dir.glob("*.yaml")):
    name = p.stem; asset = name.rsplit("-", 1)[1].upper()
    state = base / name
    (state / "runtime/config").mkdir(parents=True); (state / "data").mkdir()
    shutil.copyfile(p, state / "runtime/config/user.yaml")
    row = {"profile": name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    try:
        db, syms = _paper_target(str(state), "coinbase", f"{asset}-USD")
        row["accept_own_symbol"] = syms == [f"{asset}-USD"] and Path(db) == state / "data/execution.sqlite"
    except Exception as e:
        row["accept_own_symbol"] = f"REFUSED {e}"
    other = "ETH" if asset != "ETH" else "BTC"
    try:
        _paper_target(str(state), "coinbase", f"{other}-USD"); row["refuse_other_symbol"] = False
    except ValueError as e:
        row["refuse_other_symbol"] = str(e)
    row["no_db_created"] = not (state / "data/execution.sqlite").exists()
    results.append(row); loaded[name] = yaml.safe_load(p.read_text())
# key-level diff vs the first profile
def flat(d, pre=""):
    o = {}
    for k, v in d.items():
        if isinstance(v, dict): o.update(flat(v, pre + k + "."))
        else: o[pre + k] = v
    return o
ref = flat(loaded["breakout-default-btc"]); diffs = {}
for n, d in loaded.items():
    f = flat(d); diffs[n] = sorted(k for k in set(ref) | set(f) if ref.get(k) != f.get(k))
live = {n: {k: v for k, v in flat(d).items() if any(x in k for x in ("live_enabled", "armed", "use_ccxt_fallback", "api_key", "secret"))} for n, d in loaded.items()}
report = {"results": results, "differing_keys_vs_breakout_btc": diffs, "live_and_secret_keys": live}
out.write_text(json.dumps(report, indent=1, default=str) + "\n")
for r in results: print(r["profile"], r["sha256"][:12], "own:", r["accept_own_symbol"], "| other:", r["refuse_other_symbol"], "| no_db:", r["no_db_created"])
print("differing keys:", {n: v for n, v in diffs.items() if v})
print("live/secret keys:", live["breakout-default-btc"])
shutil.rmtree(base)
