"""Runner for the frozen 12-coin per-coin trend test (PREREGISTRATION.md 77ca3cbd..., AMENDMENT_1_DATA_SOURCE.md).
Research only. Uses E10's simulator functions from ms_trend.py, verified by SHA-256 and extracted without running
that file's own study code (the file runs its study at import time). Nothing in ms_trend.py is edited.

Usage:
  python3 -B run_mandate12.py check   # hashes, step-3 data report, simulator check on E10's 10 coins; no 12-coin result
  python3 -B run_mandate12.py run     # the single approved run; refuses if result.json exists
  optional second argument: path to xs_momentum_20261012_candles_v1 (default: the laptop location)
"""
import ast, csv, datetime as dt, hashlib, io, json, math, os, statistics, sys, tarfile
from pathlib import Path
from statistics import NormalDist

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ARCH = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT.parent.parent / "Documents" / "cryptkeep_data_archive" / "xs_momentum_20261012_candles_v1"
sha = lambda b: hashlib.sha256(b).hexdigest()
PINS = {
    ROOT / "docs/research/multisymbol_trend_20261015/ms_trend.py": "550dc2ea708c2a37a56f58f41b81b3a25d16f6077a8fa52b0a4bef2b287468cc",
    ROOT / "scripts/research/corrected_research_math.py": "d07ae7171e2293cbe60d15ae9bc0973d3ef8bd31b9c7b99105f928c029e29047",
    HERE / "PREREGISTRATION.md": "77ca3cbd1299c312fe7fcdcef08492515bc106791bbffe99af9dae0a7bf3e2af",
    HERE / "AMENDMENT_1_DATA_SOURCE.md": "c8bafb5e6832ee4f5c8ae401a6545c478780625c3d392e9595bbbf8666421236",
}
# Approved archive identity (O-240): the archive's own manifests are not trusted on their own.
ARCHIVE_PINS = {
    "PACKAGE.SHA256": "d71001f62f2b6252fdeeb62dd8cf418783e5322ca2f5d9ebf6b37df7a34ffd34",
    "SHA256SUMS": "dcc6110c30a26791642950a2291fc2fcd52c4f1ffa6793e169f2a1898a3926b5",
    "INVENTORY.csv": "63cfef5442dee296fce226ca982f9f091dda5df61534da258dec53f9a1cfa02c",
    "raw_candles_and_fetch_log.tar.gz": "d2054c516dd0d42da31ab41fbed5d250706aee80e75a4c442bc6677b7cd831be",
}
COIN_PINS = {
    "APT": "98b597ed60fe1bcd6a04cedb1fca31f2a337df3cc9e92bc70ae8b2610e70b8e9",
    "ARB": "9b500e3855e6cbb59f5f3189b643c64993af1ddcb57bc73dcd277f809cd9bbe2",
    "BNB": "3a8ff0874e3e5286112a81e295398162b26d3e168eb5f1c02057808c7b38e81c",
    "BONK": "3a41f39dccb18f99f013494de348ee21053db056c708db2aa51e83431f83ec92",
    "INJ": "f82b231908112390c0c9fb5f48c07ac5ee89bccba6b7f6b382024a52dc67c9e8",
    "JTO": "26acf294d563f002bf323c4ec4ad262eb1bdc9591776a9319e205e1f1db48bba",
    "MATIC": "4d2d9726e6552410e7972ef311a054987fe183477680e8d46e797b91a308fd31",
    "OP": "b93d1557244cd35e21f361531cc897d61b4d618a94089938185b1e871447ab1f",
    "PEPE": "7f622aa6976fe5cc71362d114180fe1a2992edf83a311fb08808209ee532cb0a",
    "PYTH": "c0ff4acf66aaf2cc1166c366f3f7911f764671b3cf570f34d3cf04dc8e40e818",
    "SUI": "c1d90ee49c7e83efc132fe642d39483d9b75bf3193c310fcc4f48e90d6f311e7",
    "WIF": "e22ee7a2b8b7e60126c53fd23933dc177638b7d568c37e8af260eb700008eca7",
}
OUT_PATH = HERE / "result.json"
COINS = ["APT", "ARB", "BNB", "BONK", "INJ", "JTO", "MATIC", "OP", "PEPE", "PYTH", "SUI", "WIF"]
ROWS = {"APT": 1454, "ARB": 1299, "BNB": 355, "BONK": 1033, "INJ": 1483, "JTO": 1040, "MATIC": 1679, "OP": 1594,
        "PEPE": 698, "PYTH": 599, "SUI": 1243, "WIF": 698}  # AMENDMENT_1 table
WANTED = ("eligible", "vol30", "ret28", "last_close", "target", "sim", "stats", "first_sunday")
CONSTS = ("D", "UTC", "sunday", "iso", "dnum")

def fail(msg): print("STOP:", msg); sys.exit(2)

def pins():
    got = {str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in PINS}
    if got != {str(p.relative_to(ROOT)): h for p, h in PINS.items()}: fail(f"pinned file hash mismatch {got}")
    return got

def load_e10():
    """Exec only imports, the needed constant assignments and function defs from ms_trend.py."""
    src = (ROOT / "docs/research/multisymbol_trend_20261015/ms_trend.py").read_text()
    keep = []
    for node in ast.parse(src).body:
        if isinstance(node, (ast.Import, ast.ImportFrom)) and not (isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("scripts.")):
            keep.append(node)
        elif isinstance(node, ast.Assign) and any(isinstance(t, ast.Tuple) and any(getattr(e, "id", None) in CONSTS for e in t.elts) or getattr(t, "id", None) in CONSTS for t in node.targets):
            keep.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name in WANTED:
            keep.append(node)
    sys.path.insert(0, str(ROOT))
    from scripts.research.corrected_research_math import rebalance
    ns = {"rebalance": rebalance, "__name__": "ms_trend_functions"}
    exec(compile(ast.Module(body=keep, type_ignores=[]), "ms_trend.py(functions)", "exec"), ns)
    missing = [n for n in WANTED + CONSTS if n not in ns]
    if missing: fail(f"extraction missing {missing}")
    return ns

def load_api(raw, D):  # identical to ms_trend.load_api, applied to bytes from the archive
    return {int(r[0]) // D: (float(r[3]), float(r[4])) for r in json.loads(raw) if float(r[3]) > 0 and float(r[4]) > 0}

def archive_files():
    got = {f: sha((ARCH / f).read_bytes()) for f in ARCHIVE_PINS}
    if got != ARCHIVE_PINS: fail(f"archive is not the approved archive: {got}")
    pkg = ARCH / "raw_candles_and_fetch_log.tar.gz"
    out = {}
    with tarfile.open(pkg, "r:gz") as tf:
        for c in COINS:
            raw = tf.extractfile(f"candles/{c}-USD.json").read()
            if sha(raw) != COIN_PINS[c]: fail(f"coin file is not the approved file: {c}")
            out[c] = raw
    return out, got["raw_candles_and_fetch_log.tar.gz"]

def data_report(raw, ns):
    D, iso = ns["D"], ns["iso"]; rep = {}
    inv = {r["file"]: r for r in csv.DictReader(open(ARCH / "INVENTORY.csv"))}
    for c in COINS:
        rows = json.loads(raw[c]); days = sorted(int(r[0]) // D for r in rows)
        gaps = sum(1 for a, b in zip(days, days[1:]) if b - a > 1)
        if len(rows) != ROWS[c]: fail(f"{c} rows {len(rows)} != amendment {ROWS[c]}")
        i = inv[f"{c}-USD.json"]
        rep[c] = {"rows": len(rows), "first_day": iso(days[0]), "last_day": iso(days[-1]), "internal_gaps": gaps,
                  "coinbase_status_at_fetch": i["coinbase_status_at_fetch"]}
    return rep

def simulator_check(ns):
    """Reproduce E10's stored per-symbol standalone rows (fee 0.50%) for all 10 core coins from E10's own data."""
    D, sunday, iso, dnum, first_sunday = ns["D"], ns["sunday"], ns["iso"], ns["dnum"], ns["first_sunday"]
    data = ROOT / "research/multisymbol_trend_20261015/data"
    sums = dict(reversed(l.split()) for l in (data / "SHA256SUMS").read_text().splitlines())
    for f, h in sums.items():
        if sha((data / f).read_bytes()) != h: fail(f"E10 data hash mismatch {f}")
    stored = json.load(open(ROOT / "docs/research/multisymbol_trend_20261015/ms_trend_result.json"))
    core = list(stored["standalone_fee0.50"])
    px = {s: load_api((data / f"{s}-USD.json").read_bytes(), D) for s in core}
    end_day = min(max(px[s]) for s in core)
    per = {"D": (first_sunday(dnum("2019-01-01")), dnum("2023-12-31")), "H": (first_sunday(dnum("2024-01-01")), end_day)}
    bad = []
    for s in core:
        for p, (lo, hi) in per.items():
            start = lo
            while start <= hi and not (sunday(start) and ns["eligible"](px, s, start)): start += 1
            ref = stored["standalone_fee0.50"][s][p]
            if start > hi:
                if ref is not None: bad.append((s, p, "start"))
                continue
            cs, tos, fz = ns["sim"]("trend", px, [s], start, hi, 0.005, 0.001)
            ch, _, _ = ns["sim"]("hold", px, [s], start, hi, 0.005, 0.001)
            mine = {"start": iso(start), "trend": {**ns["stats"](cs, tos), "days_with_frozen_holding": fz}, "hold": ns["stats"](ch)}
            if mine != ref: bad.append((s, p))
    if bad: fail(f"simulator check FAILED for {bad}")
    return f"reproduced all {len(core) * 2} stored E10 standalone rows (10 coins x D, H; fee 0.50%) exactly"

def classify(row):
    Dd, H = row["D"], row["H"]
    if Dd is None or Dd["trend"]["days"] < 365 or H is None: return "INCONCLUSIVE"
    if all(row[p]["trend"]["sharpe"] >= row[p]["hold"]["sharpe"] and row[p]["trend"]["max_drawdown_pct"] < row[p]["hold"]["max_drawdown_pct"] for p in ("D", "H")):
        return "CANDIDATE"
    if all(row[p]["trend"]["sharpe"] < row[p]["hold"]["sharpe"] for p in ("D", "H")): return "REJECTED_UNDER_TESTED_CONDITIONS"
    return "INCONCLUSIVE"

def claim_output(path):
    """O-241: create the result file exclusively before any 12-coin computation, so an unwritable or existing
    output stops the run before results exist."""
    try:
        return os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644), "w")
    except OSError as exc:
        fail(f"cannot create {path} exclusively ({exc}); nothing computed")

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in ("check", "run"): fail("usage: check | run")
    got = pins(); ns = load_e10()
    raw, pkg_sha = archive_files()
    report = data_report(raw, ns)
    check = simulator_check(ns)
    if mode == "check":
        print(json.dumps({"pins": got, "archive_package_sha256": pkg_sha, "data_report": report, "simulator_check": check}, indent=1))
        return
    fh = claim_output(OUT_PATH)
    try:
        out = compute(ns, raw, got, pkg_sha, report, check)
    except BaseException as exc:
        json.dump({"status": "FAILED_DURING_RUN", "error": repr(exc), "pins": got}, fh, indent=1)
        fh.flush(); os.fsync(fh.fileno()); fh.close()
        raise
    json.dump(out, fh, indent=1); fh.flush(); os.fsync(fh.fileno()); fh.close()
    print(json.dumps(out["classification"], indent=1))

def compute(ns, raw, got, pkg_sha, report, check):
    D, sunday, iso, dnum, first_sunday = ns["D"], ns["sunday"], ns["iso"], ns["dnum"], ns["first_sunday"]
    px = {c: load_api(raw[c], D) for c in COINS}
    d_end, h_end = dnum("2023-12-31"), dnum("2026-10-11")
    matic_end = dnum("2025-10-14")
    while not sunday(matic_end): matic_end -= 1  # last full trading week before delisting
    res = {}
    for fee in (0.005, 0.009):
        tab = {}
        for c in COINS:
            hi_h = min(h_end, matic_end) if c == "MATIC" else h_end
            row = {}
            for p, (lo, hi) in {"D": (first_sunday(dnum("2019-01-01")), d_end), "H": (first_sunday(dnum("2024-01-01")), hi_h)}.items():
                start = max(lo, min(px[c]))
                while start <= hi and not (sunday(start) and ns["eligible"](px, c, start)): start += 1
                if start > hi: row[p] = None; continue
                cs, tos, fz = ns["sim"]("trend", px, [c], start, hi, fee, 0.001)
                ch, _, _ = ns["sim"]("hold", px, [c], start, hi, fee, 0.001)
                row[p] = {"start": iso(start), "end": iso(hi), "trend": {**ns["stats"](cs, tos), "days_with_frozen_holding": fz}, "hold": ns["stats"](ch)}
            row["classification"] = classify(row)
            tab[c] = row
        res[str(fee)] = tab
    out = {"artifact_type": "research_only_frozen_12coin_trend_test", "pins": got, "runner_sha256": sha(Path(__file__).read_bytes()),
           "amendment_sha256": sha((HERE / "AMENDMENT_1_DATA_SOURCE.md").read_bytes()), "archive_package_sha256": pkg_sha,
           "data_report": report, "simulator_check": check, "slippage": 0.001,
           "classification_source": "fee 0.50% (primary); fee 0.90% reported as sensitivity only", "results": res,
           "classification": {c: res["0.005"][c]["classification"] for c in COINS}}
    return out

if __name__ == "__main__":
    main()
