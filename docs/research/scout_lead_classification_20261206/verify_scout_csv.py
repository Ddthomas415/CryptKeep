"""Check scout_lead_classification_20261206_v3.csv against the source reports.
Usage: python3 verify_scout_csv.py <csv> <reports_dir>   (reports_dir = docs/research/research_scout/reports)"""
import csv,sys,hashlib,re,os
csv.field_size_limit(10**9)
rows=list(csv.DictReader(open(sys.argv[1],encoding='utf-8'))); D=sys.argv[2]
ok=0; problems=[]
heads=0
for f in os.listdir(D):
    if re.search(r'_T(0[0-6]|11)\.md$',f): heads+=sum(1 for l in open(os.path.join(D,f),encoding='utf-8') if re.match(r'^### \d+\. ',l))
for r in rows:
    L=open(os.path.join(D,os.path.basename(r['report'])),encoding='utf-8').read().split('\n')
    src='\n'.join(L[int(r['report_line_start'])-1:int(r['report_line_end'])])
    good = src==r['lead_text_verbatim'] and hashlib.sha256(src.encode()).hexdigest()==r['lead_sha256'] and len(src)==int(r['lead_chars'])
    ok+=good
    if not good: problems.append(r['key'])
    if not r['primary_urls']: problems.append(r['key']+':no_url')
print(f"leads in source reports (T00-T06, T11): {heads}; rows: {len(rows)}; unique keys: {len({r['key'] for r in rows})}; rows identical to source lines: {ok}; problems: {problems or 'none'}")
