# Claude receipt: T2 `test_distinct_inbox_principals` (narrow Linux probe only)

Result: **PASS** (1 passed, 0 failed, 0 skipped, rc 0). Run 2026-11-21T10:13:48Z to 10:13:49Z (UTC), Claude (Cowork), disposable cloud Linux workspace.
Not a final T2 review and not a T1 rerun.

## Prior receipt check
None found: no file under `docs/` other than this packet contained either source hash or the test name, and the work log had no entry for it (checked 2026-11-21T10:11:14Z).

## Sources
- Packet `SHA256SUMS` 4/4 OK (on the Mac and again after transfer):
  `group_a_stop_inbox.py` 8e7175f6f1867c6d8fa8078e23e0a7bd860def303851f93c3127c8165c387284;
  `test_t2_stop_linux_and_roster.py` 36ccc39d1afe4df162266b9e0e6dae2db796c52ba936920c48361624cdd9d781;
  `combined_renderer_diagnostic.py` e149bf8d898e124ced93ed44703b79eee6646b1a0f82e99b538d4bf7f75fb4; `t2-combined-stop.xml` 0743442c43722d825ef16b2a54f5002d86bb06a8114cbe661ee9bfc250b0710d (neither used in this run).
- Base tree: an exact a167d88c6 tree. Every one of the 14,634 blobs and file modes was checked against `git ls-tree -r a167d88c6` (listing sha256 aaca2621e84cc437a027c9428ece91025a0f26a9fd4fdb4eec93390faca03e4b). The only files present beyond the commit are the two overlaid packet files, both new at the base. Two files in an older local tree differed from the commit; they were replaced with `git show a167d88c6:<path>` blobs before the run.

## Command and environment
`CBP_ISOLATED_UID_FIXTURE=1 python -B -m pytest -q -rA -p no:cacheprovider --junitxml=... tests/test_t2_stop_linux_and_roster.py::test_distinct_inbox_principals`
(the directed command plus receipt flags only). uid 0; Linux 6.18.44; Python 3.12.3; pytest 9.2.0 (venv from `requirements-pinned.txt` + pytest, built
for the T1 review; nothing installed for this run). No network use, host mounts, Docker, services or credentials. Receipt files:
`t2_distinct_inbox_principals.xml` (sha256 317c3f6182f38cea3af9b108f73f91c9420220646975eb9a3c76e1232505441b),
`t2_distinct_inbox_principals_stdout.txt` (sha256 8039ccb21166ccbaa56f7ab4e0cb3667f6e897094d8b8adb56748d3af023ce27).

## What the pass shows (SHOWN, kernel-enforced, three real UIDs 60041/60042/60043 in forked children)
- Writer (owner of the 0640 slot) can `mark()` the slot, and cannot open the watcher's 0700 cursor directory.
- Watcher (supplementary group 60044 only) can `read()` the token; `mark()` raises PermissionError (no write on 0640); unlinking the
  slot raises PermissionError (root-owned 0755 inbox); `acknowledge()` then `acknowledged()` in its own cursor dir round-trips the token.
- Another UID with no group cannot `read()` the slot (PermissionError).

## Limitations (not tested here)
- `release_inbox()` is not called: the production path `/var/lib/cryptkeep/stop-inbox/<release>`, its root-owned and not group/other-writable
  checks, and `render_group_a_policy` validation of the release name are outside this test.
- Fixture paths under pytest's tmp dir, synthetic UIDs/GIDs, no ACLs, no real service identities, no systemd units, no Slack delivery.
- No fail-before evidence: both files are new, so the pass does not show the test would fail on a wrong permission layout.
- The slot's 32-byte size, nlink and flock checks pass on the fixture; the concurrent writer/reader lock behaviour is not exercised.
- `combined_renderer_diagnostic.py` and `t2-combined-stop.xml` were hash-checked only, not run or reviewed.
