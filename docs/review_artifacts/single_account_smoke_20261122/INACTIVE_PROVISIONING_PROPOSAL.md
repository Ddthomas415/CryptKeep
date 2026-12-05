# Single-account smoke: inactive host preparation proposal

Decision: review one bounded administrator session, not a launcher or deployment approval.
SHOWN: see the Nov 26 12:58 UTC preflight in the work log: neither name resolved and local
polkit rules were unreadable. This is not evidence that no directory account or grant exists.
Bind to release sm261126a7d9, manifest ec9fbd6b06458afda1a670869f17b32f8f604baa3fda80130b42d7f2f18720b3
plus accepted identity delta 418efdbeec70facd1897f8a41d1a24e9235126336338b87e10c51fc105bced67.
Use their frozen bytes, UTC window, paths and proposed ownership; do not regenerate a date.

## Transaction and stop rule
Proposed limit: one named administrator, one connection, 30 minutes including a final
10 minutes reserved for rollback; no retries. Before any write, record host identity,
UTC, baseline owners/modes/ACLs, UID/GID mappings, unit files/drop-ins, loaded units,
jobs, effective rule order and ownership in both smoke and full-group namespaces.
Inspect account source health, group memberships, sudo/polkit and any alternative manager
access locally; log only sanitized outcomes. Reject ambiguous policy, symlinks, aliases,
inherited writable ancestors, unmanaged collisions, active jobs or incomplete baseline.
No editing a pre-existing object to make it fit. Check adequate space and time. Require
the exact application/venv, paper-only profile, rules/cache and isolated state layout to
be independently accounted for by a reviewed staging manifest. If absent, stop BEFORE
creating accounts: report missing artifacts; no download, profile generation, data copy,
deployment, R10, scheduling, order path or automatic fallback as part of this proposal.
Allow pre-staged release paths only with separate recorded provenance and exclusive
ownership; never adopt an unexplained pre-existing tree as a fresh release.

## Identities and storage
Only if directory lookup is healthy and authoritative checks confirm absence, propose
local system users cbp-ga-paper and cbp-smoke-stop, distinct nonzero UIDs, separate private
groups, locked passwords, nologin shells, no home creation, keys, privileged supplementary
groups or delegated sudo. Record allocated IDs, never assume fixed numbers. Reuse an identity
only with verified original purpose, exact privileges and explicit approval; otherwise stop.
Cutoff needs no access to application secrets or writable paper data. No broad group grant.

Under /srv/cryptkeep/releases/sm261126a7d9 keep code, interpreter and dependencies admin-owned
and non-writable by both identities. Under /srv/cryptkeep/state/sm261126a7d9 restrict writes
to the reviewed single-account working paths: breakout-default-btc mutable paper ledger/data
and runtime outputs, support/publisher/runtime/{snapshots,locks}, and support/rules_refresh.flock.
Use the reviewed status-directory group/mode contract for runtime/status (do not replace it
with blanket ownership); consumer snapshot bind remains read-only. Protect runtime/config/user.yaml
AND its path components against rename/replacement by the service identity. Inspect effective
traversal, write and replacement rights, not just leaf modes. If write needs conflict with these
boundaries or a required path/mode is unspecified, stop; no recursive chown or chmod.

## Policy and inactive verification
Stage a root-owned, non-service-writable local rule only after exact rule text, location,
platform-supported action/detail fields and administrator rollback are reviewed. Design:
allow only subject cbp-smoke-stop, action org.freedesktop.systemd1.manage-units, verb stop,
and exact literal unit from the six base operands in the accepted ExecStart. No wildcard,
prefix matching, keep-auth cache, start/restart, unit-file management, daemon-reload or
cutoff timer/action rights. A nonmatch must not acquire authority through another rule.
Do not delegate the operator's separate emergency authority to either service identity.

Use actual UID-bound subjects and noninteractive policy queries (no service commands).
Require all six allowed stops, denied start/restart for all six, denied stops of both cutoff
units and an unrelated unit, denied missing/unknown detail, and denied paper-user stops
of the six. Inspect effective grants separately for broader authority. A simulated rule
match is not an effective authorization check; policy queries are not actual stop proof.
If local policy or authoritative details cannot be verified, leave inactive and roll back
owned writes. No policy snippet from this design may be installed unreviewed.

Install only exact reviewed 14 paths (eight definitions, six drop-ins) and six owned
drop-in directories, without enabling or starting. Verify resulting digests, root:root
0644 files/0755 directories, no additional overrides, effective identities and ExecStart.
If separately authorized, reload the manager only after confirming no conflicting pending
work; verify all eight inactive, neither timer armed, no queued jobs, unrelated baseline
unchanged. Record per-operation timestamps and before/after receipts. An inactive pass
is not launch readiness.

## Failure, supervision and handoff
On partial write or lost connection do not assume rollback. Preserve receipts; reconcile
identity and hashes before acting. Stop further writes on drift, unexpected activation or
deadline loss; escalate to the owner. On verified inactivity revoke only this attempt's
unchanged grant, remove only unchanged owned unit files and empty owned directories,
reload if authorized and compare baseline. Remove newly created private identities/groups
only after proving no processes, grants, data/files or other references remain to their IDs;
otherwise retain locked and report. Never purge state or journals; preserve failed results.
No timer stamp should exist for inactive installation; unexpected stamp means investigate,
not clean. No destructive rollback of unowned or altered resources.

Any later active drill and paper run require separate authority. No unattended operation:
name primary and backup, test contact, acknowledge handovers, check every five minutes;
if coverage is lost, stop early. Assign a person specifically at Dec 2 11:58 UTC to capture
cutoff timer/action results and journals separately from six-unit R1 checks; outer limit
12:00 UTC. Follow R1's two quiescence observations five seconds apart, empty cgroups
and failure preservation. No active drill may consume or silently reset this run's window.
If an armed timer leaves persistent state, preserve evidence before separately authorized
cleanup. No launch without proven host behavior, coverage and an unexpired window.

What do I know that could change the owner's decision that I have not yet said?
The unit manifest is not a release or state staging manifest. If those artifacts are missing,
creating users and granting stop privileges first would add host changes without making the
simulation runnable.
