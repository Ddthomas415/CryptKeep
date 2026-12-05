# Single-account smoke cutoff: offline review only

Base 109177b0d plus accepted smoke.patch f4ef67d5. Additive cutoff.patch:
2b871457e7cb2b7a86ce52edc03d694ee239627e37efcfda81c710706e3d2f2f.
No controller, watcher, install, new privilege grant or runtime invocation.
The eight definitions are an overlay to the six accepted units, not a standalone target.

Freeze one UTC earliest-start time, release identifier and rendered bytes. The timer must
already be armed before activating any smoke unit: Requisite does not pull it in.
Never start before the anchor, reuse an elapsed window, re-anchor after an interruption,
or treat a late start as entitlement to a full 24 hours. Fire at anchor + 23h58m.
Two minutes is a shutdown margin, not a guarantee against a stalled host, clock change,
suspend, manager delay, or authorization failure. Persistent catch-up is not on-time shutdown.

Launch remains held until a separately authorized host test verifies trustworthy UTC, no sleep,
exact effective overlay and unit roster, armed/waiting timer and its NextElapse in the future,
and successful **noninteractive** stop by this dedicated service identity on only those six units.
Existing full-group stop permissions are not smoke permissions. Do not grant privileges as part
of this review. If the smoke-only grant is absent, report it, do not use root as a fallback.
No restart after an elapsed deadline or missed cutoff. Do not assume a timer firing, service
success or client timeout establishes quiescence. Use the R1 procedure; save the cutoff timer
and action journal/result separately. Preserve and report denied, late or uncertain stops.
Automatic cutoff does not supply five-minute monitoring, failure alerts or final evidence capture.

Self-check: all six new tests failed on the smoke-only base (renderer absent); all passed
afterward. With smoke and refresh regression cases: 13 passed, 1 Linux UID fixture skipped.
These are generated-text and offline logic tests, not Linux manager, clock or authorization tests.
Independent reviewer: check activation/ordering, stop scope, absolute deadline, failures and
whether another unit can bypass the arming precondition. No installations, host or services.
