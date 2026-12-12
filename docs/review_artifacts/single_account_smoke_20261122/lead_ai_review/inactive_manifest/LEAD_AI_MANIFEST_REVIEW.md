# Inactive smoke installation manifest: independent review (Claude, Stream B)

**Verdict: PASS for `inactive_manifest_20261126.json` sha256 ec9fbd6b06458afda1a670869f17b32f8f604baa3fda80130b42d7f2f18720b3.**
All 14 files reproduce byte for byte from 109177b0d + smoke.patch + cutoff.patch. This covers the assembled bytes and the proposal text only.
It is not host acceptance, install or activation approval. Earlier findings C1 and C2 remain owner decisions (below).
Review 2026-11-26T12:47Z to 12:50Z UTC, disposable cloud Linux workspace, one offline pass. No host, network collection, services or changes to reviewed files.

## Inputs (SHOWN)
- Manifest, smoke.patch f4ef67d5…8023, cutoff.patch 2b871457…2f2f, CUTOFF_REVIEW.md 7dfb70e9…7ebb and SMOKE_STOP_AND_SUPERVISION_R1.md
  89a16291…4e98: hashes on the Mac and after transfer match, and the patch hashes match my earlier independent reviews.
- Base: 109177b0d4f2… exists locally (parent a167d88c6). `git diff --raw` lists 51 changed files. A fresh tree was built from the
  a167d88c6 listing (14,634 blobs sha1-checked), plus the 47 changed code files, each matching its 109177b0d blob id. The 4 changed docs
  (stop-inbox doc, integration review and patch, work log) were not copied; none is imported by the renderer. The session cannot export to
  the workspace with `git archive`, so the tree was rebuilt by blob id instead.
- Patches applied in smoke, then cutoff order, cleanly (dry run first). Tests on this tree: 13 passed, 1 opt-in root skip (`mrev_tests.xml`).

## Checks (`manifest_check.py` → `manifest_check_output.txt`, 16/16 PASS)
| Check | Result |
|---|---|
| Path set: renderer output for release `sm261126a7d9`, user `cbp-ga-paper`, anchor `earliest_start_utc` vs manifest | PASS, 14 = 14, none extra or missing |
| Bytes: every manifest `utf8` body vs rendered bytes | PASS, all 14 identical |
| Stored sha256 vs stored bytes and vs rendered bytes | PASS both |
| Stop operands | PASS: `systemctl --system --no-ask-password stop --` + exactly the six base units |
| Timer | PASS: `OnCalendar=2026-12-02 11:58:00 UTC` = cutoff_utc = earliest start 2026-12-01T12:00Z + 23 h 58 min; outer limit = start + 24 h |
| Identity | PASS: every rendered `User=` is `cbp-ga-paper`, equal to `service_user_candidate` |
| Arming | PASS: `80-cutoff.conf` on exactly the six; six `.d` directories, matching `dropin_directories` |
| Owner/mode | root:root 0644 for all 14 files, 0755 for the six directories. This is proposed metadata in the manifest, not renderer output; there is nothing to reproduce |

Negative controls (`negative_controls_output.txt`): one changed byte, one extra path and a changed cutoff time each fail the matching
checks, so the comparison detects drift. `systemd-analyze verify` (systemd 255, `SYSTEMD_UNIT_PATH` set to the 14 files) exits 0
with no messages; adding a drop-in that names a missing unit makes it fail, so drop-ins are read.

## Prerequisites and rollback (proposal text, compared with R1 and CUTOFF_REVIEW.md)
- Conditions require a fresh release and state root, a collision/alias/symlink/queued-job/override check, the exact user plus a
  stop-only grant, and no sliding or reuse of an elapsed window. These are consistent with R1 ("Before any authorized run") and CUTOFF_REVIEW.md.
- Rollback: remove only owned unchanged files after confirming inactivity, remove only owned empty directories, reload and compare
  the baseline under separate authorization, keep journals and state. Consistent with the sources. LOW note: if the cutoff timer is ever
  armed, `Persistent=true` leaves a stamp, which rollback would also need to clear (`systemctl clean --what=state`). It is not
  created by an inactive install.
- LOW note: the manifest does not restate the activation-time rules (arm the timer first, no root fallback, no
  `ignore-requirements`, no restart inside the window after an early stop). This manifest does not authorize activation, so that is
  not a defect here; they belong in the activation procedure.

## Still open (unchanged by this review)
- C1: the candidate stop identity is `cbp-ga-paper`, the same user that runs the trading processes. CUTOFF_REVIEW.md says "dedicated
  service identity". This needs your decision and a smoke-only stop grant on the host.
- C2: a failed or late cutoff raises no alert.

## Not verified
Everything on the host: free paths and names, the user, polkit grant, actual owners and modes, `daemon-reload` result, timer and stop behaviour.
