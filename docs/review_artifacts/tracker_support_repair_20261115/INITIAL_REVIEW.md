# Initial source review and correction receipt

Bot relation: STANDALONE; runtime configuration not checked.

SHOWN: separate reviewer Nash (01a1cee8-b4ec-7343-9992-b771df07aba1) returned BLOCKED at
2026-11-15T14:00:51Z against initial manifest b1cbd27f86ca1e8df7685e97916d13a39a45af1ee9743fe16c95edd97f37c8c8.
The initial sources, tests and manifest are preserved byte-for-byte under initial_review/.

The reviewer independently ran 50 tests (50 passed, 0.47s), checked all 16 pins, then reproduced:

1. A missing October26 execution could select the older October19 wallet as a complete November2 baseline.
   Author had raised the possible reverse-lineage gap; Nash supplied independent reproduction.
2. The producer's whole-second timestamp could hide an actual receipt 0.5s past the 48h deadline and grant
   RECONSTRUCTED/VALID_DATA_QUALITY. At 24h+0.5s it instead refused a producer-consistent reconstruction flag.
3. The union output whitelist allowed a marks row's unvalidated cash_after payload into the report.

SHOWN author regression run after review, before correction: four failing cases, 50 deselected, 0.27s.
Command is the README common test command plus
`-k 'missing_prior_execution or producer_precision or whitelist_is_ledger_specific'`.

Correction (self-checked, awaiting delta review): require every existing decision with execution date before A
to have its execution; exclude A's still-pending execution. Emit per-ledger validated fields only. Validate
receipt-time metadata against its representable precision interval and refuse deadline-side ambiguity.
The precision interval includes one microsecond of float-to-datetime rounding uncertainty. No thresholds,
recorded timestamps, producer code or primary data were changed. Whole-second records at exactly 24h or 48h
are not exact clocks: the initial equality tests were corrected to require explicit ambiguity, not favorable
classification. This is a helper limitation, not an automatic decision to invalidate or alter the study.

SHOWN final author verification: 58 passed in 0.51s. Added four producer-shaped two-second-before/after controls
still classify as ON_TIME/RECONSTRUCTED/RECONSTRUCTED/MISSING. Initial 50-case pass was insufficient;
it did not cover the three defects above. Original saved CLI outputs remain historical initial-repair outputs,
not executions of the revised source. Current saved-data behavior is checked by the final test suite.

No actual tracker run, new-window baseline, scheduler proof, strategy replay, account access or economic
acceptance. R10 remains STOPPED. What could overturn this repair: new counterexamples or changed pinned files.

What do I know that could change the owner's decision that I have not yet said?
A timestamp can be internally consistent yet too coarse to prove which side of a deadline it falls on;
the helper must report that limitation rather than award a favorable classification.
