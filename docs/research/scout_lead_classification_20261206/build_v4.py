"""v4 = v3 + evidence_group + independence_note. Groups from URL clustering, title review of all 214 rows,
and verbatim reading of the members marked (read). Rows not in a group: no overlap found by that screen."""
import csv,sys
csv.field_size_limit(10**9)
G=[
("G01 Garcia Seuma cascades","SAME_AUTHOR_SAME_EVENTS: one evidence base (same 7 Binance-perp cascades 2022-25, single author); counts once (read)",
 ["2026-10-21_T11#9","2026-10-26_T11#5"]),
("G02 2025-10-10 cascade","SHARED_EVENT: all describe the same single day; not independent evidence on cascade behaviour (read)",
 ["2026-10-21_T11#8","2026-11-09_T11#10","2026-10-21_T11#9","2026-10-26_T11#5"]),
("G03 Maitre-Pugachyov-Weigert","SAME_PAPER: second row is new detail on the first; counts once",
 ["2026-10-20_T06#3","2026-10-29_T06#8"]),
("G04 CF Benchmarks factor series","SAME_VENDOR_SERIES: CF Broad Cap factor returns / Factor Friday reported repeatedly; one forward record (read)",
 ["2026-10-19_T04#8","2026-10-29_T04#3","2026-10-29_T04#10","2026-10-22_T04#5"]),
("G05 Live momentum products","OVERLAPPING_PERIOD: Vinter CF (top-15, live 2023-) and Hashdex HAMO cover the same 2023-26 majors market; two products, one regime (read)",
 ["2026-10-22_T04#5"]),
("G06 Small-coin underperformance 2021-26","SAME_MARKET_PERIOD: equal-weight top-100 index, size premium after 2021 and CD20 vs CD80 all measure the same small-vs-large gap over overlapping years; corroborating, not independent samples",
 ["2026-10-22_T04#4","2026-10-22_T04#2","2026-10-29_T04#9"]),
("G07 US spot ETF flows","SHARED_DATA: same US spot-ETF flow series since Jan 2024; different authors and methods (read)",
 ["2026-10-22_T01#2","2026-11-23_T01#4"]),
("G08 Upbit listing cohorts","OVERLAPPING_SAMPLE: 107 Upbit listings 2021-25 vs about 190 Upbit listings over about 3 years (read)",
 ["2026-10-22_T02#8","2026-10-27_T02#3"]),
("G09 Airdrop / post-TGE drift","INDEPENDENT_SAMPLES: 2023-and-earlier cohorts vs 2026 cohort; same mechanism, separate events (read)",
 ["2026-10-22_T02#7","2026-10-27_T02#8"]),
("G10 Vol-forecast vs sizing","INDEPENDENT_DATA: futures 1974-2013 and a BTC repo vs separate BTC/ETH repos; same conclusion from separate data counts as corroboration (read)",
 ["2026-10-22_T03#4","2026-10-28_T03#1"]),
("G11 Funding-signal failures","LIKELY_SHARED_DATA (INFERRED): mostly Binance perp funding history; different authors and methods; not checked per study",
 ["2026-10-21_T00#2","2026-10-21_T00#6","2026-10-21_T00#7","2026-11-16_T00#1"]),
("G12 DeFi hack events","LIKELY_SHARED_EVENTS (INFERRED): event lists (DeFiHackLabs, Immunefi) overlap across hack studies",
 ["2026-10-21_T11#4","2026-10-26_T11#1","2026-10-26_T11#2"]),
("G13 Exchange hack events","LIKELY_SHARED_EVENTS (INFERRED): exchange-breach samples overlap",
 ["2026-10-21_T11#5","2026-10-26_T11#4"]),
("G14 Coinbase limit-only phases","REPEATED_REPORT: same Coinbase status history, later update",
 ["2026-10-23_T05#1","2026-10-29_T05#1","2026-10-27_T02#2"]),
("G15 Coinbase fee rework","REPEATED_REPORT: same fee schedule, later corroboration",
 ["2026-10-20_T05#1","2026-10-29_T05#9"]),
("G16 Practitioner momentum/trend nulls","INDEPENDENT_DATA, LOW_QUALITY: different venues and authors (Binance perps, Kraken spot, Coinbase/Binance top-10, top-30 panel)",
 ["2026-10-19_T04#9","2026-10-22_T04#7","2026-10-29_T04#1","2026-10-29_T04#6"]),
("G17 Google search attention","SAME_DATA_SOURCE: Google Trends, overlapping periods, different authors",
 ["2026-10-20_T06#6","2026-10-29_T06#1"]),
("G18 Polymarket token launches","SAME_DATA_SOURCE: Polymarket launch markets and the trade archive",
 ["2026-10-20_T06#4","2026-10-23_T06#3","2026-10-23_T06#4"]),
]
src,dst=sys.argv[1],sys.argv[2]
rows=list(csv.DictReader(open(src,encoding='utf-8')))
keys={r['key'] for r in rows}
mg={};mn={}
for g,n,ks in G:
    for k in ks:
        assert k in keys,k
        mg.setdefault(k,[]).append(g); mn.setdefault(k,[]).append(g.split()[0]+': '+n)
f=list(rows[0].keys()); i=f.index('report_line_start'); f[i:i]=['evidence_group','independence_note']
w=csv.DictWriter(open(dst,'w',encoding='utf-8',newline=''),fieldnames=f,quoting=csv.QUOTE_ALL)
w.writeheader()
for r in rows:
    r['evidence_group']=' ; '.join(mg.get(r['key'],[])) or 'none found'
    r['independence_note']=' ; '.join(mn.get(r['key'],[])) or 'no overlap found by URL clustering and title review (not a proof of independence)'
    w.writerow(r)
print(len(rows),'rows;',len(mg),'leads in',len(G),'groups')
