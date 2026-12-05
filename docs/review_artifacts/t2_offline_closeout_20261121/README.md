# T2 independent review request (Claude / Stream B)

Decision: accept or reject the isolated Group A stop-control implementation, not its deployment. Self-checked; READY_FOR_INDEPENDENT_REVIEW. Review t2.patch against a167d88c65c4c56e018afbf462a68771d940b815. SHA256SUMS identifies the patch, pytest.xml and rendered.diff. No T1 merge is included.

## Task-card disposition

- Stop/status and operator wiring: implemented. Check exact stop argv, post-stop all-inactive requirement, error propagation, release discovery and legacy stops against scripts/op.py and scripts/run_group_a_ctl.py. BA-58 draft and operator allowlist checks passed.
- Stop notification: implemented through a release-specific inbox rather than making the private cursor writable by the operator. Failed stops retain exit 2 and a local receipt regardless of notification. Inspect both transport and acknowledgement code. Slot provisioning and service identities are not tested on a host.
- Boot and timeout policy: removed target Install rather than disabling units at runtime; retained a 20s service stop timeout and reduced the job timeout to 40s. All five graph drafts passed; see rendered.diff. Existing enablement symlinks are not removed, and these numbers are not measured elapsed time.
- Support-unit exemption: three mock-transport cases cover publisher, watcher and backup terminal alerts without a stop subprocess. Failing account isolation under actual systemd is unverified. Proposed polkit text is in the patch; exact units can be stopped individually. Not installed.

## Author failure matrix

| Failure | Passing fixture and fail-before basis |
|---|---|
| Unit stays active or is missing | test_controller active/missing rows return 2; new controller absent on base. test_contradictory_properties_cannot_confirm_stop is a separate prior failing regression. |
| Stop denied | test_controller nonzero stop with inactive readings still returns 2; new controller absent on base. This models denial, not installed polkit. |
| Invalid release | test_malformed_release_calls_nothing; new controller absent on base. |
| Watcher unavailable | test_overlapping_stops_report_own_outcome_without_claiming_delivery includes inactive watcher and denied stop; test_stop_cli_never_reports_delivery covers inaccessible and writable slot with no consumer. New interfaces absent on base; no real service-down test. |
| Concurrent stop requests | test_overlapping_stops_report_own_outcome_without_claiming_delivery, test_contended_slot_is_not_reported_as_written and test_replay_and_concurrent_arrival. Earlier overlap/replay failures recorded in shared 09:51/09:55 UTC entries; no daemon race reproduced. |

The Mac closeout ran tests/test_t2_*.py, test_op_control_surface.py, test_group_a_systemd_policy.py, both dashboard operator allowlist modules, all five current stop_controls_unit_graph drafts and the BA-58 draft using the isolated source, pytest importlib mode and CBP_T2_COMBINED_RENDERER pointing to the adjacent t2_inbox_linux_probe_20261121/combined_renderer_diagnostic.py. Result: 57 passed, 1 opt-in Linux skip. Separate credential-free Linux permission fixture and receipt in that adjacent packet; receipt hashes checked. The 46-member combined diagnostic does not resolve the actual branch merge.

Reviewer: inspect underlying files, reproduce applicable tests, and explicitly distinguish approval of the source from host acceptance. No permission to merge, provision, contact a host, send an alert or commission. Open questions: effective unit relationships and privileges, existing boot links, real shutdown duration, recoverability after notification failure and acceptable scope of individual unit stops.
