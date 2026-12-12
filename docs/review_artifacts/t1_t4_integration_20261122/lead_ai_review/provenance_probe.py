import os,hashlib,sys
def files(root):
    out={}
    for r,ds,fs in os.walk(root):
        for f in fs:
            p=os.path.relpath(os.path.join(r,f),root); out[p]=hashlib.sha256(open(os.path.join(r,f),'rb').read()).hexdigest()
    return out
B=files('/opt/ib'); T={k:files('/opt/'+k) for k in ('i1','i2','i3','i4')}; I=files('/opt/iint')
changed={k:{p for p in set(v)|set(B) if v.get(p)!=B.get(p)} for k,v in T.items()}
int_changed={p for p in set(I)|set(B) if I.get(p)!=B.get(p)}
allp=set().union(*changed.values())|int_changed
rows=[]
for p in sorted(allp):
    by=[k for k in T if p in changed[k]]
    if p not in int_changed: verdict="MISSING_FROM_INTEGRATION"
    elif not by: verdict="EXTRA_IN_INTEGRATION"
    elif len(by)==1: verdict="identical_to_"+by[0] if I.get(p)==T[by[0]].get(p) else "DIFFERS_FROM_"+by[0]
    else:
        same=[k for k in by if I.get(p)==T[k].get(p)]
        verdict="SHARED("+"+".join(by)+")"+(" equals "+",".join(same) if same else " reconciled")
    rows.append((verdict,p))
import collections
c=collections.Counter(v.split('_to_')[0] if v.startswith('identical') else v for v,_ in rows)
for v,p in rows:
    if not v.startswith('identical'): print(v,p)
print({k:sum(1 for v,_ in rows if v==("identical_to_"+k)) for k in T}, "total files", len(rows))
