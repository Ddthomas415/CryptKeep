"""Claude probe (T4 review). Each case runs in a fresh interpreter with its own temporary CBP_STATE_DIR, from the
source tree given as cwd. Checks real files on disk: DB, lock, status. No network, no host state."""
import json, os, subprocess, sys, tempfile, textwrap

CHILD = textwrap.dedent(r'''
import json, os, sqlite3, sys, threading, time
sys.path.insert(0, ".")
case, entry, payload = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
state = os.environ["CBP_STATE_DIR"]
cfg = os.path.join(state, "runtime", "config"); os.makedirs(cfg, exist_ok=True)
if payload is not None:
    open(os.path.join(cfg, "user.yaml"), "w").write(payload)
out = {"case": case, "entry": entry}
from services.execution import paper_runner as pr
from services.execution import paper_engine as pe
db = os.path.join(state, "data", "paper_trading.sqlite")
try:
    if entry == "engine":
        eng = pe.PaperEngine()
        out["cash"] = {k: eng.db.entry_cash_snapshot().get(k) for k in ("cash_quote", "quote_currency")}
    elif entry == "runner_engine_fails":
        def boom(*a, **k): raise RuntimeError("synthetic engine failure")
        pr.PaperEngine = boom
        pr.run_forever()
    elif entry == "runner_valid":
        errors = []
        t = threading.Thread(target=lambda: (lambda: pr.run_forever())() if True else None, daemon=True)
        def target():
            try: pr.run_forever()
            except BaseException as e: errors.append(type(e).__name__)
        t = threading.Thread(target=target, daemon=True); t.start()
        seen_lock = False
        for _ in range(100):
            if os.path.exists(pr.LOCK_FILE) and os.path.exists(pr.STATUS_FILE): seen_lock = True; break
            time.sleep(0.05)
        out["status_while_running"] = json.load(open(pr.STATUS_FILE)).get("status") if os.path.exists(pr.STATUS_FILE) else None
        out["lock_held_while_running"] = seen_lock
        open(pr.STOP_FILE, "w").write("stop")
        t.join(10)
        out["thread_alive_after_stop"] = t.is_alive(); out["runner_errors"] = errors
        out["status_after"] = json.load(open(pr.STATUS_FILE)).get("status") if os.path.exists(pr.STATUS_FILE) else None
    else:
        pr.run_forever()
    out["raised"] = None
except BaseException as e:
    out["raised"] = type(e).__name__; out["msg_tail"] = str(e).rsplit(":", 1)[-1][:40]
out["db_exists"] = os.path.exists(db)
if out["db_exists"]:
    out["db_tables"] = sqlite3.connect(db).execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
out["lock_exists_after"] = os.path.exists(pr.LOCK_FILE)
print(json.dumps(out))
''')

PAYLOADS = {"missing": None, "corrupt": "paper_trading: [\n", "list": "[one, two]\n", "empty": "",
            "valid": "paper_trading: {quote_currency: USD, starting_cash_quote: 1234}\n"}
cases = [(p, e) for p in ("missing", "corrupt", "list", "empty") for e in ("engine", "runner")]
cases += [("valid", "engine"), ("valid", "runner_valid"), ("valid", "runner_engine_fails")]
for name, entry in cases:
    with tempfile.TemporaryDirectory() as state:
        env = {**os.environ, "CBP_STATE_DIR": state, "HOME": state, "CBP_COMPONENT_SYMBOLS": "BTC/USD"}
        try:
            r = subprocess.run([sys.executable, "-B", "-c", CHILD, name, entry, json.dumps(PAYLOADS[name])],
                               env=env, capture_output=True, text=True, timeout=8 if entry == "runner" else 60)
            line = (r.stdout.strip().splitlines() or ["<no output> " + r.stderr[-300:]])[-1]
        except subprocess.TimeoutExpired:
            found = sorted(os.path.relpath(os.path.join(d, f), state) for d, _, fs in os.walk(state) for f in fs
                           if f in ("paper_engine.lock", "paper_trading.sqlite", "paper_engine.status.json"))
            line = json.dumps({"case": name, "entry": entry, "result": "runner_started_still_running_after_8s", "files_present": found})
        print(line)
