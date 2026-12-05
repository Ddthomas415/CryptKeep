"""VOLTGT-1 (U-16, edge map section F item 2): volatility-targeted BTC+ETH hold vs the frozen trend rule. Written BEFORE
running. One run, offline, exploratory (reused USD history, Research Brief rule 8). No repo change. Owner: "make moves".

Question: does holding BTC+ETH at volatility-targeted size (no trend filter) give the trend rule's drawdown protection
with less cost drag, and how do net results compare?
- Data and simulator: the frozen USD majors files and the reviewed harness (rerun_frozen_stress.run), unchanged.
- Strategies (same execution: decide Sunday close, trade next open, mark at closes; same costs):
  rule = frozen trend target; voltarget = frozen target with the trend condition removed, i.e. each asset
  (1/2) * min(1, 0.50 / annualised 30-day vol), always held; hold_btc; fixed_mix at 50% (25/25/50).
- Costs: slippage 0.05% per side; fees 0%, 0.50% (primary), 0.90%. Cost drag = end value at 0% fee minus at that fee.
- Periods: registered A, B, C, FULL. Reported only; no verdict. Pre-stated reading: "matches the protection" means
  voltarget max drawdown within 5 points of the rule's in a period.
- Gate: rule FULL at 0.50% must equal stored comparison_result.json exactly, else abort.
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
V33 = Path('/tmp/claude-0/-home-claude/81d74672-3e95-58a2-a3c6-4138159ec2a3/scratchpad/v33fp')
sys.path.insert(0, str(V33 / 'repo'))
from scripts.research.rerun_frozen_stress import load_frozen, run  # noqa: E402

ns = load_frozen(str(V33 / 'repo' / 'data'))
frozen_target = ns['target']
def target(kind, i, L, V, assets, expo=None):
    if kind == 'voltarget':
        return {a: (1 / len(assets)) * min(1.0, V / ns['VOL'][a][i]) for a in assets}
    return frozen_target(kind, i, L, V, assets, expo)
ns['target'] = target
st = ns['stats']
stored = json.load(open(V33 / 'comparison_result.json'))['results']['0.005']['FULL']['rule']
lo, hi = ns['PER']['FULL']
c, _ = run(ns, 'rule', lo, hi, fee=0.005)
if not all(stored.get(k) == v for k, v in st(c).items()):
    print('INVALID: gate failed', st(c), stored); sys.exit(3)
print('gate: rule FULL reproduced', st(c)['end_usd'])

out = {'artifact': 'voltgt1_exploratory', 'slip': 0.0005, 'results': {}}
for fee in (0.0, 0.005, 0.009):
    R = out['results'][str(fee)] = {}
    for p in ('A', 'B', 'C', 'FULL'):
        lo, hi = ns['PER'][p]
        r = {}
        for kind, kw in (('rule', {}), ('voltarget', {}), ('hold_btc', {}), ('fixed_mix', {'expo': 0.5})):
            cv, ex = run(ns, kind, lo, hi, fee=fee, **kw)
            r[kind if kind != 'fixed_mix' else 'mix_25_25_50'] = {**st(cv), 'avg_exposure_pct': round(ex * 100, 1)}
        R[p] = r
for p in ('A', 'B', 'C', 'FULL'):
    for k in ('rule', 'voltarget'):
        out['results']['0.005'][p][k]['cost_drag_usd'] = round(out['results']['0.0'][p][k]['end_usd'] - out['results']['0.005'][p][k]['end_usd'], 2)
json.dump(out, open(HERE / 'voltgt_result.json', 'x'), indent=1)
for fee in ('0.005', '0.009'):
    for p in ('A', 'B', 'C', 'FULL'):
        r = out['results'][fee][p]
        print(fee, p, ' | '.join(f"{k}: ${v['end_usd']:,.0f} SR {v['sharpe']} DD {v['max_drawdown_pct']}% exp {v['avg_exposure_pct']}%" + (f" drag ${v['cost_drag_usd']:,.0f}" if 'cost_drag_usd' in v else '') for k, v in r.items()))
