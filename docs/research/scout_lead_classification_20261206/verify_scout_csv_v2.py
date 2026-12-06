"""Check a scout lead classification CSV (v3 or later) against the source reports.
Usage: python3 -I -B verify_scout_csv_v2.py <csv> <reports_dir>
Exit 0 only if every check passes; exit 1 otherwise.
Checks: (1) lead headings in the T00-T06 and T11 reports == rows == unique keys, and every heading has a row;
(2) each row's report lines equal lead_text_verbatim, with matching length and SHA-256; (3) primary_urls is
non-empty and every URL in it occurs in that row's source lines. Replaces verify_scout_csv.py, which printed
problems without a failing exit code, did not enforce the count equality and did not check URL contents."""
import csv, sys, hashlib, re, os
csv.field_size_limit(10**9)
rows = list(csv.DictReader(open(sys.argv[1], encoding='utf-8'))); D = sys.argv[2]
problems = []
heads = set()
for f in sorted(os.listdir(D)):
    m = re.search(r'_(T0[0-6]|T11)\.md$', f)
    if not m: continue
    for l in open(os.path.join(D, f), encoding='utf-8'):
        h = re.match(r'^### (\d+)\. ', l)
        if h: heads.add(f"{f[:10]}_{m.group(1)}#{h.group(1)}")
keys = [r['key'] for r in rows]
if not (len(heads) == len(rows) == len(set(keys))): problems.append(f"count mismatch: headings {len(heads)}, rows {len(rows)}, unique keys {len(set(keys))}")
for k in sorted(heads - set(keys)): problems.append(f"{k}: heading without row")
for k in sorted(set(keys) - heads): problems.append(f"{k}: row without heading")
ok = 0
for r in rows:
    L = open(os.path.join(D, os.path.basename(r['report'])), encoding='utf-8').read().split('\n')
    src = '\n'.join(L[int(r['report_line_start']) - 1:int(r['report_line_end'])])
    good = src == r['lead_text_verbatim'] and hashlib.sha256(src.encode()).hexdigest() == r['lead_sha256'] and len(src) == int(r['lead_chars'])
    if good: ok += 1
    else: problems.append(f"{r['key']}: text, length or hash differs from source lines")
    urls = [u.strip() for u in r['primary_urls'].split(' | ') if u.strip()]
    if not urls: problems.append(f"{r['key']}: no primary URL")
    for u in urls:
        if u not in src: problems.append(f"{r['key']}: primary URL not in source lines: {u}")
print(f"headings {len(heads)}; rows {len(rows)}; unique keys {len(set(keys))}; rows identical to source lines {ok}; problems {len(problems)}")
for p in problems: print("PROBLEM", p)
sys.exit(1 if problems else 0)
