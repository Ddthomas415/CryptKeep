"""Synthetic helper regressions: no tracker main, market or account calls."""
from contextlib import redirect_stdout
from copy import deepcopy
import datetime as dt
import fcntl
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import socket
import sqlite3
import subprocess
import pytest

ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path(os.environ.get("TRACKER_SUPPORT_SOURCE",ROOT/"docs/research/btc_eth_forward_experiment_20261112"))
UTC=dt.timezone.utc
A=dt.datetime(2026,10,26,tzinfo=UTC)
REQUIRED=("rule","rule_band10","mix_25_25_50")
ACCOUNTS=REQUIRED+("hold_btc","cash")

def load(name):
    spec=importlib.util.spec_from_file_location("test_"+name,SOURCE/(name+".py"))
    module=importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module

@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*a,**kw): raise AssertionError("external work")
    for n in ("socket","create_connection","getaddrinfo"): monkeypatch.setattr(socket,n,forbidden)
    monkeypatch.setattr(subprocess,"Popen",forbidden)
    monkeypatch.setattr(sqlite3,"connect",forbidden)

def meta(row,receipt):
    day=row.get("day",row.get("exec_day",row.get("decision_day")))
    end=dt.datetime.fromisoformat(day).replace(tzinfo=UTC)+dt.timedelta(days=1)
    lag=(receipt-end).total_seconds()/3600
    return {**row,"recorded_utc":receipt.isoformat(),"recorded_lag_hours":round(lag,2),"reconstructed":lag>24}

def decisions(lags=(1,)):
    rows=[]
    for i,lag in enumerate(lags):
        e=A+dt.timedelta(weeks=i)
        for n in REQUIRED:
            target={"BTC":.25,"ETH":.25} if n=="mix_25_25_50" else {}
            rows.append(meta({"ledger":"decisions","account":n,"decision_day":(e-dt.timedelta(days=1)).date().isoformat(),"target":target},e+dt.timedelta(hours=lag)))
    return rows

def write(state,kind,rows):
    (state/(kind+".jsonl")).write_text("".join(json.dumps(r)+"\n" for r in rows))

@pytest.fixture
def ledger(tmp_path):
    p=tmp_path/"state";p.mkdir()
    for n,rows in (("decisions",decisions()),("marks",[]),("executions",[])): write(p,n,rows)
    return p

def run(name,state,now=None,baseline=A,destination=None):
    out=destination or state.parent/("out_"+str(len(list(state.parent.glob("out_*"))))+".json")
    args=[str(state),baseline.isoformat() if isinstance(baseline,dt.datetime) else baseline]
    if now is not None: args+=([now.isoformat()] if name=="classify_weeks" else ["--now",now.isoformat()])
    args+=["--json",str(out)]
    with redirect_stdout(io.StringIO()): load(name).main(args)
    return json.loads(out.read_text())

def baseline_rows(p):
    receipt=A+dt.timedelta(hours=1);decs=decisions();initial=(A-dt.timedelta(days=8)).date().isoformat()
    decs[0]["inputs"]={s:{"close":100,"close_28d_ago":101,"vol30_annual":.2} for s in ("BTC","ETH")}
    decs[1]["inputs_same_as"]="rule"
    wallets={"rule":(1000,{}),"rule_band10":(1000,{}),"mix_25_25_50":(500,{"BTC":2.5,"ETH":2.5}),"hold_btc":(0,{"BTC":10})}
    prior=[meta({"ledger":"decisions","account":n,"decision_day":initial,"target":{"BTC":1} if n=="hold_btc" else {"BTC":.25,"ETH":.25} if n=="mix_25_25_50" else {}},A-dt.timedelta(days=6,hours=23)) for n in wallets]
    exe=[meta({"ledger":"executions","account":n,"decision_day":initial,"exec_day":(A-dt.timedelta(days=7)).date().isoformat(),"cash_after":c,"units_after":u,"cost_usd":0,"open_prices":{"BTC":100,"ETH":100},"execution_basis":"modelled_next_open_from_public_daily_candle","observed_fill":False},receipt) for n,(c,u) in wallets.items()]
    marks=[meta({"ledger":"marks","account":n,"day":(A-dt.timedelta(days=1)).date().isoformat(),"nav_usd":1000},receipt) for n in ACCOUNTS]
    write(p,"decisions",prior+decs);write(p,"executions",exe);write(p,"marks",marks)
    return marks,exe,prior+decs

@pytest.mark.parametrize("lag,status",[(24,"ON_TIME"),(24.0001,"RECONSTRUCTED"),(48,"RECONSTRUCTED"),(48.0001,"MISSING")])
def test_source_clock_not_rounded_lag(ledger,lag,status):
    write(ledger,"decisions",decisions((lag,)))
    if lag in (24,48):
        with pytest.raises(ValueError,match="ambiguous.*precision"):
            run("classify_weeks",ledger,A+dt.timedelta(hours=50))
        return
    assert run("classify_weeks",ledger,A+dt.timedelta(hours=50))["weeks"][0]["status"]==status

@pytest.mark.parametrize("n,expected",[(3,"VALID_DATA_QUALITY"),(4,"INVALID")])
def test_reconstruction_limit(ledger,n,expected):
    write(ledger,"decisions",decisions((40,)*n+(1,)*(26-n)))
    assert run("classify_weeks",ledger,A+dt.timedelta(weeks=26))["first_window_data_quality"]==expected

@pytest.mark.parametrize("case",["lag","missing_time","future","nan","negative","bool","wrong_ledger","duplicate","duplicate_key"])
def test_invalid_records_refused(ledger,case):
    rows=decisions()
    if case=="lag": rows[0]["recorded_lag_hours"]=0
    elif case=="missing_time": rows[0].pop("recorded_utc")
    elif case=="future": rows[0].update(recorded_utc=(A+dt.timedelta(hours=40)).isoformat(),recorded_lag_hours=40,reconstructed=True)
    elif case=="nan": rows[1]["recorded_lag_hours"]=float("nan")
    elif case=="negative": rows[0]["recorded_lag_hours"]=-1
    elif case=="bool": rows[0]["recorded_lag_hours"]=True
    elif case=="wrong_ledger": rows[0]["ledger"]="marks"
    elif case=="duplicate": rows.append(deepcopy(rows[0]))
    write(ledger,"decisions",rows)
    if case=="duplicate_key":
        f=ledger/"decisions.jsonl";f.write_text(f.read_text().replace('"account": "rule"','"account": "cash", "account": "rule"',1))
    with pytest.raises((ValueError,OSError)): run("classify_weeks",ledger,A+dt.timedelta(hours=2))

def test_default_now_json_and_deadlines(ledger):
    write(ledger,"decisions",[])
    assert run("classify_weeks",ledger)["weeks"][0]["status"]=="MISSING"
    for now,status in ((A-dt.timedelta(seconds=1),"FUTURE"),(A+dt.timedelta(hours=47),"PENDING"),(A+dt.timedelta(hours=48),"MISSING")):
        assert run("classify_weeks",ledger,now)["weeks"][0]["status"]==status

@pytest.mark.parametrize("name",["classify_weeks","freeze_baseline_a"])
@pytest.mark.parametrize("case",["input","existing","symlink","hardlink","inside_state"])
def test_no_clobber(ledger,tmp_path,name,case):
    baseline_rows(ledger);victim=ledger/"decisions.jsonl";out=tmp_path/"target.json"
    if case=="input":out=victim
    elif case=="existing":out.write_text("prior evidence")
    elif case=="symlink":out.symlink_to(victim)
    elif case=="hardlink":os.link(victim,out)
    else:out=ledger/"new.json"
    before=victim.read_bytes();previous=out.read_bytes() if out.exists() else None
    with pytest.raises((ValueError,OSError)):run(name,ledger,A+dt.timedelta(hours=2),destination=out)
    assert victim.read_bytes()==before
    if previous is not None:assert out.read_bytes()==previous

@pytest.mark.parametrize("case",["missing_btc","null","nan","negative","nav","missing_price","missing_target","duplicate_mark","lineage"])
def test_bad_baseline_not_complete(ledger,case):
    marks,exe,decs=baseline_rows(ledger)
    if case=="missing_btc":exe=[r for r in exe if r["account"]!="hold_btc"]
    elif case=="null":exe[0]["units_after"]=None
    elif case=="nan":marks[0]["nav_usd"]=float("nan")
    elif case=="negative":exe[0]["cash_after"]=-1
    elif case=="nav":marks[0]["nav_usd"]=2000
    elif case=="missing_price":decs[-3].pop("inputs")
    elif case=="missing_target":decs[-1]["target"]=None
    elif case=="duplicate_mark":marks.append(deepcopy(marks[0]))
    elif case=="lineage":exe[0]["decision_day"]="2026-10-11"
    write(ledger,"marks",marks);write(ledger,"executions",exe);write(ledger,"decisions",decs)
    try:result=run("freeze_baseline_a",ledger,A+dt.timedelta(hours=2))
    except ValueError:return
    assert result["complete"] is False

def test_good_baseline_and_control_wallets(ledger):
    baseline_rows(ledger);r=run("freeze_baseline_a",ledger,A+dt.timedelta(hours=2))
    assert r["complete"] is True and r["frozen"] is False
    assert r["accounts"]["hold_btc"]["wallet_carried_into_A"]["units_after"]=={"BTC":10}
    assert r["accounts"]["cash"]["wallet_carried_into_A"]["cash_after"]==1000
    assert r["prices_at_A"]=={"BTC":100,"ETH":100}

@pytest.mark.parametrize("name",["classify_weeks","freeze_baseline_a"])
@pytest.mark.parametrize("a",["2026-10-26T00:00:00-05:00","2026-10-26T00:00:00","2026-10-27T00:00:00Z"])
def test_utc_boundary(ledger,name,a):
    baseline_rows(ledger)
    with pytest.raises(ValueError):run(name,ledger,A+dt.timedelta(hours=2),baseline=a)

@pytest.mark.parametrize("name,kind",[("classify_weeks","decisions"),("freeze_baseline_a","marks")])
def test_hash_matches_parsed_bytes(ledger,monkeypatch,name,kind):
    baseline_rows(ledger)
    path=ledger/(kind+".jsonl")
    original=Path.read_text
    changed=[]
    def interpose(p,*a,**kw):
        if p==path and not changed:
            changed.append(True)
            rows=json.loads("["+",".join(p.read_bytes().decode().splitlines())+"]")
            if kind=="decisions": rows[0]["target"]={"BTC":.1}
            else: rows[0]["nav_usd"]=2000
            write(ledger,kind,rows)
        return original(p,*a,**kw)
    monkeypatch.setattr(Path,"read_text",interpose)
    r=run(name,ledger,A+dt.timedelta(hours=2))
    files=r.get("files",r.get("ledger_files"))
    assert files[kind+".jsonl"]["sha256"]==hashlib.sha256(path.read_bytes()).hexdigest()

def test_snapshot_refuses_changed_files(ledger,monkeypatch):
    m=load("classify_weeks"); original=m._read_once
    def interpose(path,expected):
        raw=original(path,expected)
        if path.name=="decisions.jsonl": path.write_bytes(raw+b"\n")
        return raw
    monkeypatch.setattr(m,"_read_once",interpose)
    with pytest.raises(ValueError,match="snapshot_changed"):m.snapshot(ledger)

def test_snapshot_refuses_active_writer_without_creating_lock(ledger):
    m=load("classify_weeks")
    assert not (ledger/".lock").exists()
    assert m.snapshot(ledger)["capture"]=="stable_copy_no_lock"
    assert not (ledger/".lock").exists()
    (ledger/".lock").write_text("")
    with (ledger/".lock").open("rb") as writer:
        fcntl.flock(writer,fcntl.LOCK_EX|fcntl.LOCK_NB)
        with pytest.raises(ValueError,match="writer_active"):m.snapshot(ledger)
    assert m.snapshot(ledger)["capture"]=="shared_tracker_lock"

def test_partial_output_failure_never_overwrites_prior_evidence(ledger,tmp_path,monkeypatch):
    m=load("classify_weeks"); old=(ledger/"decisions.jsonl").read_bytes()
    def fail(fd):raise OSError("synthetic durability failure")
    monkeypatch.setattr(m.os,"fsync",fail)
    target=tmp_path/"new_failure.json"
    with pytest.raises(OSError):m.write_report({"complete":False},target,ledger)
    assert (ledger/"decisions.jsonl").read_bytes()==old
    with pytest.raises(FileExistsError):m.write_report({},target,ledger)

def test_input_symlink_refused(ledger,tmp_path):
    outside=tmp_path/"copied_decisions.jsonl"
    outside.write_bytes((ledger/"decisions.jsonl").read_bytes())
    (ledger/"decisions.jsonl").unlink()
    (ledger/"decisions.jsonl").symlink_to(outside)
    with pytest.raises((ValueError,OSError)):run("classify_weeks",ledger,A+dt.timedelta(hours=2))

def test_unknown_payload_fields_not_exported(ledger):
    marks,exe,decs=baseline_rows(ledger)
    for row in marks+exe+decs:row["unapproved_debug_field"]="SYNTHETIC_PRIVATE_MARKER"
    write(ledger,"marks",marks);write(ledger,"executions",exe);write(ledger,"decisions",decs)
    result=run("freeze_baseline_a",ledger,A+dt.timedelta(hours=2))
    assert "SYNTHETIC_PRIVATE_MARKER" not in json.dumps(result)

def test_saved_october_and_missing_future_baseline_read_only(tmp_path):
    state=ROOT/"docs/research/paper_btc_eth_trend_v2_20261012/state"
    paths=[state/n for n in ("decisions.jsonl","executions.jsonl","marks.jsonl","state.json")]
    paths += [ROOT/"docs/research/paper_btc_eth_trend_v2_20261012/tracker.py",
              ROOT/"scripts/research/corrected_research_math.py",
              ROOT/"docs/research/btc_eth_forward_experiment_20261112/CRITERIA_DRAFT_V3_3.md"]
    fingerprints=lambda:[hashlib.sha256(p.read_bytes()).hexdigest() for p in paths]
    before=fingerprints()
    old=run("freeze_baseline_a",state,dt.datetime(2026,11,15,12,34,45,tzinfo=UTC),destination=tmp_path/"october.json")
    assert old["complete"] is True,old["absent"]
    future=run("freeze_baseline_a",state,dt.datetime(2026,11,15,12,34,45,tzinfo=UTC),
        baseline="2026-11-16T00:00:00Z",destination=tmp_path/"future_incomplete.json")
    assert future["complete"] is False and future["frozen"] is False
    timing=run("classify_weeks",state,dt.datetime(2026,11,15,12,34,45,tzinfo=UTC),
        baseline="2026-10-19T00:00:00Z",destination=tmp_path/"timing.json")
    assert [r["status"] for r in timing["weeks"][:4]]==["MISSING","ON_TIME","MISSING","MISSING"]
    assert before==fingerprints()

def test_missing_prior_execution_cannot_select_stale_wallet(ledger):
    marks,exe,decs=baseline_rows(ledger)
    later=A+dt.timedelta(weeks=1)
    current=deepcopy(decs[-3:])
    for row in current:
        row["decision_day"]=(later-dt.timedelta(days=1)).date().isoformat()
        row.update(meta(row,later+dt.timedelta(hours=1)))
    recent=[]
    for row in exe:
        if row["account"] not in REQUIRED:continue
        row=deepcopy(row);row.update(decision_day=(A-dt.timedelta(days=1)).date().isoformat(),exec_day=A.date().isoformat())
        recent.append(meta(row,later+dt.timedelta(hours=1)))
    for row in marks:
        row["day"]=(later-dt.timedelta(days=1)).date().isoformat()
        row.update(meta(row,later+dt.timedelta(hours=1)))
    write(ledger,"decisions",decs+current)
    write(ledger,"marks",marks)
    write(ledger,"executions",exe+[r for r in recent if r["account"]!="rule"])
    result=run("freeze_baseline_a",ledger,later+dt.timedelta(hours=2),baseline=later)
    assert result["complete"] is False
    assert any("missing_execution" in s for s in result["absent"])

@pytest.mark.parametrize("hours",[24,48])
def test_producer_precision_does_not_prove_deadline_side(ledger,hours):
    rows=decisions((hours+.5/3600,)+(1,)*25)
    for row in rows:row["recorded_utc"]=dt.datetime.fromisoformat(row["recorded_utc"]).isoformat(timespec="seconds")
    write(ledger,"decisions",rows)
    with pytest.raises(ValueError,match="ambiguous.*precision"):
        run("classify_weeks",ledger,A+dt.timedelta(weeks=26))

@pytest.mark.parametrize("hours,status",[(24-2/3600,"ON_TIME"),(24+2/3600,"RECONSTRUCTED"),(48-2/3600,"RECONSTRUCTED"),(48+2/3600,"MISSING")])
def test_producer_precision_away_from_deadline_is_classified(ledger,hours,status):
    rows=decisions((hours,))
    for row in rows:row["recorded_utc"]=dt.datetime.fromisoformat(row["recorded_utc"]).isoformat(timespec="seconds")
    write(ledger,"decisions",rows)
    assert run("classify_weeks",ledger,A+dt.timedelta(hours=50))["weeks"][0]["status"]==status

def test_whitelist_is_ledger_specific(ledger):
    marks,exe,decs=baseline_rows(ledger)
    for row in marks:row["cash_after"]="SYNTHETIC_CROSS_LEDGER_MARKER"
    for row in exe:row["nav_usd"]="SYNTHETIC_CROSS_LEDGER_MARKER"
    for row in decs:row["units_after"]="SYNTHETIC_CROSS_LEDGER_MARKER"
    write(ledger,"marks",marks);write(ledger,"executions",exe);write(ledger,"decisions",decs)
    assert "SYNTHETIC_CROSS_LEDGER_MARKER" not in json.dumps(run("freeze_baseline_a",ledger,A+dt.timedelta(hours=2)))
