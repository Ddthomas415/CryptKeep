# Item 6 (D4 option B), part 1: protecting the historical drill state (offline, self-checked)

Claude, 2026-11-30. Implements the drill-state protection in item 6 of `../../ASSIGNMENT_24H_PROPOSAL_20261129.md`.
Owner, 2026-11-29: mode 0700 alone is not enough while the reused paper account owns the directory.

`protect_drill_state.py` (root) uses the drill's pinned run record (`../run_record_sm261129d01.json`; state directory
`/srv/cryptkeep-smoke/state/sm261129d01`). It has two steps:
- **`plan`** (read-only) writes `before.json`. This is a complete metadata manifest: path, type, uid, gid, mode, size,
  mtime in nanoseconds, the SHA-256 of every regular file, and symlink targets. Symlinks are not followed, and the
  tree must sit on one filesystem.
- **`apply`** works as follows:
  - it re-scans the tree and refuses if anything differs from the plan;
  - it opens the top directory itself (refusing if it was replaced) and changes only that directory to root:root 0700;
  - it re-scans, and the tree must be identical apart from the top directory's owner, group and mode;
  - it writes `after.json` and `verdict.json`.

  Contents, and the ownership and modes of everything below the top, are not changed.

**Refusals.** Both steps refuse:
- a record that does not match its pin;
- an evidence folder that is not root-only, or that sits inside the protected tree;
- an existing plan or verdict, which is never overwritten;
- while any of the release's six units is not inactive or failed.

Rehearsal mode is refused on a host running systemd.

**Proof:** `test_protect_drill_state.sh`, 14/14, as root in a disposable container on Python 3.11.18, 3.12.3 and
3.13.18. It shows:
- the plan is read-only;
- a tree changed after its plan is refused, and nothing changes;
- after apply, the top directory is root:root 0700;
- every entry below is byte-, owner-, mode-, size- and mtime-identical;
- the reused paper account could traverse the tree before and cannot after;
- the evidence files are root 0600;
- a second apply is refused.

**Rest of item 6:** the Stage 1 variant, reuse gate and new identities are in `../r5/` (see its README).

**On the host.** The operational order is drill-state protection first, then Stage 1 (B). The real run needs the
owner's host authorization after the drill.
