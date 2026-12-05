# R3 cutoff evaluator delta (offline only)

Bot relation: BOT_RULES. No host or runtime configuration inspection.
Base R3 SHA256SUMS: 5f424098e2f713f35fbacea8a28d206f0e0a67cc58b3f275baefedd84323a982.
Acceptance Freeze SHA256: 710240d920d5338643679b53b1b78b87bc135142f50f5dcc08a2d2d281430fa5.
This is a review delta, not a replacement deployment bundle.

The evaluator returns PASS only for complete shutdown evidence: observed
scheduled timer trigger, the dedicated stop service's successful bounded
execution, distinct timer and action journals, baseline services stopping
during the execution, two clean quiescence samples, and no reported
intervention. Data that are missing, denied, late or uncertain return FAIL.
No synthetic job-causation fields are required or trusted. Every verdict
reports "issuer: by procedure, not technically attributed." An evaluator
PASS does not accept the whole drill. Frozen window, effective scope and
permissions, clock/no-sleep, pre-arm and supervised launch remain
separate host evidence.

Verification: shasum -a 256 -c SHA256SUMS and python3 -B -m unittest -q.
The positive regression fails on original R3 and passes on this delta.
Fixtures do not exercise the systemd manager or journal.

The collector is unchanged and not cleared for host use. Two independent
compatibility problems were confirmed by comparing with systemd v255's
source and exercising the collector/parser with its output shapes:

- sample() indexes ControlGroup for every unit, but systemd v255 exposes
  no cgroup interface for .target or .timer. The baseline raises KeyError.
  Source: https://github.com/systemd/systemd/blob/v255/src/core/dbus.c#L519-L530
- The timer's LastTriggerUSecMonotonic is formatted by the generic USec
  property printer as a timespan, while the evaluator requires lossless
  integer microseconds. No real timer result was collected.
  Sources: https://github.com/systemd/systemd/blob/v255/src/core/dbus-timer.c#L105
  and https://github.com/systemd/systemd/blob/v255/src/shared/bus-print-properties.c#L99-L104

Neither problem changes the frozen criteria. Fixing collection requires
authority beyond this evaluator-only change. No units, stop operands,
privileges, date, rollout procedures or trading state changed.
READY_FOR_INDEPENDENT_REVIEW for the evaluator delta; no operational PASS.

What do I know that could change the owner's decision that I have not yet said?
Installing now would not make the unchanged collector produce the required evidence.
