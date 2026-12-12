import json,gzip,re,time,urllib.request,os,hashlib,datetime as dt
av=json.load(open('availability.json'))
seen=set(); rows=[]
for o in av:
    c=o['closest']
    if not c or c.get('status')!='200': continue
    ts=c['timestamp']
    if ts<'20250101': continue
    key=(ts,o['url'])
    if key in seen: continue
    seen.add(key)
    f='wb_%s_%s'%(ts,o['url'].replace('/','_').replace('.','_'))
    if not os.path.exists(f):
        url='https://web.archive.org/web/%sid_/https://%s'%(ts,o['url'])
        try:
            b=urllib.request.urlopen(url,timeout=90).read(); open(f,'wb').write(b)
        except Exception as e:
            rows.append({'ts':ts,'url':o['url'],'error':str(e)}); continue
        time.sleep(2)
    b=open(f,'rb').read()
    try: b=gzip.decompress(b)
    except Exception: pass
    s=b.decode('utf8','replace')
    rec={'ts':ts,'url':o['url'],'file':f,'sha256':hashlib.sha256(open(f,'rb').read()).hexdigest()}
    for k in ['fees','revenue','holdersRevenue']:
        m=re.search(r'"%s":\{"total24h":([0-9.eE+-]+|null),"total7d":([0-9.eE+-]+|null),"total30d":([0-9.eE+-]+|null)(?:,"totalAllTime":([0-9.eE+-]+|null))?'%k,s)
        rec[k]=[None if x in (None,'null') else float(x) for x in m.groups()] if m else None
    rows.append(rec)
json.dump(rows,open('vintages_parsed.json','w'),indent=1)
for r in rows: print(r['ts'],r['url'],'F',r.get('fees'),'R',r.get('revenue'),'HR',r.get('holdersRevenue'),r.get('error',''))
