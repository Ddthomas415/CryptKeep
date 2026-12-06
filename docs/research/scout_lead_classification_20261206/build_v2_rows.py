import re,os,csv,collections,json
R='/mnt/user-data/uploads/crypto-bot-pro/docs/research/research_scout/reports'
FIELDS=[('summary',r'Summary'),('claimed_effect',r'Claimed effect[^*]*'),('counter_evidence',r'Strongest counter[^*]*|Counter-evidence[^*]*'),('risks',r'Risks[^*]*'),('data_cost',r'Data[^*]*'),('repo_relation',r'Repo relation[^*]*|Relation to repo[^*]*'),('next_step',r'(?:Bounded )?[Nn]ext step[^*]*'),('scout_status',r'Status[^*]*')]
rows=[]
for f in sorted(os.listdir(R)):
    m=re.search(r'_(T\d\d)\.md$',f)
    if not m: continue
    txt=open(os.path.join(R,f),encoding='utf-8').read()
    lines=txt.split('\n')
    for h in re.finditer(r'^### (\d+)\. (.*?)$(.*?)(?=^### |^## |\Z)',txt,re.S|re.M):
        b=h.group(3); start=txt[:h.start()].count('\n')+1; end=start+h.group(0).count('\n')
        d=dict(key=f"{f[:10]}_{m.group(1)}#{h.group(1)}",report=f"docs/research/research_scout/reports/{f}",report_lines=f"{start}-{end}",lead=int(h.group(1)),topic=m.group(1),title=h.group(2).strip())
        u=re.search(r'\*\*(?:Primary URL|URLs?)[^*]*:\*\*\s*(\S+)',b) or re.search(r'(https?://\S+)',b)
        d['primary_url']=u.group(1).rstrip('.;,)') if u else ''
        for name,pat in FIELDS:
            x=re.search(r'^- \*\*(?:%s):\*\*\s*(.*?)(?=^- \*\*|\Z)'%pat,b,re.S|re.M)
            d[name]=re.sub(r'\s+',' ',x.group(1)).strip() if x else ''
        d['lead_text_verbatim']=h.group(0).strip()
        rows.append(d)
json.dump(rows,open('rows2.json','w'))
print(len(rows), sum(1 for r in rows if not r['primary_url']), sum(1 for r in rows if not r['claimed_effect']))
