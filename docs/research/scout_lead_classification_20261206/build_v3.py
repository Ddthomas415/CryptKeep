import csv,re,os,hashlib,json
csv.field_size_limit(10**9)
R='/mnt/user-data/uploads/crypto-bot-pro/docs/research/research_scout/reports/'
v2={r['key']:r for r in csv.DictReader(open('scout_lead_classification_20261206_v2.csv',encoding='utf-8'))}
out=[]
for f in sorted(os.listdir(R)):
    m=re.search(r'_(T\d\d)\.md$',f)
    if not m: continue
    txt=open(R+f,encoding='utf-8').read(); L=txt.split('\n')
    heads=[i for i,l in enumerate(L) if re.match(r'^### \d+\. ',l)]
    for j,i in enumerate(heads):
        k=i+1
        while k<len(L) and not re.match(r'^#{2,3} ',L[k]): k+=1
        while k-1>i and L[k-1].strip()=='': k-=1
        block='\n'.join(L[i:k]); n=int(re.match(r'^### (\d+)\.',L[i]).group(1))
        key=f"{f[:10]}_{m.group(1)}#{n}"; o=v2[key]
        urls=re.findall(r'https?://[^\s)>\]]+',block); urls=[u.rstrip('.,;') for u in urls]
        pm=re.search(r'\*\*(?:Primary URLs?|URLs?)[^*]*:\*\*(.*?)(?=\n- \*\*|\Z)',block,re.S)
        purls=[u.rstrip('.,;') for u in re.findall(r'https?://[^\s)>\]]+',pm.group(1))] if pm else []
        d={k2:o[k2] for k2 in ['key','report','lead','topic','title','code_v1','code_v2','evidence_conclusion','change_reason','role','feasibility','overlap_in_repo','primary_check','disposition']}
        d.update(report_line_start=i+1,report_line_end=k,primary_urls=' | '.join(purls or urls[:1]),all_urls_in_lead=' | '.join(dict.fromkeys(urls)),
                 lead_chars=len(block),lead_sha256=hashlib.sha256(block.encode()).hexdigest(),lead_text_verbatim=block)
        out.append(d)
cols=list(out[0].keys())
with open('scout_lead_classification_20261206_v3.csv','w',newline='',encoding='utf-8') as fh:
    w=csv.DictWriter(fh,fieldnames=cols); w.writeheader(); w.writerows(out)
print(len(out), sum(1 for d in out if not d['primary_urls']))
