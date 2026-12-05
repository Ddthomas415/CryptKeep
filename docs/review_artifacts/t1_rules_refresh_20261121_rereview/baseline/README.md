# T1 independent review handoff

Bot relation: BOT_RULES; runtime configuration not checked. Offline only.
Base a167d88c6. Self-checked, READY_FOR_INDEPENDENT_REVIEW; not commissioned.
Use this worktree, not the unchanged branch tip. Verify with
`shasum -a 256 -c SOURCE_SHA256SUMS` from this directory. Before/after contain
production and test files; the new runner and tests have no earlier file.

| Failure in T1 card | What was tested; limit |
| --- | --- |
| Transport outage | CLI/sizer expiry and recovery; two consecutive failures preserve cache bytes and age; watcher flags and clears on next success. Base draft failures include five **unrelated** tests picked by module-name matching, not seven T1 defects. |
| Disabled product | Original T1 inactive-product regression and paper restricted-mode tests; a returned inactive record must not be treated as transport loss. |
| Missed cycle | Synthetic last-success age over four hours; status-only group transfer tested through atomic replacement. Actual boot, timer, directory traversal, ACLs and receiving service identity not verified. |
| Overlap | Held release lock refuses catalog acquisition; inode retained. Not a live systemd concurrency test. |
| Wrong account | Existing CLI scope, alias and link refusals; nine temporary accounts. Existing already-passing guard, no fail-before claim. |
| Future timestamp | Existing sizer future/stale rejection; not changed to make this pass. |
| Group B rotation | Not implemented in Group A service: card explicitly excludes Group B symbol writer. Existing CLI batched scope test is not rotation proof. |

Status boundary: provision **only if separately authorized**. Each status directory must belong
to the writer and a dedicated release-specific group, group-readable/traversable but not writable.
Prefer 2750 on Linux; if files inherit a different GID, publication refuses before replacing the
old status. No DB or sidecar may be readable by the status group. Directory owners/ACLs, release
lock file, traversal and distinct service identities require independent evidence before operation.
The source never creates groups or changes memberships. Missing status is unknown, not healthy.

Receipts distinguish the original 357-case baseline from the expanded 450-pass/1-skip selection;
the latter is not the repository's full suite. The explicit skip is the disposable Linux two-UID
test: two replacements, reads by a different UID, status overwrite denied, database read denied.
Do not run that privilege-scoped fixture on the Mac or production host. No scheduler or network used.

What do I know that could change the owner's decision that I have not yet said?
No independent reviewer has accepted this source or verified actual Linux permission behavior.
