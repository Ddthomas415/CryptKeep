# T1-T4 offline integration: independent review (Claude, Stream B)

**Verdict (source only): ACCEPTED for `integrated.patch` sha256 de227db9f73cca3fd936e962c0894d635c6228fd9e031dcc06c189df93d84a13 on a167d88c6.**
The integration reproduces the four accepted inputs and reconciles the shared files without loss. Not host acceptance, merge,
startup or commissioning; the risks accepted with T1-T4 still stand (T2 F1 remains an owner decision).
Review ran 2026-11-22T07:40Z to 07:50Z (UTC) in the disposable cloud Linux workspace, non-root except the two opt-in root fixtures.
No source edits, host, merge or startup.

## Inputs (SHOWN)
- `integrated.patch` hash matches the handoff; it applies cleanly to a fresh tree built from the 14,634 verified a167d88c6 blobs.
  The packet has no README or manifest; the hash in the handoff was used.
- Reference trees, each from the same verified base:
  - T1 = `t1_rules_refresh_20261121_rereview/baseline/after/` (25/25 match `SOURCE_SHA256SUMS`) + `delta/` (2/2 match);
  - T2 = `t2.patch` eed1aa82;
  - T3 = `t3.patch` fd91b017 + `r1.patch` 0cc6b1f3;
  - T4 = `t4.patch` dcbc36c2.

## Provenance, file by file (`provenance_probe.py`)
48 files differ from base. 44 are byte-identical to the single accepted input that changed them (T1 21, T2 11, T3 5, T4 7).
No accepted change is missing and nothing extra is added. The four shared files:
| File | Inputs | Result |
|---|---|---|
| `services/alerts/group_a_summary_delivery.py` | T1, T2 | equals T2. T1's only change (pending query `LIMIT len(allowed)+1`, bound `len(allowed)`) is identical in T2 apart from whitespace. |
| `services/alerts/group_a_summary_protocol.py` | T1, T2 | equals T2. T1 raised the fixed cap 93 → 111; T2 replaced the fixed cap with `len(allowed)`, which with T1's two account rules and T2's two host codes is 113. T1's change is subsumed. |
| `services/control/group_a_systemd_policy.py` | T1, T2, T3 | reconciled: exact union (T1 refresh service, timer and roster; T2 40 s job timeouts, no `[Install]`; T3 publisher/watcher log limits). |
| `tests/test_group_a_systemd_policy.py` | T1, T2, T3 | reconciled: union of the three sets of assertions (22 services, 46 stop units, 25 files, 40 s, no Install, log-limit keys). |

## Rendered units (`render_and_bounds_probe.py`; each tree rendered in its own process)
- All 25 policy files and all 48 composed unit files equal T1's accepted render with exactly T2's changes (`JobTimeoutSec` 50 → 40 s,
  target `[Install]`/`WantedBy` removed) and T3's (`LogRateLimitIntervalSec=30s`, `LogRateLimitBurst=50`) applied. No file from the T2
  or T3 render is missing.
- Timer: `PartOf=<target>`, `OnBootSec=2min`, `OnUnitActiveSec=2h`, `RandomizedDelaySec=5min`, `Persistent=true`, `Unit=<refresh service>`.
  The target `Wants=` the 21 long-running services and the timer, not the refresh service.
- Stop roster: 46 unique units (target, timer, 22 services, 22 failure instances); the timer is in `stop_argv`.
- Timeouts: highest `JobTimeoutSec + TimeoutStopSec` over all drop-ins is 60 s (budget met). The refresh drop-in has `JobTimeoutSec=40s`,
  `TimeoutStartSec=90s`, `TimeoutStopSec=20s` and no `Restart=`.
- No `[Install]` or `WantedBy` in any rendered file. Log limits only on publisher and watcher, inside `[Service]`.

## Alert bounds (`alert_bounds_probe.py`)
Integrated: 12 account rules × 9 accounts = 108 + 3 host + 2 T2 codes = **113 findings**. The worst case (40-character release,
maximum timestamp, all health codes) encodes to **20,665 bytes**, under the 24,576 cap (headroom 3,911). A 114th finding and an
unknown code are refused. The suite's own maximum test covers 111 (`test_all_111_…`, `test_maximum_valid_summary…`), not 113.

## Tests (SHOWN)
| Run | Base | Integrated |
|---|---|---|
| Union of all four accepted selections: every `test_group_a_*`, `test_op_*`, `test_dashboard_operator_*`, `test_t2_*`, `test_t3_*`, `test_t4_*` and every test file importing a module any task changed (112 files; 8 absent at base) | 1,767 passed, 3 failed, 1 skipped | **1,815 passed, 3 failed, 3 skipped** |
| Status changes on the 1,770 common tests | — | **none** |
| T2 combined stop test against the real integrated renderer (`CBP_T2_COMBINED_RENDERER`) | — | passed (46 units, rc 2 while the timer reads active) |
| Root fixtures as root: T1 two-UID status boundary, T2 inbox principals | — | 2 passed |
| Codex `integrated.xml` (291 tests, Mac) | — | all 291 in the union run; no status disagreement |
- The 3 failures are identical on base: `test_group_a_backup_prefix[replace]` and the two BA-73 tests. Skips: the two root fixtures
  (passed separately as root) and a Mac-only probe test.
- One base test name is absent in the integration because T1 renamed it: `test_all_93_…` became `test_all_111_…`.
- Independent drafts on the integration: 15 passed, including the five unit-graph drafts, BA-58, blocker-1 roster, BA-57, both T1 and
  both T3 drafts. Four failed: Claude's three known-defective drafts (A8 `[exempt]`, the T2 stop-step draft and the T4 reload draft)
  and the T5 draft, whose task is not part of T1-T4.

## Notes
- **N1 (LOW, host-unverified):** the refresh service now inherits T2's 40 s `JobTimeoutSec` while its `TimeoutStartSec` is 90 s (T1 as
  accepted had 50 s, the same pattern). Whether a refresh start job longer than 40 s is cancelled before the 90 s start timeout is
  systemd behaviour not tested here. The policy test does not assert this drop-in's `JobTimeoutSec`.
- **N2 (LOW):** the 113-finding maximum is covered only by Claude's probe, not by a suite test (same gap as T2 F3).
- Carried forward unchanged: T1 risks (traversal layout, S6 exit 0), T2 F1 (durable stop-failure record, owner decision) and F2,
  T3 notes, T4 N1-N3, and every task's host-level "not verified" list.
