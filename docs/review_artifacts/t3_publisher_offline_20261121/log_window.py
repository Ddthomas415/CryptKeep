import contextlib
import io
import subprocess
import time

from services.market_data import system_status_publisher as updated

old = {"__name__": "baseline", "__file__": updated.__file__}
src = subprocess.check_output(["git", "show", "a167d88c6:services/market_data/system_status_publisher.py"])
exec(compile(src, "baseline-system-status-publisher", "exec"), old)


class Exchange:
    id = "coinbase"
    def fetch_ticker(self, s):
        return {"symbol": s, "bid": 1., "ask": 1.01, "last": 1.}
    def fetch_tickers(self, symbols):
        return {s: self.fetch_ticker(s) for s in symbols}
    def close(self):
        pass


old["make_exchange"] = updated.make_exchange = lambda *a, **k: Exchange()
buffers = [io.StringIO(), io.StringIO()]
start = time.monotonic()
with updated.publisher_session(quiet=True):
    for cycle in range(300):
        for fetch, buf in zip((old["fetch_status"], updated.fetch_status), buffers):
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                assert len(fetch()["ticks"]) == 3
        time.sleep(max(0, start + (cycle + 1) * 2 - time.monotonic()))
print("Synthetic paired runs: 300 polls, three markets, elapsed seconds:",
      round(time.monotonic() - start, 2), "before/after stdout+stderr bytes:",
      *(len(buf.getvalue().encode()) for buf in buffers))
