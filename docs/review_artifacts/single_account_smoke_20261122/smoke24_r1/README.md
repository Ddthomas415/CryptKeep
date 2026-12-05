# smoke24_r1: implementation of the 24 h single-account smoke assignment (offline, self-checked)

Claude, 2026-11-30. Implements `../ASSIGNMENT_24H_PROPOSAL_20261129.md` (accepted in principle; authoritative).
Owner instruction, 2026-11-30: "DO NOT USE The Monday drill AS AN EXCUSE TO STOP DEVELOMENT".

Boundaries kept:
- Offline only. No host access.
- Not changed: the staged drill packet `../drill_sm261129d01_inactive_recovery_r4/` (b207ac4e), item E r2, the
  original `../automated_supervision_a1/` and the frozen criteria. Their checksums still verify.
- Not committed. Not independently reviewed; the proposal requires one review of items 1-6 and their integration.
- The drill passed on 2026-11-30 (cutoff_proof PASS); nothing in its result required a change to items 1-5.

## Status by item
| Item | Status | Where |
|---|---|---|
| 1 A1 target `Result` | DONE offline | `a1/` (README section 1) |
| 2 Disk-full stop request | DONE offline; v255 `.path` behaviour on the host still to confirm | `a1/` (section 2) |
| 3 Arming and Slack test order | DONE offline | `a1/supervision_order.sh` |
| 4 Port A1 to the R4 layout | DONE for A1 | `a1/` (section 4) |
| 5 Frozen run record | DONE offline | `a1/run_record.py`, `run_record_sm261129d01.json`, `render_release.py`, `r5/` |
| 6 D4 option B | DONE offline: drill-state protection (`d4/`); Stage 1 variant, reuse gate and new identities (`r5/`); A1 now verifies the health account from Stage 1 | `d4/`, `r5/`, `a1/` |

Item 5, done:
- the record format, its hash pin, strict validation and every derived value;
- the drill record, proven to reproduce every release literal that R4 hard-codes;
- A1 reads only the record;
- **renderer** (`render_release.py`): the 14 unit and drop-in files, the polkit rule and the manifest are rendered
  from the record plus `provenance_sm261129d01.json` (base commit, patch hashes, identity delta). Rendering the drill
  record reproduces the accepted R4 manifest (4a729e0c...) and rule (8bcfbbee...) byte for byte;
- **R4 scripts** (`r5/`, a copy; R4 itself unchanged): `drill_lib.sh`, `stage3_prearm.sh`, `stage2_units_policy.sh`,
  `rollback_all.sh`, `complete_inactive.sh`, `recover_release.sh`, `r2_guard.py`, `publish_rule.py`,
  `stage2_verify.py` and `cutoff_proof.py` read the packet's pinned record. No release literal is left in them.

Item 6 is described in `r5/README.md` (Stage 1 variant) and `d4/README.md` (drill-state protection).

## Operating sequence for the 24 h run (owner decisions 2026-11-30)
Independent review 2026-11-30: REJECT on B1 only. The drill's stop rule denies the stop account every unit outside the
drill's six, and it sorts before the new rule. Owner chose Option 1 to resolve it.

Preparation before step 2 (review finding I1; owner-approved documentation, 2026-11-30). Each script stops before
writing anything if one of these is missing:
- P1. The owner assigns the release ID and window. Write the smoke24 run record: release, times (staging cutoff,
  pre-arm and arm windows with `arm_until` <= anchor, anchor, cutoff = anchor + 23 h 58 min), journal ledger and
  receipt under /root, and placeholder artifact hashes. Avoid windows in which a timer fires (I2).
- P2. `render_release.py render RECORD SHA provenance_sm261129d01.json OUT_DIR`. Put the printed manifest and rule
  hashes into the record, pin it, then `render_release.py check`.
- P3. Packet: a copy of `r5/` whose `run_record.json` is the release's record, with the rendered manifest and rule
  added and `SHA256SUMS` regenerated (the record is pinned by its line there). The owner pins the packet's SHA256SUMS.
- P4. On the host, the incoming directory `/root/cbp-smoke24-<release>-incoming` (the staging lock) holds the
  packet, `rebuilt/` from `build_release.sh REPO_DIR OUT_DIR TARGET_RECEIPT`, and `wheelhouse_arm64/` with the 83
  wheels of `WHEELHOUSE_SHA256SUMS`.
- P5. Staging deadline: Stage 1 and Stage 2 must finish before the record's staging cutoff. `complete_inactive.sh`
  bounds its budget by the time remaining.

1. DONE 2026-11-30T15:29Z (owner-approved): the drill's 8 units, 6 cutoff drop-ins and stop rule (8bcfbbee) were moved
   from /etc into the root-only archive `/root/cbp-drill-cbp-smoke-sm261129d01-units-removed-20261130T152858Z`.
   They were checked against manifest 4a729e0c before and after the move, then `daemon-reload` ran; all 8 units are
   now not-found. /root/drill-proof and /root/drill-watch.out were unchanged (hash, size, mtime, ctime, mode, owner).
   The drill's state, release, ledgers and cutoff timer stamp were not touched.
2. Drill-state protection: `d4/protect_drill_state.py plan`, then `apply`.
3. Stage 1 (D4 option B) and Stage 2 through `r5/complete_inactive.sh` with the release's smoke24 run record.
4. Install the Slack webhook as a root-only credential. This must happen before step 5: `health_stage.sh` refuses to
   install without it (owner, 2026-11-30).
5. A1 install: `a1/health_stage.sh`.
6. Pre-arm check, then arm: `r5/stage3_prearm.sh`, then `ARM=1`.
7. `a1/supervision_order.sh`: `test-alert`, then `confirm-test-alert` (the owner confirms receipt),
   `start-supervision`, and `start-target` at the anchor.
8. 24 h run, cutoff, A1 and R1 review.

Accepted by the owner as known risks for this paper run, with no code change (review findings N1-N7):
- no anchor-time gate on `start-target`: the start is operator procedure, as in R4;
- root write into the health account's log folder;
- A1 ledger lines are written after each action, not intent/receipt pairs;
- an existing `smoke-health` folder is adopted without the O-204 ownership check;
- test overrides are accepted by `health_stage.sh` on the host;
- A1 and r5 pin the run record separately, and the release-ID prefix check is weak;
- test gaps: the `stage1_reuse.sh` write path and the two-rule polkit case.
Also accepted by the owner as operational risks (2026-11-30, re-check findings):
- I2: a timer firing during Stage 2, the pre-arm check or arming makes that step stop on its no-queued-jobs check.
  The Monday quote observer fires Mon 00:00 UTC (Sun 7:00 PM New York), so choose windows that avoid it.
- I3: a stop rule naming `cbp-smoke-stop` that sorts before the new rule, installed before Stage 2, would bring B1
  back. Stage 2's policy matrix stops safely in that case.
The credential order (N2) is handled by step 4. The R4 suite's tar case is a test-environment artifact (reviewer: GNU
tar exits 2 on empty input under pipefail); `build_release.sh` is unchanged.

## The run record (`a1/run_record.py`; one canonical copy)
- **Independent inputs only:** schema, kind (`drill` or `smoke24`), release, smoke root, the three accounts, six times
  (staging cutoff, pre-arm check start, arm window, anchor, cutoff), manifest and rule file names with hashes, and
  the R3 ledger and receipt.
- **Derived, in one place:**
  - unit names;
  - prefixes and the reader group;
  - paths;
  - the rule destination and temp prefix;
  - `OnCalendar`;
  - the cutoff-proof baseline, watch and outer windows;
  - the journal start;
  - A1 names and paths.
- **Load-time checks.** Loading refuses:
  - bytes that do not match the pinned SHA-256;
  - extra, missing, duplicate or wrongly typed keys, and NaN;
  - the legacy `/srv/cryptkeep` layout;
  - duplicate accounts;
  - journal paths outside `/root`;
  - artifact paths containing directories;
  - windows out of order;
  - a cutoff that is not anchor + 23 h 58 min;
  - for `smoke24`, arming that closes after the anchor.
- **For shell scripts,** the `shell` mode prints only validated, quoted assignments.
- **Drill record** (`run_record_sm261129d01.json`, sha256 `ca2dd258ead34b91601c7698a8e453756fd1939da562c260e756d339ff393807`). Its derived values equal:
  - the R4 literals: release, accounts, reader group, both prefixes, rule destination and temp prefix, ledger,
    receipt, staging cutoff, pre-arm windows, cutoff, baseline/watch/outer offsets and journal start;
  - the R4 manifest's anchor, cutoff, outer limit, users and stop operands;
  - the R4 SHA256SUMS for the manifest and rule.

## Tests (all offline; Python 3.12.3 = host version and 3.13.18, identical; the earlier suites also on 3.11.18)
| Suite | Result |
|---|---|
| `a1/test_smoke_health.py` (original A1 suite, unchanged) | 38/38 |
| `a1/test_a1_items_1_2.py` (items 1-2; real full tmpfs) | 22/22; same suite against the original code 12/22 |
| `a1/test_supervision_order.py` (item 3 sequence) | 23/23 |
| `a1/test_a1_record_port.py` (item 4: paths, real cutoff unit bytes, renderer byte-equality with the original apart from the layout root and the record argument, no literals left) | 13/13 |
| `test_run_record.py` (item 5) | 42/42 |
| `d4/test_protect_drill_state.sh` (item 6 part 1; root, disposable container) | 14/14 |
| `test_render_release.py` (item 5 renderer: drill byte reproduction, smoke24 rendering, refusals) | 33/33 |
| `r5/` R4 suite + `r5/test_r5_record_port.py` (item 5) + `r5/test_stage1b.py` (item 6) | 147/148; the one failure is the GNU tar exit code in a stubbed build test, identical on unchanged R4 here (bsdtar exits 0) |
| `a1/test_a1_install_rehearsal.sh` after the item 6 change (health account from Stage 1, verified against its receipts; rollback keeps it) | 12/12 |

## Not verifiable offline (operational phase, on the host)
- Slack delivery.
- systemd 255 `DirectoryNotEmpty=` firing on a zero-byte entry, and the `ExecStopPost` move on full ext4.
- Path trigger-limit behaviour.
- A1 checks on the real units.
- pkcheck denials for the health account.
- Host NSS for the new reader group and the health account.
- That the drill's original Stage 1 ledger is still exactly as R4's recovery verified it.
- `systemd-analyze verify` of the rendered A1 units on the host.
