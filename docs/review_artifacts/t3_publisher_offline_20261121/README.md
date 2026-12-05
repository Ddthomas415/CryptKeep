# T3: independent source review request

Bot relation: BOT_RULES (paper publisher only); runtime configuration not checked.

Decision: is this isolated publisher patch suitable for later integration? Compare t3.patch to base a167d88c65c4c56e018afbf462a68771d940b815, against docs/checkpoints/task_cards_t1_t4_20261116.md and the Stream B regression map. No merges, external collection, account access, service operation or commissioning. The isolated branch does not contain T1 or T2. Do not use the new drop-in as a replacement for their changes.

## Scope and evidence

- Public quotes: foreground publisher loops reuse one public client per venue, with a 1,500 ms request timeout; close on session exit, discard client after transport failure. One batch call when supported; unsupported batch or missing rows use single-symbol requests. A batch failure does not trigger a burst of retries. Standalone fetches close their own clients. Sample mode and reader freshness rules are unchanged.
- Freshness: tick time is local request start, not exchange event time or completion. The minimum accepted tick time dates the snapshot. The existing five-second reader rejects stale snapshots. A per-request HTTP timeout is not a deadline for a whole poll or proof of exchange responsiveness.
- Logging and storage faults: the quiet Group A success path avoids per-tick output. Publisher and watcher have rate-limit directives in rendered unit text. A successful snapshot resets the consecutive write-error count; the fifth consecutive OSError returns 1 for the supervisor. Tests do not start systemd or measure its logs.
- Watcher exception: no cursor retry change. The supervisor currently treats worker failure, cursor capacity, and cursor unavailability as restart conditions, while cursor-open errors can also occur before cadence starts. Catching all of those as transient I/O in one small handler would change unrelated failure policy. Existing behavior retained; not represented as implemented.

## Author failure matrix

| Row | What the evidence supports |
|---|---|
| One slow fallback or all batch quotes slow | test_delayed_response_not_fresh (two cases): six synthetic seconds elapse, configured timeout is 1500, stale snapshot yields no usable quotes. Baseline fails these exact tests on the absent session API, not on a demonstrated stale trade. The separate timeout draft failed on the missing timeout on base. |
| Exchange constructor fails | Constructor/429 fixture: first poll empty; later polls rebuild, recover, and close. Base lacks the session API. |
| Rate limit | Same fixture: simulated failed batch produces no quotes or single-symbol request fan-out; a later poll succeeds. No real 429 or venue retry policy measured. |
| Snapshot path unwritable | Four permission failures, success, five failures: exit 1 on call ten. Base exited on call one. BA-57 draft also passes. No production filesystem modified. |
| Quiet success and service log limits | Original quiet draft failed on stdout and now passes; exact unit-policy test covers only publisher/watcher rate directives. See logging fixture and receipt for local process output, not journald volume. |
| Partial batch / bad ticker | Successful missing-row and unsupported-batch fallback covered. A newly found malformed first-row timestamp originally discarded both subsequent valid rows (row-isolation-before.xml); the exact regression passes on the submitted patch. |

Verification: focused.xml contains all six registered regression modules, exchange factory resolution, tests/test_t3_publisher_failures.py and the three named independent drafts (152 passed). base-new-fixtures.xml captures the actual baseline failures. This is not a full-suite result. log_window.py uses 300 two-second slots and an identical three-market fake exchange before and after. Its measured candidate was loaded before the final malformed-row-only edit; valid fixture inputs never exercise that branch.

What do I know that could change the owner's decision that I have not yet said? An unavailable batch now skips that poll rather than issuing three more requests after a rate limit. A stale or missing paper decision remains missing; this patch cannot guarantee continuous coverage or improve strategy returns by itself.
