# T2 offline patch: independent review (Claude, Stream B)

**Verdict (source only): ACCEPTED_WITH_RISK for `t2.patch` sha256 eed1aa82e33db0d4964c96398f01d926d6a2571e72d99c78a0a26a4c9def8320.**
This approves the source against the task card. It is not host acceptance, provisioning, merge or commissioning approval.
Review ran 2026-11-21T16:45Z to 16:55Z (UTC) in the disposable cloud Linux workspace (Python 3.12.3, pinned venv, pytest 9.2.0).
No implementation edits, installs, host access, services, alerts, merges, deployments or trading.

## Inputs verified (SHOWN)
- Packet `SHA256SUMS` 3/3 OK on the Mac and after transfer (patch eed1aa82..., `pytest.xml` 372573a3..., `rendered.diff` cf7b7ae7...).
- Base: an exact a167d88c6 tree (all 14,634 blobs and file modes checked against `git ls-tree -r a167d88c6`).
  All 7 pre-image blob ids in the patch match a167d88c6; the 8 new files are absent at base; `git apply --check` clean, then applied.
- `services/alerts/group_a_stop_inbox.py` (8e7175f6...) and `tests/test_t2_stop_linux_and_roster.py` (36ccc39d...) are byte-identical
  to the files in Claude's 10:13Z Linux receipt (`../t2_inbox_linux_probe_20261121/CLAUDE_LINUX_RECEIPT.md`). The fixture was also
  re-run on the patched tree as root at 16:50:10Z: 1 passed (`linux_fixture_patched.xml`).

## Results (SHOWN; receipts in this folder)
| Check | Base a167d88c6 | Patched |
|---|---|---|
| Author selection (11 modules incl. 5 unit-graph drafts + BA-58 draft; importlib; combined renderer; non-root) | n/a (new tests) | **57 passed, 1 skipped** (opt-in root fixture), matching `pytest.xml` (58, Mac) |
| Regression: all `test_group_a_*`, `test_op_*`, `test_dashboard_operator_*` (35 files, 517 tests; covers the T2 regression-map row) | 515 passed, 1 failed, 1 skipped | identical: 515 / 1 / 1; zero status changes |
| Card drafts: `test_stop_controls_unit_graph_draft` | 3 pass, 2 fail (60 s budget, boot enable) | **5/5 pass** (card requirement) |
| BA-58 draft (`op.py stop-everything` reaches Group A) | fail | pass |
| Worst-case summary size (probe) | 93 findings, 17,318 bytes | 95 findings (+`stop_failed`, `stop_inbox_unavailable`), 17,617 bytes; cap 24,576; a 96th refused |
The one regression-run failure, `test_group_a_backup_prefix::test_captured_prefix_changes_refuse_without_a_success_receipt[replace]`, fails identically on base; outside T2.

## Task card, item by item
| Card item | Evidence | Status |
|---|---|---|
| (1) `run_group_a_ctl.py stop\|status`: validate release, run exactly `stop_argv`, per-unit `ActiveState`, non-zero unless all inactive, failure notification | `control()`: release validated by `render_group_a_policy` before any call; stop runs `policy.stop_argv` (asserted `calls[0] == p.stop_argv`); `systemctl show` parsed with duplicate-key and duplicate-Id refusal; exit 2 unless stop rc 0 **and** all 43 units `inactive`; stop rc≠0 with all inactive still 2 | SHOWN (mocked systemctl) |
| (1) notification path | Card said "write into the alert cursor path". Patch uses a release inbox slot instead so the operator never writes the watcher's private cursor. The watcher sends `stop_failed` with the next summary and acknowledges only after Slack acceptance; at-least-once, coalescing; unreadable inbox raises `stop_inbox_unavailable`. If the watcher is stopped, receipt JSON + exit 2 (card's fallback) | SHOWN offline; deviation justified (stricter boundary) |
| (2) `op.py _stop_everything` step, discovery, precedence, allowlist | `_stop_group_a` after the system guard, before legacy stops; `/srv/cryptkeep/state` scan (symlinks refused) or `CBP_GROUP_A_RELEASES`; receipts validated against the rendered unit set; legacy stops still run when Group A fails; allowlist tests pass | SHOWN |
| (3) BA-71 | `[Install]`/`WantedBy=multi-user.target` removed from the target; composed graph has no `[Install]`, `WantedBy`, `Requires` or `BindsTo` anywhere | SHOWN (rendered text) |
| (4) BA-70 | `JobTimeoutSec` 50 s → 40 s; `TimeoutStopSec=20s`; 40 + 20 = 60 ≤ 60 | SHOWN (rendered text; not measured time) |
| (5) BA-65 exempt (owner digest row 14) | Support units keep `OnFailure=…-failed@<unit>`; that handler has only `PartOf`/`Requisite`/`After` on the target and runs `terminal <release> %i` → `deliver_terminal_alert` → Slack only (no subprocess, `systemctl` or stop anywhere in the path). So a support-unit failure cannot stop the target or accounts through this graph | SHOWN offline; host graph unverified |
| Polkit rule text documented, not installed | `docs/group_a_stop_inbox.md`: literal-roster rule, verb `stop` only, named principal | SHOWN (text only) |

## Failure matrix
| Card failure | Evidence |
|---|---|
| Unit refuses to stop | `test_controller` active / missing rows → 2 |
| Run without privilege | stop rc≠0 with inactive readings → 2 (models denial; polkit not installed) |
| Invalid release | `test_malformed_release_calls_nothing`; op.py `invalid_release` |
| Watcher down during a failed stop | ctl receipt `operator_receipt_only`, exit 2; inbox mark kept for later delivery |
| Two runs concurrently | `test_overlapping_stops…`, `test_contended_slot…` (BlockingIOError → receipt only), `test_replay_and_concurrent_arrival`; thread-level only, no daemon race |

## Findings
- **F1 (MEDIUM, owner decision before commissioning): no durable record of a failed stop.** The owner's BA-65 approval requires
  "stop failures recorded and reported". The ctl receipt exists only on stdout (returned to op.py / the dashboard); `op.py` writes no
  journal; the inbox slot is documented as "not an audit log". Because the watcher is in the stop roster, in the common failure case
  the alert waits until the target runs again, so the ephemeral receipt is the primary signal. Cheapest safe default: append each
  failed-stop receipt to an append-only local log (for example the existing `services/audit/operator_event_journal`). Not a card
  violation (the card does not require persistence).
- **F2 (LOW, behaviour change, deliberate and tested):** `op.py stop-everything` now exits 2 on any host without
  `/srv/cryptkeep/state` (`inventory_unavailable`), including the Mac, even when every legacy stop succeeds. A state directory of a
  retired release (units no longer loaded) makes every stop report `stop_failed`. `CBP_GROUP_A_RELEASES` is the override.
- **F3 (LOW, test gap):** `test_maximum_valid_summary_and_ipc_round_trip` still asserts 93 findings. Claude's probe shows 95 fit
  (17,617 bytes). With T1's 18 account findings a combined release has about 113; ~20,300 bytes by linear extrapolation, not measured.
- **F4 (NIT):** `run_group_a_ctl.main()` takes no `argv` (reads `sys.argv`); `run_group_a_alert.main(argv=None)` does.
- **Claude's own drafts, wrong expectations (not patch defects):** `test_a8_support_unit_failure_semantics[exempt]` expects support
  units to use a different handler; the existing handler is already non-propagating (O-195). `test_t2_stop_everything_step_uses_rendered_stop_argv`
  calls `main(argv)`; its intent is covered by `test_controller`. Both fail on base and patched; to be corrected by Claude as a separate step.

## Not verified (named)
Effective unit graph, polkit and service identities on a real host; existing boot symlinks from earlier installs (the patch does not
remove them; a commissioning `systemctl disable` check is needed); real stop duration; actual Slack delivery and recovery after
notification failure; slot provisioning; the T1+T2 combined roster (the 46-member combined diagnostic is not the branch merge;
README: one `target_text` conflict); individual-unit stops permitted by the proposed polkit rule (documented by the author).
