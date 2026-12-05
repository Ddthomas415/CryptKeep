"""Run the REAL runner main() as the current user. mode=synthetic injects only the documented catalog seam;
mode=network uses the real ccxt public_catalog (run inside `unshare -n`, so no packet leaves the box)."""
import contextlib, os, sys
sys.path.insert(0, "/opt/t1r"); os.chdir("/opt/t1r"); os.umask(0o077)
import scripts.run_group_a_rules_refresh as rr
from tests.test_paper_cash_entry import rules
mode, release = sys.argv[1], sys.argv[2]
if mode == "synthetic":
    @contextlib.contextmanager
    def synthetic():
        yield lambda s: rules(s)
    rr.run.__kwdefaults__["catalog"] = synthetic
if mode == "invalid_btc":
    @contextlib.contextmanager
    def invalid_btc():
        def fetch(s):
            if s.startswith("BTC"):
                raise ValueError("synthetic non-transport catalog error")
            return rules(s)
        yield fetch
    rr.run.__kwdefaults__["catalog"] = invalid_btc
sys.argv = ["run_group_a_rules_refresh.py", release]
code = rr.main()
print("EXIT", code)
sys.exit(code)
