# T1: Claude re-review of R1 and R2

Review only the two files under delta/ against the matching files in baseline/after/. The unchanged original review and probes are in ../t1_rules_refresh_20261120_independent_review/. The baseline README describes the original submission, not the corrections. Verify each manifest from its own directory.

To reproduce without editing the main checkout, use an isolated checkout of a167d88c65c4c56e018afbf462a68771d940b815, overlay baseline/after/ and then delta/scripts/ and delta/tests/ at the corresponding paths. Run the periodic-refresh, paper-market-rules and Group A watcher tests there.

- R1: distinguish invalid Linux directory mode (refuse before writes) from a publication error after preflight (attempt all nine; eight can publish; terminal failure). Check actual Linux identities and unchanged database access restrictions.
- R2: a failed refresh with a persisted, published failure count must remain visibly unsuccessful without a terminal page. Check the watcher threshold at failures one and two; a missing receipt or failed publication must not be treated as a completed monitoring cycle.

The old reviewer probes encode parts of the former implementation (some expect exceptions or calculate an exit code themselves). Verify the actual runner and main return value, not those assumptions. Author tests are not independent acceptance. No installation, deployment, scheduling or trading is requested.
