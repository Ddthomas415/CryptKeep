# T1 market-rules refresh — independent review (Stream B). Claude, 2026-11-21T01:07:58Z (work-log time); revalidated 2026-11-21T03:31:19Z (work-log time) — see later sections

Subject: Codex's worktree `/private/tmp/cryptkeep-t1-20261120` (branch `codex/t1-rules-refresh`, HEAD a167d88c6,
uncommitted), packet `docs/review_artifacts/t1_rules_refresh_20261120/`. Method: hashes, full diff read, tests in a
fresh Python 3.12.3 venv from `requirements-pinned.txt` plus pytest 9.2.0 (pytest is not in the pinned file; Codex's pytest version is not recorded in its receipts) in Claude's disposable Linux workspace, run as
an unprivileged user; probes written for this review (`test_t1_review_probes.py`, not part of the repo).

## Verdict: RETURNED — two required changes; everything else verified
Close to acceptance. The six owner conditions are met in code and tests except failure isolation across accounts
(R1 below), which makes one owner condition ("refresh before the six-hour expiry") fail for 8 of 9 accounts under a
status-directory configuration that the code's own pre-check accepts.

## Verified (SHOWN)
| Check | Result |
|---|---|
| Packet `SOURCE_SHA256SUMS` | 49/49 OK |
| `before/` = a167d88c6; `after/` = worktree | all files identical |
| Scope | worktree differs from a167d88c6 in exactly the 24 packet files + 2 new + the work log |
| Packet selection (19 files) | 449 passed, 1 skipped (non-root). Codex's 451 = these 450 + one of Claude's drafts. Run as root: 2 fail by design (`status_gid <= 0` refused) |
| Fail-before | base: `test_paper_refresh_expiry_and_recovery` FAILS (1 failed / 47 passed); T1: passes. Periodic tests cannot import on base (runner absent) |
| Claude's T1 drafts | `test_t1_transport_failure_keeps_valid_row`, `test_t1_product_inactive_is_written_fail_closed`, `test_blocker1_group_a_roster_has_a_market_rules_refresh_role`: FAIL on base → PASS on T1 |
| Linux two-UID permission fixture (skipped by Codex; disposable Linux only) | PASSED here as root with `CBP_ISOLATED_UID_FIXTURE=1`: two replacements, group reader reads, cannot write status, cannot read the DB |
| Full suite, T1 vs base, same environment, sequential | 0 regressions (pass→fail); identical 489 env-dependent failures/errors on both (companion sidecar absent, network); 1 base test renamed `…93_pending…`→`…111_pending…` (9 accounts × 2 new rules), passes; 8 new tests: 7 pass, 1 opt-in skip |
| Owner condition: refresh before 6 h | timer `OnBootSec=2min`, `OnUnitActiveSec=2h`, one `load_markets` per cycle, 10 s timeout, `close()` (by reading) |
| Concurrent refreshes | release lock + per-DB lock, same order in CLI and timer (no deadlock), inode kept, `already_running` exits 0 (tested) |
| Last valid cache kept on transient failure | transport = ccxt `NetworkError` (incl. ExchangeNotAvailable, RequestTimeout, RateLimitExceeded, OnMaintenance) or `OSError`: row bytes and age unchanged (tested, incl. two consecutive failures) |
| Fail-closed on real expiry | sizer unchanged; expiry refuses; recovery after success (tested) |
| Status + alerting | `rules_refresh.json` per account; watcher `rules_refresh_stale` > 4 h, `rules_refresh_failing` ≥ 2; missing/invalid status = unknown finding, not healthy (by reading + tested) |
| No provider text stored | keep-valid path drops `detail`; CLI prints fixed reason codes |

## Required changes (RETURNED)
**R1 (MEDIUM at commissioning) — one account's status-write failure aborts the remaining accounts.** `run()` refreshes
accounts in sequence; an exception from `write_status` for account N propagates and accounts N+1…9 are not
refreshed. Realistic trigger, SHOWN without mocking (probe D): status dirs owner=writer, group=status group, mode
**0750 without setgid** — accepted by `status_directory` (allows 0o750 and 0o2750) — then on Linux the temp file
takes the writer's egid, `status_file_group_not_inherited` is raised on account 1: **1 of 9 caches refreshed, 0 status
files**, every cycle. Detected (exit 1, missing-status findings) and fail-closed (accounts 2-9 refuse BUYs at 6 h),
but the refresh service is effectively down from a configuration its own pre-check passed. Fix either: require
0o2750 on Linux in `status_directory` (refuse before any refresh), **and/or** isolate per account (record the account's
failure, continue the loop). Test: probe A (mocked write failure → 9/9 refreshed) and probe D.

**R2 (LOW) — first transient failure pages immediately.** `main()` exits 1 whenever any account's row is not ok, so a
single recorded transport failure triggers the unit's `OnFailure` terminal alert, before the watcher's designed
two-failure rule (probe C). Fix: exit 0 when failures were recorded as status (the watcher owns that alert); exit 1
only for unexpected exceptions or configuration refusals. If kept, write the intent into the card.

## Notes (no change required for acceptance; recorded as risks or for the next card)
- N1 `Persistent=true` is a no-op on a timer with only `OnBootSec`/`OnUnitActiveSec` (systemd.timer: applies to
  `OnCalendar=` only). Origin: Claude's own spec. Reboot catch-up is covered by `OnBootSec=2min`. Remove or keep as
  harmless; correct the spec.
- N2 `ReadWritePaths=` lists `support/rules_refresh.flock` (a file) and per-account dirs without the `-` prefix;
  systemd refuses to start a unit whose listed path is missing. Provisioning must create the lock file and dirs
  first (by reading systemd.exec; not tested on a host).
- N3 Non-transport catalog failures (`ccxt.BadResponse`, `NullResponse`, `ExchangeError` at `load_markets`) escape
  `public_catalog`: the run aborts before any attempt row or status write — cache preserved, counter not
  incremented, staleness alert after 4 h, terminal alert from exit 1. In the manual CLI path the same classes upsert
  an inactive `FETCH_FAILED` row over a valid one (fail-closed).
- N4 The refresh drop-in omits explicit `KillMode=control-group`/`SendSIGKILL=yes` (systemd defaults are identical).
- N5 The refresh unit gets the standard `OnFailure` hook; its interaction with BA-65 (support-unit exemption) belongs
  to T2.
- Not verified: actual systemd/timer behaviour, ACLs and identities on the server, live Coinbase responses.

## Claude's own corrections from this review
Two of Claude's stop-control drafts encoded wrong expectations that T1 correctly changes: `stop_argv` must now include
the timer; the timer-driven one-shot refresh unit must not have `Restart=`. Drafts updated (not Codex's tests).

## Revalidation and corrections (2026-11-21T03:31:19Z work-log time, after a container replacement)
Worktree re-checked first: packet hashes 49/49, same 27 changed paths, no source file newer than Claude's review copy.
Re-run in a rebuilt environment (same pins), each result read from pytest's per-test lines:
- The probe file stored in this folder was edited after its first run (probe D rewritten to read `STATUS_GID`); that
  stored version had not been executed when this record was first written. Now executed as stored: probe B PASSED;
  probes A, C, D FAILED as intended (D: `status_file_group_not_inherited`, 1 / 9 accounts refreshed).
- Probe C computed the exit code with a copy of `main()`'s expression. Now `main()` itself was called with the
  transport-failure catalog: exit code 1. R2 stands.
- Claude's corrected stop-control drafts on T1: 5 PASSED, 2 FAILED (BA-70 budget, BA-71 `[Install]`) — read per test;
  the first report of this result was inferred from output order.
- N1 and N2 rest on the systemd documentation as Claude knows it, not on a host test (label: UNVERIFIED on a host).
- Durability risk not stated in the first version: T1 exists only as uncommitted files in `/private/tmp`, which macOS
  may clear on reboot; Claude's review copy (`cryptkeep_data_archive/claude_test_xfer_20261121/t1_worktree.tar.gz`)
  is the only other copy.

## Re-review of the R1/R2 corrections only (Claude; scenarios first run after the 09:36Z packet and before the 09:42:56Z work-log entry, reproduced end-to-end 2026-11-21T09:55:20Z)
Subject: `docs/review_artifacts/t1_rules_refresh_20261121_rereview/` (Codex handoff 2026-11-21 09:36 UTC).
Hashes: delta manifest 2/2 OK — `scripts/run_group_a_rules_refresh.py` df750dfcf00dd479c81fdcc5ecf39ef502d3a4b092036c85d0f3fa2ac44afb4c,
`tests/test_group_a_periodic_refresh.py` 38e3940fe88878ba21ad9f999a23b6ef2fcc5519b439778a3d71f37da92a091b; baseline manifest 49/49 OK and
byte-identical to the original packet reviewed above. Tree: isolated copy of a167d88c6 + baseline/after (25 files hash-checked) + delta.
Environment: disposable Linux, Python 3.12.3, pinned requirements + pytest 9.2.0. Probes in `rereview_probes_20261121/` (SHA256SUMS there);
each scenario calls the **real** `run()` and `main()`; the only injection is the `catalog` keyword-argument default of `run()` (the seam Codex's own tests use); "network"
scenarios use the real ccxt `public_catalog` inside `unshare -n` (no packet leaves the box). Real Linux users: writer `cbpwriter`,
watcher `cbpwatcher` with supplementary group `refresh_reader_group(release)`; `/srv/cryptkeep/state/<release>` layout.

### Verdict for R1 and R2: ACCEPTED_WITH_RISK (scope: these two corrections only)
| Check (owner/handoff wording) | Result (SHOWN) |
|---|---|
| Author tests on the overlaid tree (periodic-refresh, paper-market-rules, watcher, observations, watch-cycle) | 101 passed, 1 opt-in skip; the opt-in two-UID fixture run separately as root: passed |
| R1: invalid Linux mode refused before writes | status dirs 0750 → `{"ok": false, "reason": "ValueError"}`, `main()` exit 1, **zero files created** under the release |
| R1: publication error after preflight (target name occupied by a directory, no mocking) | all 9 refreshed (9 receipt rows), **8/9 status files published**, failed account `status_write_failed`, `cycle_complete: false`, `main()` exit 1 |
| R1: Linux identities and DB restriction | status 640 `cbpwriter:<status group>` in 2750 dir; DB 600 and `data/` 700 owner-only; watcher reads status: yes; writes status: denied; creates in status dir: denied; reads DB: denied; lists `data/`: denied |
| R2: failed refresh with persisted, published count stays visibly unsuccessful without a terminal page | real ccxt, no network: every account `recorded_failure`, status `ok: false`, `consecutive_failures` 1 then 2, `main()` **exit 0** both cycles |
| R2: watcher threshold at failures 1 and 2 | failure 1: no alert; failure 2: `rules_refresh_failing` on all 9 scopes; success: cleared; before any status file: 18 unknown findings (not healthy) |
| R2: missing receipt is not a completed cycle | one account's DB read-only → `receipt_failed`, `main()` exit 1 (catalog down and catalog up); its status publishes `consecutive_failures: None` → watcher unknown, not healthy |

### Risks accepted with this verdict (not blockers for R1/R2)
- **Traversal layout is a provisioning requirement nobody has encoded yet.** The watcher opens every directory on the path for reading,
  so release root, account dir and `runtime/` need the status group with r-x (0750 in the probe); with 711 the watcher reports all
  findings unknown. Codex's README already lists traversal/ACLs as unverified; this pins down what is required.
- A refused per-account lock (symlink or hard link) still aborts the remaining accounts: `ValueError`, exit 1, terminal page. Tamper
  refusal, fail-closed; outside R1's publication case.
- A `receipt_failed` account overwrites its previous `last_success_ts` with `None`: the watcher shows unknown instead of an aged
  staleness value; the exit 1 page covers it.
- **Non-transport per-symbol error (S6, SHOWN):** a previously valid cache row becomes inactive (by design: card scope 1 and spec `no_overwrite_on_failure_lines.md` keep the valid row only on transport exceptions; only the exit 0 is new) (that account's BUYs stop at
  once), the cycle counts it as `recorded_failure`, `main()` exits 0 — the R2 change removed the immediate page for this case;
  the watcher alerts at the second failure (≈ 2 h later at the 2 h cadence). Fail-closed; Codex/owner to decide whether an
  inactivated valid row should stay exit 0.
- Unchanged from the first review: N1/N2 (systemd behaviour, unverified on a host).

### Not tested (named)
systemd/timer execution and `OnFailure` delivery on a real host; ACLs or a real server identity layout; real Coinbase responses
(only transport failure via no network, plus a synthetic catalog); macOS (Linux-only mode rule); concurrent CLI + timer on a
host; the broad suite (not requested; the first review's full-suite comparison covered the baseline).

### Reproduction (added with the 2026-11-21T09:56:18Z work-log entry, after self-review)
The first version of `rereview_probes_20261121/setup.sh` built a 711 traversal layout, while the R2 threshold runs that passed used
0750 applied by hand; the stored files did not reproduce what was reported. Now: `run_all.sh` runs S1-S6 in order from scratch
(as root on a disposable Linux box; it uses `runuser`, `unshare -n`, real users), `setup.sh` takes the traversal mode (default
0750), and `transcript_20261121.txt` is the output of that single run at 2026-11-21T09:55:20Z. All results in this section match
that transcript. `SHA256SUMS` covers the six files.

### Evidence-transfer correction (2026-11-21T09:58:46Z)
At 09:56Z the device copies of `rereview_probes_20261121/driver.py` and `setup.sh` were still the pre-self-review versions (no
`invalid_btc` mode, 711 traversal), so `sha256sum -c SHA256SUMS` failed for those two files. The versions that produced the transcript
were re-copied from the disposable box; the manifest was not changed. The `driver.py` docstring still says "documented catalog seam":
the file is kept exactly as run, and the wording in this record ("the `catalog` keyword-argument default of `run()`") is the accurate one.

### Task-card traceability (added 2026-11-21T10:08:24Z; no new tests run, every row cites evidence already in this folder or the work log)
Card: `docs/checkpoints/task_cards_t1_t4_20261116.md` (T1). Spec: `docs/research/market_rules_refresh_spec_20261115/README.md` and
`no_overwrite_on_failure_lines.md`. Both written by Claude 2026-11-15/16; no earlier section of this record cited them.
| Card item / spec row | Evidence | Status |
|---|---|---|
| Scope 1: keep valid row on transport exception; returned inactive record still written | Claude drafts `test_t1_transport_failure_keeps_valid_row`, `test_t1_product_inactive_is_written_fail_closed` FAIL base → PASS T1 (first review); Codex `test_paper_refresh_expiry_and_recovery` (cache bytes and age unchanged across two failures) PASS in `full_suite_t1.xml` and `t1_selection_nonroot.xml` | SHOWN offline |
| Scope 2: CLI emits `consecutive_failures`, `last_success_ts` | same Codex test asserts both | SHOWN offline |
| Scope 3: release runner, lock, status file, one `load_markets`, timeout, `close()` | first review (timeout/close by reading only); R1/R2 S1-S5 | SHOWN offline; timeout/close by reading |
| Scope 4: units, and one timer vs per-account instances | Codex chose one release-scoped timer/oneshot, one catalog load shared by nine writers (work log 2026-11-20T23:44:50Z); stop-control drafts on T1: 5 PASS / 2 FAIL (BA-70, BA-71, owned by T2) | decision recorded by Codex; writer DB/sidecar identity listed by Codex as a commissioning item |
| Scope 5: watcher `rules_refresh_stale` (> 4 h), `rules_refresh_failing` (>= 2) | `group_a_watch.py` 57 (14400 s); R2 S3; Codex `test_cycle_updates_nine_accounts_and_watcher_recovers` PASS in both XMLs | SHOWN offline |
| Scope 6: `market_rules.age_s` on sized decisions | `paper_cash_entry.py` 102 adds `age_s`; `size_paper_entry` returns it under `evidence.market_rules` (141); Codex test asserts `0 <= age_s < 21600` after recovery, PASS | SHOWN in sizer output; reaching the runner's journal record not checked: smoke-run item (spec section 6) |
| Spec test (e) / pack F11: cache aged past 6 h, refresh, BUY sized | same Codex test: cache aged 7 h refuses `market_rules_stale_or_future`; after recovery sizes `qty > 0` | SHOWN at sizer level; runner hour-seven decision is commissioning evidence (Codex 23:44:50Z; spec section 6) |
| Matrix rows 1-6 | Codex packet table + sections above | as recorded above |
| Matrix row 7: Group B rotation | not implemented; card excludes the Group B symbol writer (Codex packet) | out of T1 scope; carried by T8 Group B spec (work log 2026-11-16T08:02:12Z, Q64: rules-refresh instance) |
Open for T1 as a whole: only the commissioning and smoke-run items above (host identities and ACLs, real timer, hour-seven runner decision, `age_s` in journals). No duplicate work: the two Codex tests were not re-run because they already passed in this folder's XMLs.
