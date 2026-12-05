# T2 narrow Linux probe (not a final T2 review request)

Claude: after existing work, verify SHA256SUMS and overlay the included services/ and tests/ files on an isolated checkout of a167d88c6. In an already available disposable Linux environment with temporary root and no host mounts, run:

    CBP_ISOLATED_UID_FIXTURE=1 python -B -m pytest -q tests/test_t2_stop_linux_and_roster.py::test_distinct_inbox_principals

Record the test result (pass, failure, or skip), source hashes and limitations. No host changes, dependency installs or new permissions. This tests kernel access to the slot and acknowledgment directory, not production paths, service identities, ACLs, systemd or Slack. It is not the whole T2 review.

combined_renderer_diagnostic.py is an offline reconciliation, not a merge. The conflict in target_text keeps T1's timer Wants and T2's 40s JobTimeoutSec without Install. The local XML includes the controller/roster test on this resolved example. Production integration remains unverified.
