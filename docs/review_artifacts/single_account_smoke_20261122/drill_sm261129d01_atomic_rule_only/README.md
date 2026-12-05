# sm261129d01: one rule-only authorization check

Offline preparation only. Use of this packet on the host requires one
separate owner approval. The accepted r3 packet and its timer, recovery,
simulation and grading artifacts are unchanged.

- Exact rule SHA-256: 8bcfbbee6458ab6732cde3a705c4ff65611cc6dc3007ce551de74a7b5495c42a.
- Reuse the pinned 45-file r3 already on the host. This check runs no
  release or venv build, stages no unit, and sends no stop, start, reload,
  enable, authentication or restart command. Systemd queries are inventory.
  Polkit receives the same action, detail fields and non-root process
  subjects as pkcheck. Send CheckAuthorization directly to the existing
  unique authority owner with autostart and interaction disabled so a
  disappearing daemon cannot be started by a diagnostic query.
- Before publishing, check the host/time, acquire the existing recovery
  lock, require the drill namespaces idle and the exact policy name vacant,
  verify r3 and record a non-allow control with the watched name absent.
- Create the exact rule as a hidden same-directory temporary file without
  a .rules suffix. Set and verify the complete bytes and root:root 0644
  while unpublished. One hard-link operation publishes it without replacing
  a name. Compare the same subject and request before publication, after
  publication, and after cleanup for effective load/unload evidence. The
  authority owner and other rules must remain unchanged across the proof.
- Run the existing 42-case matrix, six allow and 36 explicit deny.
  Normalize the authority's bits to the existing verifier's 0/1/2
  allow/deny/challenge meanings. A challenge is not a matrix pass. The
  CryptKeep rule returns NOT_HANDLED for the paper subject; whether the
  host returns explicit deny for that subject remains unverified. Report
  any mismatch without broadening or weakening the rule or matrix.
- Host forward budget 70 seconds, 18 seconds reserved for cleanup proof,
  at most four seconds per subprocess and four samples per load/unload
  control. Invoke once with one strict-key SSH connection capped at 120
  seconds overall and a 90-second remote execution bound. Do not retry
  after a failed check; the samples are within one bounded invocation.
- Preserve stdout and stderr on failed probes after allowlist redaction.
  Release the recovery lock only after cleanup. Remove only the test-owned
  inode under its known names. If watched file identity/bytes diverge,
  preserve it and report. Signals request early stop and unwind normally;
  forced kill, loss of host or loss of receipt means cleanup is unverified,
  not permission to reconnect and remove an unverified path. The lock
  coordinates CryptKeep writers, not other root activity: do not run
  concurrent administration of the two policy directories.

Only after a live PASS, separately integrate the verified publication step
into r3 staging and preserve the policy bytes and existing safeguards.
