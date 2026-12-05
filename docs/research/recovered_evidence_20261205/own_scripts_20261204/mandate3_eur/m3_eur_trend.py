"""MANDATE-3 EUR: frozen standalone 28-day trend rule on the never-tested mandate coins with live EUR products.
Owner instruction 2026-12-04 ("make moves", after Claude's proposal 1). Written BEFORE running. One run. Offline,
existing archive only; nothing in the repo is changed. Results are exploratory and count as 3 trials.

Selection (fixed by records, not by results): research/symbol_coverage.csv marks 15 mandate coins UNTESTED for
trend_28d_volscaled_standalone; of these only UNI, ATOM and FIL have live EUR products (F2 archive, 2026-12-02;
MATIC-EUR is delisted and excluded). These coins were never used to choose the rule's settings.

Rule and simulator: E10's standalone rule and simulator, executed from the hash-checked E10 source
(docs/research/multisymbol_trend_20261015/ms_trend.py): weight = min(1, 0.50 / annualised 30-day vol) when the
28-day close return > 0, else cash; decide at Sunday close, trade next open, mark at closes; eligibility needs 60
prior days. Costs as E10 secondary: fee 0.50% + slippage 0.10% per side (primary). Fee 0.90% + 0.10% reported only.

Periods: E10's D (first Sunday on/after 2019-01-01 .. 2023-12-31) and H (first Sunday on/after 2024-01-01 .. E10's
stored H end), each starting at the coin's first eligible Sunday. Post-E10 stretch (to 2026-12-01) reported only.

Classification: E10 secondary verbatim. CANDIDATE: Sharpe >= hold Sharpe AND max drawdown < hold max drawdown in
both D and H. REJECTED_UNDER_TESTED_CONDITIONS: Sharpe < hold Sharpe in both. INCONCLUSIVE otherwise, or < 365 days
in D. Pre-stated summary: number of the 3 coins with lower drawdown than hold in both periods (E10's recorded pattern)
and number with Sharpe >= hold in both periods.

Gates (abort, nothing reported): (1) all input hashes match; (2) the executed E10 code reproduces E10's stored
standalone ETH row (D and H, trend and hold) exactly on E10's own ETH-USD data.
Limits: 3 coins, about 4-5 years each; survivors (still listed); EUR prices include EUR/USD moves.
"""
import hashlib, json, sys, datetime as dt
from pathlib import Path

HERE = Path(__file__).resolve().parent
U = Path('/mnt/user-data/uploads/crypto-bot-pro')
REPO = Path('/tmp/claude-0/-home-claude/81d74672-3e95-58a2-a3c6-4138159ec2a3/scratchpad/v33fp/repo')
sys.path.insert(0, str(REPO))
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()

E10_SRC = U / 'docs/research/multisymbol_trend_20261015/ms_trend.py'
E10_RES = json.load(open(U / 'docs/research/multisymbol_trend_20261015/ms_trend_result.json'))
assert sha(E10_SRC) == E10_RES['script_sha256'], 'E10 script hash mismatch'
assert sha(REPO / 'scripts/research/corrected_research_math.py') == 'd07ae7171e2293cbe60d15ae9bc0973d3ef8bd31b9c7b99105f928c029e29047'
e10sums = dict(reversed(l.split()) for l in (U / 'research/multisymbol_trend_20261015/data/SHA256SUMS').read_text().splitlines())
assert sha(U / 'research/multisymbol_trend_20261015/data/ETH-USD.json') == e10sums['ETH-USD.json'], 'E10 ETH data hash'
ARCH = U / 'research/coinbase_eur_daily_20261202'
asums = {}
for l in (ARCH / 'SHA256SUMS').read_text().splitlines():
    h, f = l.split(maxsplit=1); f = f.strip().lstrip('*'); asums[f[2:] if f.startswith('./') else f] = h

# execute E10's function block unchanged (from 'D = 86400' up to the simulator-check comment)
text = E10_SRC.read_text()
block = text[text.index('D = 86400; UTC'): text.index('# ---- simulator check')]
from scripts.research.corrected_research_math import rebalance  # noqa: E402
ns = {'rebalance': rebalance}
exec('import datetime as dt, hashlib, json, math, statistics, sys\n' + block, ns)
sim, stats, load_api, sunday, iso, eligible = ns['sim'], ns['stats'], ns['load_api'], ns['sunday'], ns['iso'], ns['eligible']
Dsec = ns['D']; UTC = dt.timezone.utc
dnum = lambda s: int(dt.datetime.fromisoformat(s).replace(tzinfo=UTC).timestamp()) // Dsec
def first_sunday(day):
    while not sunday(day): day += 1
    return day

def standalone(px, s, lo, hi, fee, slip):
    start = lo
    while start <= hi and not (sunday(start) and eligible(px, s, start)): start += 1
    if start > hi: return None
    cs, tos, fz = sim('trend', px, [s], start, hi, fee, slip)
    ch, _, _ = sim('hold', px, [s], start, hi, fee, slip)
    return {'start': iso(start), 'trend': {**stats(cs, tos), 'days_with_frozen_holding': fz}, 'hold': stats(ch)}

def classify(row):
    Dd, H = row['D'], row['H']
    if Dd is None or Dd['trend']['days'] < 365 or H is None: return 'INCONCLUSIVE'
    if all(row[p]['trend']['sharpe'] >= row[p]['hold']['sharpe'] and row[p]['trend']['max_drawdown_pct'] < row[p]['hold']['max_drawdown_pct'] for p in ('D', 'H')):
        return 'CANDIDATE'
    if all(row[p]['trend']['sharpe'] < row[p]['hold']['sharpe'] for p in ('D', 'H')): return 'REJECTED_UNDER_TESTED_CONDITIONS'
    return 'INCONCLUSIVE'

# Gate 2: reproduce E10 standalone ETH exactly
SLIP = 0.001
per10 = {k: (dnum(a), dnum(b)) for k, (a, b) in E10_RES['periods'].items()}
pxe = {'ETH': load_api(U / 'research/multisymbol_trend_20261015/data/ETH-USD.json')}
gate = {p: standalone(pxe, 'ETH', lo, hi, 0.005, SLIP) for p, (lo, hi) in per10.items()}
stored = E10_RES['standalone_fee0.50']['ETH']
ok = all(gate[p] == stored[p] for p in ('D', 'H'))
print('gate2 E10 ETH reproduction:', ok)
if not ok:
    print('stored', stored['D']['trend'], '\nmine', gate['D']['trend']); sys.exit(3)

# EUR data: combine archive pages per product, verify hashes, parse with E10 load_api
reqs = [json.loads(l) for l in open(ARCH / 'requests.jsonl')]
px = {}
SYMS = ['UNI', 'ATOM', 'FIL']
tmp = HERE / 'combined'; tmp.mkdir(exist_ok=True)
for s in SYMS:
    rows = {}
    for r in reqs:
        if f'/products/{s}-EUR/candles' in r['url']:
            f = r['file']; assert sha(ARCH / f) == asums[f] == r['sha256'], f'hash {f}'
            for row in json.load(open(ARCH / f)): rows[int(row[0])] = row
    p = tmp / f'{s}-EUR.json'; p.write_text(json.dumps([rows[k] for k in sorted(rows)]))
    px[s] = load_api(p)
    days = sorted(px[s]); gaps = [d for d in range(days[0], days[-1] + 1) if d not in px[s]]
    print(s, 'days', len(days), iso(days[0]), iso(days[-1]), 'missing', len(gaps))

end_eur = min(max(px[s]) for s in SYMS)
PER = {'D': per10['D'], 'H': per10['H'], 'post': (first_sunday(per10['H'][1] + 1), end_eur)}
out = {'artifact': 'mandate3_eur_trend_exploratory', 'script_sha256': sha(__file__), 'e10_script_sha256': sha(E10_SRC),
       'gate2_e10_eth_reproduced': ok, 'periods': {k: [iso(a), iso(b)] for k, (a, b) in PER.items()}, 'slippage': SLIP, 'results': {}}
for fee in (0.005, 0.009):
    R = out['results'][str(fee)] = {}
    for s in SYMS:
        row = {p: standalone(px, s, lo, hi, fee, SLIP) for p, (lo, hi) in PER.items()}
        row['classification'] = classify(row) if fee == 0.005 else 'reported only'
        R[s] = row
prim = out['results']['0.005']
out['summary'] = {
    'classifications': {s: prim[s]['classification'] for s in SYMS},
    'lower_drawdown_than_hold_both_D_H': sum(all(prim[s][p] and prim[s][p]['trend']['max_drawdown_pct'] < prim[s][p]['hold']['max_drawdown_pct'] for p in ('D', 'H')) for s in SYMS),
    'sharpe_ge_hold_both_D_H': sum(all(prim[s][p] and prim[s][p]['trend']['sharpe'] >= prim[s][p]['hold']['sharpe'] for p in ('D', 'H')) for s in SYMS)}
json.dump(out, open(HERE / 'm3_eur_trend_result.json', 'x'), indent=1)
for fee in ('0.005', '0.009'):
    for s in SYMS:
        for p in ('D', 'H', 'post'):
            r = out['results'][fee][s][p]
            if r: print(fee, s, p, r['start'], 'trend', r['trend']['end_usd'], r['trend']['sharpe'], r['trend']['max_drawdown_pct'],
                        '| hold', r['hold']['end_usd'], r['hold']['sharpe'], r['hold']['max_drawdown_pct'])
        if fee == '0.005': print('  ->', s, out['results'][fee][s]['classification'])
print(out['summary'])
