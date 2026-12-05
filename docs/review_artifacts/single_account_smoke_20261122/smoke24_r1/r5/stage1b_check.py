#!/usr/bin/env python3
"""Read-only gates for the smoke24 Stage 1 variant (24 h assignment item 6, owner D4 option B).

  stage1b_check.py preflight          before any write: smoke24 record; drill state already root:root 0700; the smoke
                                      root holds only the drill's release and state (and the A1 health tree, if any);
                                      this release's paths are absent; the reused accounts equal the drill's Stage 1
                                      receipts, locked, nologin, no home, single group; the new names are absent
  stage1b_check.py identities LEDGER  after creation: the new reader group and the health account equal their receipts
                                      in LEDGER (R4 NSS/identity gate); the health account is locked, nologin, no home,
                                      in exactly its own group and the reader group, the reader group's only member;
                                      the reused accounts are unchanged
Root only on the host. Any failure stops (exit 3) before or without writing."""
import importlib.util
import sys
from pathlib import Path


def sibling(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


params = sibling("release_params")
guard = sibling("r2_guard")
drill = sibling("retained_stage1")
require = guard.require


def preflight():
    require(params.KIND == "smoke24" and drill.REL != params.REL, "Stage 1 variant needs a smoke24 record for a new release")
    drill.drill_tree_protected(guard)
    root = params.ROOT
    require({p.name for p in root.iterdir()} <= {"releases", "state", "smoke-health"}, "unexpected objects in the smoke root")
    for sub in ("releases", "state"):
        guard.safe_parent(root / sub / params.REL)
        require({p.name for p in (root / sub).iterdir()} == {drill.REL}, f"{sub}: only the drill's entry may exist")
    for p in (root / "releases" / params.REL, root / "state" / params.REL):
        require(guard.read_optional(p) is None, f"exists: {p}")
    rows = drill.reused_identities(guard, params.REUSED_USERS)
    present = {(db, row[0]) for db, row in guard.ids()}
    require(not present & {(db, n) for db in ("passwd", "group") for n in (params.READER_GROUP, params.HEALTH)},
            "the new reader group or health account already exists")
    for key, row in sorted(rows.items()):
        print(f"reuse {key[0]} {row}")


def identities(ledger):
    guard.verify_created_identities(ledger)
    reused = drill.reused_identities(guard, params.REUSED_USERS)
    rows = {(db, row[0]): row for db, row in guard.ids()}
    h, rs = rows["passwd", params.HEALTH], rows["group", params.READER_GROUP]
    hg = rows["group", params.HEALTH]
    status = guard.command("/usr/bin/passwd", "-S", params.HEALTH).split()
    require(h[3] == hg[2] and h[5] == "/nonexistent" and h[6] in ("/usr/sbin/nologin", "/sbin/nologin") and
            len(status) >= 2 and status[1] in ("L", "LK"), "health account not locked, nologin, without home")
    require(sorted(guard.command("/usr/bin/id", "-G", params.HEALTH).split()) == sorted([hg[2], rs[2]]),
            "health account groups are not exactly its own and the reader group")
    require(rs[3] == params.HEALTH and hg[3] == "", "reader group must have exactly the health account as member")
    require(all(rows["group", n][3] == "" for n in params.REUSED_USERS), "reused groups gained members")
    print(f"created: {':'.join(h)} | {':'.join(hg)} | {':'.join(rs)}; reused unchanged: {len(reused)} rows")


if __name__ == "__main__":
    try:
        if sys.argv[1:] == ["preflight"]:
            preflight()
        elif len(sys.argv) == 3 and sys.argv[1] == "identities":
            identities(Path(sys.argv[2]))
        else:
            print(__doc__, file=sys.stderr); sys.exit(2)
    except (OSError, ValueError, KeyError) as e:
        print(f"STOP: {e}", file=sys.stderr); sys.exit(3)
