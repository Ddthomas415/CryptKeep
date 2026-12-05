import re,subprocess,sys,time
PAT=re.compile(rb'(AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{20,}|sk-[A-Za-z0-9]{32,}|xox[baprs]-[A-Za-z0-9-]{10,}|-----BEGIN (?:RSA |EC |OPENSSH |)PRIVATE KEY-----|organizations/[0-9a-f-]{36}/apiKeys/[0-9a-f-]{36}|tskey-[a-z]+-[A-Za-z0-9]{10,}|hooks\.slack\.com/services/T[A-Z0-9]+/B[A-Z0-9]+/[A-Za-z0-9]+|\b[0-9]{9,10}:[A-Za-z0-9_-]{35}\b|(?i:(api[_-]?key|api[_-]?secret|passphrase|password|secret)\s*[=:]\s*["\']?[A-Za-z0-9+/=_-]{24,}["\']?))')
t0=time.time()
ls=subprocess.run(["git","cat-file","--batch-all-objects","--batch-check=%(objectname) %(objecttype) %(objectsize)"],stdout=subprocess.PIPE,check=True,stderr=subprocess.DEVNULL).stdout.decode().split("\n")
blobs=[l.split()[0] for l in ls if l and l.split()[1]=="blob" and int(l.split()[2])<=262144]
print("blobs<=256K:",len(blobs),"of",sum(1 for l in ls if " blob " in l),file=sys.stderr)
p=subprocess.Popen(["git","cat-file","--batch"],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
hits={}
CH=500
for i in range(0,len(blobs),CH):
    chunk=blobs[i:i+CH]
    p.stdin.write(("\n".join(chunk)+"\n").encode()); p.stdin.flush()
    for oid in chunk:
        hdr=p.stdout.readline().split()
        if len(hdr)<3: continue
        data=p.stdout.read(int(hdr[2])); p.stdout.read(1)
        if b"\0" in data[:4096]: continue
        kinds=set(m.lastindex and m.group(0)[:14].decode("latin1") for m in PAT.finditer(data))
        if kinds: hits[oid]=sorted(k.split("=")[0].split(":")[0].strip().lower() if k else "" for k in kinds)
    print("progress",i+CH,round(time.time()-t0),file=sys.stderr,flush=True)
print("elapsed",round(time.time()-t0),"s; blobs with hits:",len(hits),file=sys.stderr)
for oid,k in hits.items(): print(oid,",".join(k))
