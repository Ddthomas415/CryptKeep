import sqlite3, sys, glob
n=0
for d in sorted(glob.glob(sys.argv[1]+"/*-*/data/execution.sqlite")):
    try:
        c=sqlite3.connect(f"file:{d}?mode=ro", uri=True); rows=c.execute("select ok,reason_code,consecutive_failures from market_rules_refresh_status").fetchall(); c.close()
    except sqlite3.Error as e: rows=f"ERR {e}"
    n+=1; print(d.split("/")[-3], rows)
print("dbs:", n)
