import re,glob,csv,os,collections
R='/mnt/user-data/uploads/crypto-bot-pro/docs/research/research_scout/reports'
rows=[]
for f in sorted(os.listdir(R)):
    m=re.search(r'_(T\d\d)\.md$',f)
    if not m: continue
    txt=open(os.path.join(R,f),encoding='utf-8').read()
    for h in re.finditer(r'^### (\d+)\. (.*?)$(.*?)(?=^### |^## |\Z)',txt,re.S|re.M):
        b=h.group(3)
        def fld(pat):
            x=re.search(r'^- \*\*(?:%s)[^*]*:\*\*\s*(.*?)(?=^- \*\*|\Z)'%pat,b,re.S|re.M)
            return re.sub(r'\s+',' ',x.group(1)).strip() if x else ''
        url=re.search(r'\*\*(?:Primary URL|URLs?):\*\*\s*(\S+)',b)
        rows.append(dict(key=f"{f[:10]}_{m.group(1)}#{h.group(1)}",report=f"docs/research/research_scout/reports/{f}",lead=int(h.group(1)),topic=m.group(1),
          title=h.group(2).strip(),primary_url=url.group(1).rstrip('.;,') if url else '',
          claimed=fld('Claimed effect|Summary'),counter=fld('Strongest counter|Counter-evidence|Counter'),data=fld('Data'),repo=fld('Repo relation|Relation to repo'),scout_status=fld('Status') or 'UNTESTED'))
C="""R2F R1F R2F RNF R1F R1F D0F R1P RNV R1F L1P D0F R1P L1F R1P R1F RNF D0F RNF D0F E0F D0P E1F E1V E1F D0F E0P E1F E1F E1V O0F O0F L0F L1F L1F L1F L1F E1F LNF O0F D0F CNV R1V L1F C2V RNV RNV D0F C0V L1V D0F RNF D0F RNF RNF RNF R1P D0F R1F D0F L3F R0F L1P D0F L1F L1F L1F R1V L1F D0F R2F E1F LNF E1F E1F D1F D1F L1F D0P D0F R1F RNF D0F R1P RNF RNF RNF R2F R1F L1F D0F E0F E1F E2F E1F E1F D0P E1F E1F E1F L1P R1F D0F L1F R0F L1F D0P L2F D0F L1F L1F LNF LNF L1F L0F O0F O0F D0F D0F D0F LNV D0F R1V L1F D0F C0V E1F RNF R2F L1P D0P D0F D0P D0F D0P RNF D0F R0F L1F RNF L1F D0P L1F R1F L1F L1F L0F L2F D0F L1F L2F L1F L1F D0F D0F RNF R1F R1F R2F R2F R1F RNF C2P R1F R1P D0F E0F D0F E1F E1F D0F D0F E2F E1F E1F R2F RNF L1F R1F D0F L1F D0F R1F RNF L1F L1F L2F O0F O0F O0F O0F O0F O0F L1F R2V D0F D0F D0F RNF D1F D0F D0F D0F D0F D0F D0F R0F RNF D0F D0F D0F R1P R1F R1P""".split()
assert len(C)==len(rows),(len(C),len(rows))
role={'R':'return generation','L':'loss avoidance / risk screen','E':'execution or cost','C':'capital efficiency / carry','D':'data or method input','O':'operational resilience'}
grade={'3':'holdout or out-of-sample result reported (per scout summary)','2':'peer-reviewed or out-of-sample significant, costs not shown (per scout summary)','1':'abstract-only, small n, in-sample or anecdotal (per scout summary)','0':'no economic claim','N':'null or negative evidence for the claimed direction'}
feas={'F':'free data; fits long-only Coinbase spot','P':'paid data or forward collection needed','V':'needs another venue, derivatives or shorting (owner routing)'}
overlap={'2026-10-19_T04#1':'CTREND-OOS draft (docs/research/ctrend_oos_20261022)','2026-10-19_T04#3':'LOWVOL-1 result FRESH_VALIDATION_CANDIDATE (docs/research/lowvol_1_eur_20261205)',
'2026-10-22_T04#8':'XSECT-CHAR-1 draft H6/H7','2026-10-27_T01#2':'XSECT-CHAR-1 draft H4 (supply growth)','2026-10-22_T02#1':'FRESH-1 (U-13, held); DISTRESS-1 draft age predictor; ENTR-CB-1 STOP consistent',
'2026-10-21_T00#5':'carry feasibility 2026-10-12 ($1,000, 30 days, OKX BTC/ETH): negative after costs for that scope','2026-10-21_T00#2':'carry feasibility 2026-10-12','2026-10-26_T00#7':'funding_extreme context-only (funding_context_qualification_20261029.md)',
'2026-11-16_T00#1':'funding_extreme context-only; E7 FAIL (overlay)','2026-10-22_T03#1':'basket regime FAIL in H (200-day gate); E7 redundant','2026-10-29_T04#4':'short-term reversal family (leader pullback studies) for small coins; E6 / EUR ranking for continuation',
'2026-10-29_T04#5':'none (not in XSECT-CHAR-1)','2026-10-29_T04#8':'none','2026-10-29_T06#1':'CMC trending log (different attention source)','2026-10-23_T05#4':'E1 (excluded from this assignment)',
'2026-11-16_T00#5':'reversal diagnostic (INCONCLUSIVE); item 26 fix','2026-10-29_T04#1':'BTC+ETH candidate (incumbent)'}
primary={'2026-10-29_T04#8':'CHECKED NBER w33640: Table 5 long-only high staking ratio mean 22.873%, sd 80.737%, MDD 93.013%, Sharpe 0.283 (all assets 15.577%, Sharpe 0.199, MDD 92.934%); Table 7 long-only high carry 49.416%, Sharpe 0.608, MDD 90.419%; long-short carry Sharpe 1.602, MDD 29.966%; 66 tokens 2018-07..2022-11; costs not seen; no out-of-sample test seen',
'2026-10-29_T04#4':'CHECKED full text: k=1 (distance from 1-week high), not 52-week; 2017-06..2022-12, CMC incl. delisted; large/liquid high-momentum Q5-Q1 2.68%/wk t=4.933 but profit mainly from the short leg; Q5 alone 0.69%/wk t=0.83; small/illiquid Q5-Q1 -3.67%/wk t=-9.032, profit mainly from buying Q1 small losers, driven by very low volume, author warns execution at closes may be unattainable; no costs, Sharpe or drawdown',
'2026-10-21_T00#5':'CHECKED v1.0: Binance, 18 coins, 2020-08-11..2022-06-20, in-sample; BTC Tether carry mean 21.84%/yr, Sharpe 11.468, gross of fees and margin; liquidation without recourse; leverage cut 125x->50x 2021-07-23; see also BIS WP 1087 (carry >10%/yr, up to 60%, high carry predicts crashes, margin spikes and liquidations)'}
def disp(r):
    g,ro=r['grade'],r['role']
    if r['key'] in primary: return 'primary source checked; see primary_check'
    if ro=='O': return 'not an economic opportunity (bot resilience); routed to engineering context'
    if g=='N': return 'counter-evidence for the claimed direction (scout summary); kept as evidence, not as an opportunity'
    if ro=='D' or g=='0': return 'data/method input or no economic claim; not ranked'
    if g=='1': return 'weak per scout summary; neither promoted nor rejected; primary source not checked'
    return 'candidate for primary-source check before any ranking'
out=[]
for r,c in zip(rows,C):
    r['role'],r['grade'],r['feas']=role[c[0]],grade[c[1]],feas[c[2]]
    r['overlap_in_repo']=overlap.get(r['key'],'')
    r['primary_check']=primary.get(r['key'],'not checked')
    r['code']=c; r['disposition']=disp(dict(role=c[0],grade=c[1],key=r['key']))
    out.append(r)
cols=['key','report','lead','topic','title','primary_url','code','role','grade','feas','disposition','overlap_in_repo','primary_check','claimed','counter','data','repo','scout_status']
with open('scout_lead_classification_20261206.csv','w',newline='',encoding='utf-8') as fh:
    w=csv.DictWriter(fh,fieldnames=cols); w.writeheader(); [w.writerow({k:r.get(k,'') for k in cols}) for r in out]
print(len(out)); print(collections.Counter(r['disposition'] for r in out))
print(sum(1 for r in out if not r['claimed']), 'rows without claimed text')
