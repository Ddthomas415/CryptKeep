# R3 timer and roster evidence retention: review delta only

Bot relation: BOT_RULES. Offline only. The host and runtime configuration
were not inspected. This does not authorize staging, arming or starting.

## Bound inputs

| Input | SHA-256 of file or SHA256SUMS |
| --- | --- |
| ../ACCEPTANCE_FREEZE_20261127.md | 710240d920d5338643679b53b1b78b87bc135142f50f5dcc08a2d2d281430fa5 |
| ../drill_sm261129d01_r3/SHA256SUMS | 5f424098e2f713f35fbacea8a28d206f0e0a67cc58b3f275baefedd84323a982 |
| ../drill_sm261129d01_r3_collector/SHA256SUMS (Claude review base) | ff7a25e955a2a1926ae38c9c4d542e62fbd617ffabadd081c8ba119fbf407578 |
| ../automated_supervision_a1_item_e_r2/SHA256SUMS (unchanged) | fd64788615d9fa43a8321058272557d2e9a7c4c0cd2382d8ab493d5da846c41b |

## Scope

Systemd 255 garbage-collects an inactive unit if it has no remaining
references. The one-shot cutoff timer explicitly becomes inactive because
RemainAfterElapse=no. The cutoff service and inactive drill roster can
likewise lose manager state when no active dependency still retains them.
This applies to the timestamps the already-frozen evaluator reads after
the cutoff, in particular those of the three long-running services.
It does not mean that every unit will always be collected instantly.

For the watch only, the observer uses one live local sd-bus connection to
reference exactly the cutoff timer, its service and six simulation units.
This defers manager garbage collection without keeping any unit active,
changing a grant, modifying a file or launching, stopping or queuing a job.
The observer captures the waiting timer's InvocationID before the cutoff,
then reads the original monotonic trigger and checks the same invocation.
The two quiescence samples still read native timestamps and cgroups. No
timestamp is inferred or manufactured. The references are released by
closing the connection on success or failure, and do not outlive process
exit. Authorization remains noninteractive; a denied reference or missing
host library means partial evidence, not a fallback or a new grant.
The existing observer execution identity is unchanged.

Sources (systemd v255):

- https://www.freedesktop.org/software/systemd/man/255/systemd.timer.html#RemainAfterElapse=
- https://www.freedesktop.org/software/systemd/man/255/systemd.unit.html#Unit%20Garbage%20Collection
- https://github.com/systemd/systemd/blob/v255/src/core/unit.c#L425-L467
- https://github.com/systemd/systemd/blob/v255/src/core/dbus-unit.c#L585-L609

## Checks and Claude handoff

Both primary regressions failed on ff7a25e9: a fast stop lost the elapsed
timer, and the alternate fixture lost all six terminal timestamps. On this
revision all 34 focused tests pass: python3 -B -m unittest -q.
Verify the four files plus this document with shasum -a 256 -c SHA256SUMS.
evaluate(), the CLI verdict, baseline helpers, units and policy are
unchanged. Fixtures mock both the bus and garbage collection; intended
host library, permission, clocks and manager behavior remain unverified.

Claude: verify this fix and its tests only against ff7a25e9 and the frozen
criteria. Do not reopen the whole R3 path or item E, make changes, or
access the host. One verdict and genuine remaining blockers only.
READY_FOR_INDEPENDENT_REVIEW. Server staging remains separately gated.

What do I know that could change the owner's decision that I have not yet said?
This mechanism preserves evidence in the simulated path; it is not a
demonstration that the actual cutoff stopped the six processes.
