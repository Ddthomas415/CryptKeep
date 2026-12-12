"""Claude probe (T3 review). Run from a source tree root. Offline: fake exchange only, no network."""
import contextlib, io, os, sys
sys.path.insert(0, ".")
os.environ.update(CBP_COMPONENT_VENUE="coinbase", CBP_COMPONENT_SYMBOLS="BTC/USD,ETH/USD,SOL/USD")
os.environ.pop("CBP_USE_SAMPLE_OHLCV", None)
from ccxt.base.errors import RequestTimeout, BadSymbol, NotSupported
from services.market_data import system_status_publisher as pub
from services.market_data import group_a_quote_publisher as quotes

clock = [1_700_000_000.0]
pub.time.time = lambda: clock[0]
def row(s): return {"symbol": s, "bid": 2.0, "ask": 2.01, "last": 2.0}

def make_exchange_factory(batch_rows, fail_single=None, err=RequestTimeout, batch_cost=0.0, single_cost=0.0, unsupported=False):
    calls = []
    class Ex:
        id = "coinbase"; has = {"fetchTickers": True}
        def fetch_tickers(self, symbols):
            calls.append(("batch", tuple(symbols))); clock[0] += batch_cost
            if unsupported: raise NotSupported("no batch")
            return {s: row(s) for s in symbols if s in batch_rows}
        def fetch_ticker(self, s):
            calls.append(("single", s)); clock[0] += single_cost
            if s == fail_single: raise err("synthetic")
            return row(s)
        def close(self): calls.append(("close",))
    return (lambda *a, **k: Ex()), calls

def run(name, **kw):
    factory, calls = make_exchange_factory(**kw)
    pub.make_exchange = factory
    t0 = clock[0]
    with contextlib.redirect_stdout(io.StringIO()):
        status = pub.fetch_status()
    end = clock[0]
    got = [t["symbol"] for t in status["ticks"]]
    published = quotes.project_snapshot(status, now=end)
    ages = [round(end - t["ts_ms"] / 1000, 2) for t in status["ticks"]]
    print(f"{name}: ticks={got} published={[t['symbol_mapped'] if 'symbol_mapped' in t else t.get('symbol') for t in published['ticks']]} "
          f"snapshot_age_at_write_s={round(end - status['ts_ms']/1000, 2)} tick_ages_s={ages} calls={[c[0] if c[0]!='single' else 'single:'+c[1] for c in calls]} "
          f"venue={status['venues'].get('coinbase')}")

print("tree:", os.getcwd(), "has publisher_session:", hasattr(pub, "publisher_session"))
run("A btc-missing-from-batch, btc fallback RequestTimeout", batch_rows={"ETH/USD", "SOL/USD"}, fail_single="BTC/USD")
run("B btc-missing-from-batch, btc fallback BadSymbol", batch_rows={"ETH/USD", "SOL/USD"}, fail_single="BTC/USD", err=BadSymbol)
run("C control: full batch", batch_rows={"BTC/USD", "ETH/USD", "SOL/USD"})
run("D freshness: full batch takes 1.2 s", batch_rows={"BTC/USD", "ETH/USD", "SOL/USD"}, batch_cost=1.2)
run("E freshness: batch unsupported, 3 fallbacks x 1.4 s", batch_rows=set(), unsupported=True, single_cost=1.4)
