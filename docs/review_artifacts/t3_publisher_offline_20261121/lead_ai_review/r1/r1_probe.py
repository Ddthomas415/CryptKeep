"""Claude probe (T3 R1 re-review). Run from a source-tree root. Fake exchange only; no network."""
import contextlib, io, os, sys
sys.path.insert(0, ".")
os.environ.update(CBP_COMPONENT_VENUE="coinbase", CBP_COMPONENT_SYMBOLS="BTC/USD,ETH/USD,SOL/USD")
os.environ.pop("CBP_USE_SAMPLE_OHLCV", None)
from ccxt.base.errors import RequestTimeout, BadSymbol
from services.market_data import system_status_publisher as pub
from services.market_data import group_a_quote_publisher as quotes

clock = [1_700_000_000.0]
pub.time.time = lambda: clock[0]
def row(s): return {"symbol": s, "bid": 2.0, "ask": 2.01, "last": 2.0}

class World:
    def __init__(self, batch_rows, fail_single=(), err=RequestTimeout, batch_cost=0.0, single_cost=0.0):
        self.batch_rows, self.fail_single, self.err = set(batch_rows), set(fail_single), err
        self.batch_cost, self.single_cost = batch_cost, single_cost
        self.calls, self.made, self.closed = [], 0, []
    def factory(self, *a, **k):
        world = self; world.made += 1; ident = world.made
        class Ex:
            id = "coinbase"; has = {"fetchTickers": True}
            def fetch_tickers(self, symbols):
                world.calls.append((ident, "batch")); clock[0] += world.batch_cost
                return {s: row(s) for s in symbols if s in world.batch_rows}
            def fetch_ticker(self, s):
                world.calls.append((ident, "single:" + s)); clock[0] += world.single_cost
                if ident in world.closed: world.calls.append((ident, "USED_AFTER_CLOSE"))
                if s in world.fail_single: raise world.err("synthetic")
                return row(s)
            def close(self): world.closed.append(ident)
        return Ex()

def poll(world):
    pub.make_exchange = world.factory
    t0 = clock[0]
    with contextlib.redirect_stdout(io.StringIO()):
        status = pub.fetch_status()
    end = clock[0]
    pubd = [t["symbol_mapped"] for t in quotes.project_snapshot(status, now=end)["ticks"]]
    return status, t0, end, pubd

def case(name, world, session=True, polls=1):
    with (pub.publisher_session(quiet=True) if session else contextlib.nullcontext()):
        for i in range(polls):
            status, t0, end, pubd = poll(world)
            ts = {t["symbol"]: round(t["ts_ms"] / 1000 - t0, 3) for t in status["ticks"]}
            print(f"{name} poll{i+1}: published={pubd} tick_ts_offset_from_poll_start_s={ts} "
                  f"snapshot_offset_s={round(status['ts_ms']/1000 - t0, 3)} venue_ok={status['venues'].get('coinbase', {}).get('ok')}")
    print(f"{name}: calls={world.calls} clients_made={world.made} closed={world.closed}")

print("tree:", os.getcwd())
case("A RequestTimeout on BTC fallback", World({"ETH/USD", "SOL/USD"}, {"BTC/USD"}))
case("B BadSymbol on BTC fallback", World({"ETH/USD", "SOL/USD"}, {"BTC/USD"}, err=BadSymbol))
case("F no extra request: BTC+ETH missing, BTC fallback fails", World({"SOL/USD"}, {"BTC/USD"}))
case("G timestamps: batch 1.0 s, failing BTC fallback 1.5 s", World({"ETH/USD", "SOL/USD"}, {"BTC/USD"}, batch_cost=1.0, single_cost=1.5))
w = World({"ETH/USD", "SOL/USD"}, {"BTC/USD"})
case("H recycling: two polls, BTC fallback fails in poll 1 only", w, polls=1)
w.fail_single = set(); w.batch_rows = {"BTC/USD", "ETH/USD", "SOL/USD"}
H2 = World(set()); H2.__dict__.update(w.__dict__)
# Same session spanning both polls:
w2 = World({"ETH/USD", "SOL/USD"}, {"BTC/USD"})
with pub.publisher_session(quiet=True):
    s1 = poll(w2); w2.fail_single = set(); w2.batch_rows = {"BTC/USD", "ETH/USD", "SOL/USD"}; s2 = poll(w2)
print(f"H one session, 2 polls: poll1 published={s1[3]} poll2 published={s2[3]} calls={w2.calls} clients_made={w2.made} closed={w2.closed}")
