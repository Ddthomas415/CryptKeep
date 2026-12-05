# Author self-check before review

Bot relation: BOT_RULES; runtime configuration not checked.

SHOWN source/synthetic evidence only. READY_FOR_INDEPENDENT_REVIEW, not independently accepted.
Latest correction2026-11-15T00:36:23Z: first review BLOCKED on O176/O177 despite37passing tests.
Both exact author regressions failed before correction (2failed3.10s). Corrected T/E intersection for BOTH
sides and excluded forbidden increases BEFORE joint sizing. Re-executed the ENTIRE M1-M12 slice on the
corrected source: **312passed161.43s** (39new +273existing). This replaces earlier partial version-reuse
proof as the current consolidated evidence. Source manifest revision2 SHA73780863640b95ccf8376533a62c17209950ead730364971ee34e693ca903c06;
only comparison/ledger/new test pins changed, other18 pins unchanged. Original manifest/source preserved.
Owner task card: work-log2026-11-15T00:03:15Z, engineering5. Every M1-M12 row was executed/inspected below.
Tests are `tests/test_dual_exit_comparison.py` unless stated otherwise. New API first failed collection
with ImportError before implementation. This is an API-absence failure, NOT proof that old code produced
each bad behavior. No legacy behavior is claimed broken merely because an additive API was absent.

| Row | Test/evidence executed | Before and after / limitation |
| --- | --- | --- |
| M1 | `test_m1_sixteen_wallets_all_policies_and_costs` | New API absent before; after: exact16 arms, two cost cases, independent wallet objects/1000 each, no additive-capital headline, study_ready=False. Invented25 labels, not actual25-symbol coverage. |
| M2 | `test_m2_default_ledger_matches_preserved_pre_integration_source`; `test_m12_legacy_arms_stay_seven`; existing seven-arm/report tests | No failing-before behavior expected: existing API is preserved. Both ordinary/context default outputs equal preserved HEAD source after additive guarded opt-in; legacy7 names/families unchanged. Source unchanged counts inspected by git diff. |
| M3 | `test_m3_full_split_exact_carry`; four `test_m3_carry_forgery_rejected` cases; `test_m3_resumed_phase_uses_carried_nav_not_initial_deposit` | Full/split states, journals and total results match; missing arm/cash/pending/recipe corruption refused. New carry API absent before. Additional phase regression actually failed1000 !=999.6979, then passed; distinct state and summary tests. |
| M4 | six `test_m4_missing_invalid_mandatory_event_evidence` cases; `test_m4_notice_identity_must_match_declared_product` | New event API absent before. Missing/late coverage, missing identity/permission, invalid hash/unofficial declaration and wrong product ID rejected or INCOMPLETE. No test proves actual official-source completeness; no real provider accessed, so that part remains UNVERIFIED. |
| M5 | `test_m5_future_event_does_not_change_past` | New API absent before; adding a later-received valid announcement leaves the saved earlier result exactly unchanged. Not a proof against all possible future-input tampering. |
| M6 | `test_m6_announcement_blocks_entries_and_exits_at_delayed_open` | Actually failed KeyError before domain correction (O174); afterward recorded actual delayed sell atT+1h, labeled venue_event_exit, and blocked a pre-entry announcement. No trigger-price or account-fill claim. |
| M7 | four `test_m7_failed_required_exit_keeps_diagnostics` cases; between-T/E announcement test; signal-forbidden/later-allowed test; three guard-response cases | First event-exit cases failed in draft via O174, pass after. Cutoff equality, denied sell, missing open, unknown cutoff produce no fabricated sell and preserve diagnostic holdings. Late announcement blocks pending buy; T buy permission cannot be replaced by later E permission. None/empty/nonboolean execution guard responses fail closed. New side-permission API absent before, not an existing live bug. |
| M7 correction after independent review | `test_m7_sell_forbidden_at_signal_is_not_enabled_by_later_permission`; `test_m7_forbidden_buy_is_excluded_before_joint_cost_sizing` | BOTH actually failed before the correction: forbidden-T SELL returned COMPLETE; blocked B BUY caused an unnecessary A SELL. Both pass in corrected312case consolidated run. Permission applies at T AND E for each side; blocked increases no longer enter executable joint-cost inputs. |
| M8 | two `test_m8_event_liquidation_invalidates_fixed_unit_controls`; missing first-fill test; independent report fixed-units check | New API absent before. BTC/mix event liquidation invalidates controls even with diagnostic sale. Missing first entry is not cash success; report checks canonical buy-only/first-time fixed-unit contract, not editable COMPLETE flag. |
| M9 | `test_m9_m10_report_reconciles_all_thirtytwo_paths`; four corrupt/missing-path cases | New report API absent before. All16 arms at each cost required; missing arm/cost, incomplete arm and corrupted fill suppress headline/reject input. No statistical acceptance or promotion. |
| M10 | same report test, existing descriptive_report tests | New wrapper absent before; exact costs, contributions, halves and separate overhead reconcile after. Existing period/settlement test proof reused, not a second accounting implementation. |
| M11 | `test_m11_gap_uses_old_units_intrabar_uses_new_units`; report reconciliation | New attribution API absent before. Explicit hand case: gap10 + intrabar10 - costs6 = net14, flat entry-gap not attributed to newly bought units; held/flat log labels, censored exit and actual re-entry price change verified. No test of real fill quality/causal avoidance, excluded from scope. |
| M12 | forbidden socket/subprocess hooks in fixture and every test; input deep-copy equality; source/default diff; legacy suite | No failing-before operation test: no operational action authorized or performed. Tests fail if those external APIs are used, but do not prove all host activity or historical agent behavior. Actual runtime/full suite/deployment untouched and UNVERIFIED. |

## Commands and outcomes

Common prefix: `env PYTHONDONTWRITEBYTECODE=1 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 ./.venv/bin/python -B -m pytest --noconftest -c /dev/null -p no:cacheprovider -q`.

- Initial new file: collection failed (new modules absent). Initial draft run interrupted once to fix demonstrated
  event-domain defect after5failed/13passed118.25s; not a completed verification or accepted result.
- Corrected new integration tests:33passed123.05s (before two later added parity/benchmark tests).
- Consolidated command appended `tests/test_dual_exit_comparison.py tests/test_dual_exit_bridge.py
  tests/test_shared_cash_research.py tests/test_frozen_signal_bridge.py tests/test_delayed_signal_bridge.py
  tests/test_delayed_research_comparison.py tests/test_descriptive_report.py tests/test_next_open_research.py
  tests/test_harness_contracts_wp4.py`: **308passed146.58s** (35new +273previous).
- A subsequently added phase regression failed in6.39s. Corrected only comparison phase summary rebasing;
  wallet/state/full-period paths unchanged. Before requesting review, a fresh targeted command appended
  `tests/test_dual_exit_comparison.py::test_m3_resumed_phase_uses_carried_nav_not_initial_deposit
  tests/test_dual_exit_comparison.py::test_m11_gap_uses_old_units_intrabar_uses_new_units
  tests/test_dual_exit_comparison.py::test_m4_notice_identity_must_match_declared_product
  tests/test_dual_exit_comparison.py::test_m2_default_ledger_matches_preserved_pre_integration_source
  tests/test_dual_exit_comparison.py::test_m7_guard_callback_cannot_silently_disable_enforcement
  tests/test_dual_exit_comparison.py::test_m8_report_checks_fixed_units_independently_of_result_flag`:
  **8passed6.43s**. This includes the added notice-identity test and extended attribution case. Do not call
  this a single310-test run; consolidated308 proof is reused across the precisely described phase-only fix.
- Register O174/O175 records author-detected defects, not accepted work reopened. No claim of full-suite green.
- Separate first review found O176/O177, now recorded, not counted as accepted work reopened. Corrected final
  full nine-file command (same command above):312passed161.43s. No broader suite or actual market test.

## Missing proof / overturning evidence

Caller hashes/official flags/identities/coverage are declarations. Actual provider completeness, point-in-time
source identity/status, live execution costs,182-day replay capacity, serialization, source-to-process/host and
operational readiness remain untested. No collection, scheduling, server, R10, package, account, order, commit or push.
Reviewer must check underlying source/tests, opt-in legacy compatibility and every recorded matrix row, not just counts.

What do I know that could change the owner's decision that I have not yet said?
The synthetic report can reconcile invented data while a real study remains impossible to freeze without a
feasible dated announcement/status source. The reviewer may still find a modelling defect; self-check is not acceptance.
