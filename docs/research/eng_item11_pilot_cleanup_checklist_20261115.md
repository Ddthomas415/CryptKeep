# Engineering item 11: remove the expired ED-002 pilot job and record the 39-of-48 result. Checklist (Claude, 2026-11-15)

Owner direction 2026-11-15 ("get it done" for plan item 12 and this checklist). Claude prepared; the owner or Codex
executes the removal on the Mac. Claude did not touch the job, LaunchAgents, or the pilot directory. Bot relation:
STANDALONE (public-data collection pilot, no trading code).

## 1. The job (SHOWN, `docs/research/ed002_pilot_runtime_20261028.md` lines 42-47)
- Label `com.cryptkeep.ed002.public-inputs`, domain `gui/501`.
- Plist `/Users/baitus/Library/LaunchAgents/com.cryptkeep.ed002.public-inputs.plist`, mode 0600, SHA256
  `d4ae5e578a2c5a11210d5493d267852ff9e14d0d922ccfed1c3b50ab8bc8faf2`.
- Window: first slot 2026-10-28 10:35Z, expiry 2026-10-29 10:35Z; at most 48 slots at :05/:35, 1,296 public GETs. The
  reviewed wrapper refuses acquisition after expiry (so the loaded job is inert, not harmful), but removal was left as a
  separate action.

## 2. The result to record (SHOWN, pilot directory `research/ed002_public_inputs/pilots/mac_pilot_20261028t1035z/`)
- 39 `slot_*` directories present (count 2026-11-15); `pilot_expired.json`: `collection_started: false, reason:
  pilot_expired, status: INCOMPLETE` at 1793270104829 ms (2026-10-29 10:35Z); one `skipped_1793266500000.json`
  (09:35Z slot skipped as late); `scheduler.stdout.log` / `scheduler.stderr.log`.
- Claude's 2026-10-29T11:40:04Z work-log line: 39 of 48 slots, 26 receipts each; absent 10:35-12:35Z Oct 28 (5 slots)
  and 08:05-09:05Z Oct 29 (3 slots, cause UNVERIFIED); 09:35Z skipped late. Codex never logged the removal or the
  write-up (PROJECT_STATE item 11).
- Each slot directory holds its manifest and raw receipts; the per-slot verification of 2026-10-28 14:12Z
  (`ed002_pilot_progress_20261028_1412.json`) checked 3 slots with manifests and raw receipts verified.

## 3. Checklist for the executor (one pass, no retries, nothing else touched)
1. Confirm identity before acting: `launchctl print gui/501/com.cryptkeep.ed002.public-inputs | head -20` and
   `shasum -a 256 ~/Library/LaunchAgents/com.cryptkeep.ed002.public-inputs.plist` must show the hash above. If the
   hash differs or the label is absent, stop and record what was found; do not remove an unknown job.
2. Record "before" state: the `launchctl print` output and the plist hash into
   `docs/review_artifacts/ed002_pilot_cleanup_20261115/BEFORE.txt`.
3. Unload: `launchctl bootout gui/501/com.cryptkeep.ed002.public-inputs` (exit 0, or "No such process" if already
   unloaded, both acceptable; record the exact output).
4. Remove the plist: move it, do not delete: `mv ~/Library/LaunchAgents/com.cryptkeep.ed002.public-inputs.plist
   docs/review_artifacts/ed002_pilot_cleanup_20261115/com.cryptkeep.ed002.public-inputs.plist.removed` (the file holds
   no secrets per the installation scope; verify by reading it first; if it does, keep it outside the repo).
5. Verify: `launchctl print gui/501/com.cryptkeep.ed002.public-inputs` must now fail with "Could not find service";
   `ls ~/Library/LaunchAgents | grep cryptkeep` must not list the label. Record both as AFTER.txt.
6. Write the result note `docs/research/ed002_pilot_result_20261028.md`: 39 of 48 slots, the 9 absent/skipped slots
   with times and "cause UNVERIFIED" where it is, the receipt counts per slot (compute from the directory, do not
   copy Claude's 26), and the pilot's purpose (a 24-hour dry run of the public-input collector, not study data).
   Bot relation: STANDALONE.
7. Work-log entry and PROJECT_STATE item 11 closed with the receipt paths. No other job, schedule or file changed.

## 4. Not in scope
Re-running the pilot, extending the window, any other launchd job, the market-context collector, the tracker
automations, and the ED-002 study design (engineering item 5).
