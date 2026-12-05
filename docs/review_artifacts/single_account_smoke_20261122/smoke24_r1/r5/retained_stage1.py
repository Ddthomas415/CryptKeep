"""Read-only reconciliation against the successful, pre-Stage-2 ledger prefix."""
import hashlib
import os
from pathlib import Path
import sqlite3
import stat
from contextlib import closing


REL = "sm261129d01"
ROOT = Path("/srv/cryptkeep-smoke")
OLD_LEDGER = Path(f"/root/cbp-drill-{REL}-ledger.tsv")
OLD_RECEIPT = Path(f"/root/cbp-drill-{REL}-receipt.log")
RECOVERY_LEDGER = Path(f"/root/cbp-drill-{REL}-recovery-r1-ledger.tsv")
STAGE1_HASH = "3921a435cad850842f25708cf0f379d9df4073a3f8a5cdacb0b45ef3f806f49a"
MARK = b"\tnote\tSTAGE1_DONE\t-\n"
FILE_LIMIT = 16 * 1024 * 1024
# The drill's stop rule (R4 bytes). It stays installed until its removal is separately authorized (owner, 2026-11-29),
# so a later release's Stage 1 inventory accepts exactly this file, and nothing else, naming the reused stop account.
DRILL_RULE = f"/etc/polkit-1/rules.d/49-cbp-smoke-{REL}-stop.rules"
DRILL_RULE_SHA = "8bcfbbee6458ab6732cde3a705c4ff65611cc6dc3007ce551de74a7b5495c42a"


def private_bytes(path, guard):
    guard.safe_parent(path)
    before = path.lstat()
    guard.require(stat.S_ISREG(before.st_mode), "non-regular retained receipt")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        info = os.fstat(stream.fileno())
        guard.require(os.path.samestat(before, info) and info.st_uid == info.st_gid == 0 and
                      info.st_mode == stat.S_IFREG | 0o600 and info.st_nlink == 1 and
                      info.st_size <= FILE_LIMIT, "unsafe retained receipt")
        data = stream.read(FILE_LIMIT + 1)
        guard.require(len(data) == info.st_size and os.fstat(stream.fileno()).st_ctime_ns == info.st_ctime_ns
                      and os.path.samestat(info, path.lstat()), "retained receipt changed while reading")
    return data


def proven_stage1(guard):
    raw = private_bytes(OLD_LEDGER, guard)
    guard.require(raw.endswith(b"\n") and raw.count(MARK) == 1 and
                  b"\tnote\tARMED\t" not in raw and b"\tnote\tSTAGE2_DONE\t" not in raw,
                  "unexpected original ledger history")
    prefix = raw[:raw.index(MARK) + len(MARK)]
    guard.require(hashlib.sha256(prefix).hexdigest() == STAGE1_HASH, "original Stage 1 prefix digest")
    line = f"STAGE1 COMPLETE; ledger {OLD_LEDGER} sha256 {STAGE1_HASH} ".encode()
    guard.require(private_bytes(OLD_RECEIPT, guard).count(line) == 1, "original Stage 1 receipt missing")
    rows, intents, receipts = guard.paired(OLD_LEDGER, contents=prefix)
    guard.require(rows[-1][1:] == ["note", "STAGE1_DONE", "-"] and set(intents) == set(receipts),
                  "original Stage 1 receipt pairing")
    return prefix, intents, receipts


def check_flat(seed, guard):
    # Exact layout must already have excluded WAL and journal sidecars.
    with closing(sqlite3.connect(seed.as_uri() + "?mode=ro&immutable=1", uri=True)) as conn:
        rows = conn.execute("SELECT venue, symbol, base, quote, qty, status FROM position_state").fetchmany(2)
    guard.require(rows == [("coinbase", "BTC/USD", "BTC", "USD", 0.0, "flat")],
                  "retained position is not the one flat paper account")


def retained(guard, restored_release=False):
    prefix, original_ops, original_receipts = proven_stage1(guard)
    state_parent = ROOT / "state"
    state = state_parent / REL
    release_parent = ROOT / "releases"
    guard.safe_parent(state)
    expected_roots = {state_parent, release_parent} if restored_release else {state_parent}
    guard.require(set(ROOT.iterdir()) == expected_roots and set(state_parent.iterdir()) == {state},
                  "unexpected objects beside retained state")
    if restored_release:
        guard.safe_parent(release_parent / REL)
        guard.require(set(release_parent.iterdir()) == {release_parent / REL}, "unexpected release sibling")
    account_keys = {(kind, n) for kind, names in (("user", guard.NAMES[:2]), ("group", guard.NAMES))
                    for n in names}
    observed = {("user" if db == "passwd" else "group", row[0]): ":".join(row) for db, row in guard.ids()}
    guard.require(set(observed) == account_keys and
                  all(row == original_receipts.get(key) for key, row in observed.items()),
                  "retained identity mismatch")
    for n in guard.NAMES[:2]:
        gid = observed["group", n].split(":")[2]
        status = guard.command("/usr/bin/passwd", "-S", n).split()
        guard.require(len(status) >= 2 and status[0] == n and status[1] in ("L", "LK") and
                      observed["user", n].split(":")[3] == gid and
                      guard.command("/usr/bin/id", "-G", n).split() == [gid],
                      "retained account lock or group mismatch")
    guard.idle(OLD_LEDGER, contents=prefix)
    keep = set(account_keys)
    found = set()
    for key, operation in original_ops.items():
        if key[0] != "path":
            continue
        p = Path(key[1])
        if p in (ROOT, state_parent, state) or state in p.parents:
            guard.require(operation in ("mkdir", "file", "seed") and
                          guard.fingerprint(p) == original_receipts[key], f"retained path changed: {p}")
            keep.add(key)
            if p != state and state in p.parents:
                found.add(p)
    guard.require({ROOT, state_parent, state} <= {Path(p) for k, p in keep if k == "path"} and
                  found == set(guard.walk(state)), "retained state layout differs")
    seed = state / "breakout-default-btc/data/position_state.sqlite"
    guard.require(original_ops.get(("path", str(seed))) == "seed" and seed in found,
                  "missing original flat seed receipt")
    check_flat(seed, guard)
    guard.require(guard.fingerprint(seed) == original_receipts["path", str(seed)], "retained seed drift")
    return ({k: original_ops[k] for k in keep}, {k: original_receipts[k] for k in keep})


def reused_identities(guard, users):
    """D4 option B: the drill's accounts may be reused only if each passwd and group row is byte-equal to the drill's
    Stage 1 receipt, the password is locked, the shell is nologin, the home is /nonexistent and the account has exactly
    one group, its primary group. No usermod repair: any difference stops. Returns the verified rows."""
    _, _, receipts = proven_stage1(guard)
    observed = {("user" if db == "passwd" else "group", row[0]): ":".join(row) for db, row in guard.ids()}
    for n in users:
        user, group = observed.get(("user", n)), observed.get(("group", n))
        guard.require(user is not None and user == receipts.get(("user", n)) and
                      group is not None and group == receipts.get(("group", n)),
                      f"reused identity differs from the drill Stage 1 receipt: {n}")
        fields, gid = user.split(":"), group.split(":")[2]
        status = guard.command("/usr/bin/passwd", "-S", n).split()
        guard.require(fields[3] == gid and fields[5] == "/nonexistent" and fields[6] in ("/usr/sbin/nologin", "/sbin/nologin")
                      and len(status) >= 2 and status[0] == n and status[1] in ("L", "LK")
                      and guard.command("/usr/bin/id", "-G", n).split() == [gid],
                      f"reused account not locked, nologin, without home and single-group: {n}")
    return {k: v for k, v in observed.items() if k[1] in users}


def drill_tree_protected(guard):
    """D4 option B order: the drill state is root:root 0700 before any later release's Stage 1, and the smoke root
    holds only the drill's release and state (plus the A1 health tree, if any)."""
    state = ROOT / "state" / REL
    guard.safe_parent(state)
    info = state.lstat()
    guard.require(stat.S_ISDIR(info.st_mode) and (info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) == (0, 0, 0o700),
                  "drill state is not root:root 0700; run the drill-state protection first")
    return state
