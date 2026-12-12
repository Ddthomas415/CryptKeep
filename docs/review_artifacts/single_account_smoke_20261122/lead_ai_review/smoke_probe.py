"""Claude probe (smoke composition review). Run from a source-tree root; offline; temporary dirs only."""
import contextlib, hashlib, json, os, sys, tempfile
sys.path.insert(0, ".")
from tests.test_paper_cash_entry import rules
from tests.test_refresh_paper_market_rules import config
from scripts.run_group_a_rules_refresh import run
from services.control.group_a_systemd_policy import render_group_a_policy
smoke = os.path.exists("services/control/group_a_smoke_units.py")
ACCOUNTS = [f"{s}-{a}" for s in ("breakout-default", "ema-cross-default", "mean-reversion-default") for a in ("btc", "eth", "sol")]

def make_root(tmp, accounts):
    root = os.path.join(tmp, "smoke001"); os.makedirs(os.path.join(root, "support"))
    for acct in accounts:
        st = os.path.join(root, acct)
        for p in ("runtime/config", "runtime/status", "data"): os.makedirs(os.path.join(st, p))
        os.chmod(os.path.join(st, "runtime/status"), 0o2750)
        cfg = config(); cfg["strategy_runner"]["symbols"] = [acct.rsplit("-", 1)[1].upper() + "/USD"]
        open(os.path.join(st, "runtime/config/user.yaml"), "w").write(json.dumps(cfg))
    return root

def snapshot(root):
    out = {}
    for d, _, fs in os.walk(root):
        for f in fs:
            p = os.path.join(d, f); out[os.path.relpath(p, root)] = hashlib.sha256(open(p, "rb").read()).hexdigest()
    return out

def cycle(accounts, **kw):
    from pathlib import Path
    with tempfile.TemporaryDirectory() as tmp:
        root = make_root(tmp, accounts); calls = []
        @contextlib.contextmanager
        def catalog():
            def fetch(sym): calls.append(sym); return rules(sym)
            yield fetch
        before = snapshot(root)
        try: res = run("smoke001", Path(root), catalog=catalog, status_gid=os.getegid(), **kw)
        except Exception as e: res = {"raised": type(e).__name__, "msg": str(e)[:60]}
        after = snapshot(root)
        changed = sorted({p.split("/")[0] for p in set(before) | set(after) if before.get(p) != after.get(p)})
        return res, calls, changed

if smoke:
    r, c, ch = cycle(ACCOUNTS, smoke_btc=True)
    print("smoke mode, all nine account dirs present: result accounts =", r.get("accounts", r), "| fetch calls =", c, "| top-level dirs changed =", ch)
    r, c, ch = cycle([a for a in ACCOUNTS if a != "breakout-default-btc"], smoke_btc=True)
    print("smoke mode, BTC dir missing:", r, "| fetch calls =", c, "| dirs changed =", ch)
r, c, ch = cycle(ACCOUNTS)
print("full mode, nine accounts: ok =", r.get("ok"), "accounts =", sorted((r.get("accounts") or {}).items()), "| fetch calls =", sorted(c), "| dirs changed =", ch)

from services.control.group_a_unit_composition import ENTRYPOINTS, compose_group_a_units
digest = hashlib.sha256()
for rel in ("frozen42", "smoke001", "r" + "9" * 30):
    for user in ("cbp-ga-paper", "cbp-ga-second"):
        c = compose_group_a_units(rel, service_user=user, alert_user="cbp-ga-alert", runtime_sources={e: "b" * 64 for e in ENTRYPOINTS})
        digest.update(repr(sorted(dict(c.files).items())).encode()); digest.update(repr(getattr(c, "target", None)).encode())
print("full-group composition digest over 3 releases x 2 users:", digest.hexdigest())
argv = render_group_a_policy("smoke001").stop_argv
print("T2 stop_argv for release smoke001: units", len(argv) - 4, "| any cbp-smoke unit:", any("cbp-smoke-" in u for u in argv), "| first:", argv[4])
if smoke:
    from services.control.group_a_smoke_units import render_smoke
    f = render_smoke("smoke001", service_user="cbp-ga-paper")
    import re
    refs = {(n, k): v.split() for n, b in f.items() for line in b.splitlines() for k, _, v in [line.partition("=")]
            if k in {"Wants", "Requires", "Requisite", "PartOf", "After", "Before", "Unit", "OnFailure", "BindsTo", "Upholds"}}
    print("smoke units:", len(f), "| dangling unit refs:", sorted({u for v in refs.values() for u in v if u not in f}))
    for n, b in sorted(f.items()):
        j = re.search(r"JobTimeoutSec=(\d+)s", b); s = re.search(r"TimeoutStopSec=(\d+)s", b)
        restart = re.findall(r"^Restart=(\S+)", b, re.M)
        print(f"  {n.replace('cbp-smoke-smoke001','<p>')}: JobTimeoutSec={j.group(1) if j else '-'} TimeoutStopSec={s.group(1) if s else '-'} Restart={restart or '-'} OnFailure={'OnFailure=' in b}")
    try: render_smoke("frozen42", service_user="cbp-ga-paper"); print("render_smoke accepts any valid release string (no full-group collision guard)")
    except Exception as e: print("render_smoke refused:", e)
