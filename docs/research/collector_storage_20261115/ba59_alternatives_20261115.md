# BA-59: decision-journal capacity — measured comparison of the alternatives (owner request 2026-11-15)

Status: analysis for decision; nothing changed, compressed or deleted. Formal commissioning blocker: yes (pack criterion
"26-week disk under 60%", readiness blocker #8). Measurements below are on the one real capture stream in the repo,
`docs/review_artifacts/paper_simulation_r6r9_20261103/offline_cli_demo_corrected/runner_decisions/.../*.jsonl`
(3 records, 6,163-6,172 B each, Codex's corrected offline CLI demo), plus the Codex capacity model's per-record means
(6,457-6,606 B for `public_ohlcv_1h`). Scenario held fixed from the model: 9 accounts x 15 s loops x 182 days =
9,434,880 records; 18 accounts double it. The smoke run must replace the per-record constant with a server measurement
(Codex action, section 5).

## 1. What a record is made of (measured, 6,172 B)
| Part | Bytes | Share | Note |
|---|---|---|---|
| `payload.ohlcv` layout | 3,597 | 59% | 64 x `{"complete":true,"index":i,"timestamp":ts}` references + 1 forming row. Completed bars themselves are already content-addressed (CAS `completed_bar` objects, stored once) and the ordered list of their hashes is **already stored once** as the `completed_prefix` CAS object whose hash is `payload.completed_prefix_sha256`. The per-loop layout is therefore redundant with that object except for the forming row. |
| `exit_inputs` + `decision` + `signal` | 1,476 | 24% | genuine per-loop state |
| identities (account, code, commit, prefix, settings hashes) | ~310 | 5% | repeated every record |
| rest | ~790 | 12% | |
Between consecutive records 4,014 of 6,082 payload bytes are identical (17 top-level fields including `ohlcv`).

## 2. Alternatives, measured where possible
| Option | Per record | 9 accounts / 26 w | 18 accounts | Preserves audit + replay? | Code change | Operational risk |
|---|---|---|---|---|---|---|
| 0. As designed | 6,172-6,606 B | **54-58 GiB** | 109-116 GiB | yes | none | fails criterion ~3x (33.46 GB free) |
| A. Larger disk/volume | same | same | same | yes | none | Hetzner volume resize or attached volume; cost; still writes 5-6 GB/week of mostly redundant bytes; backups (R6 role) double it |
| B. Per-record gzip at write | 1,480 B measured (4.17x) | **13.0 GiB** | 26 GiB | yes, if the reader decompresses per line (append-only `.jsonl.gz` member per record or framed records) | writer + reader + hash-over-plaintext discipline (envelope sha256 stays on the decoded payload) | moderate: a torn write in a compressed frame loses that record; needs the existing fsync policy carried over |
| C. Layout → prefix reference ("full window on change + per-loop delta", spec R6 wording) | 2,811 B measured (layout replaced by `{completed_prefix_sha256, first_ts, completed_count, forming}`) | **24.6 GiB** | 49 GiB | yes: the full completed window is reconstructed from the `completed_prefix` CAS object, which every record already names; replay code must dereference it (it already stores it) | capture writer (one function, `signal_input_capture.py` 668-679) + replay reader + the `replay_matches` test | low: no compression framing; CAS object must be guaranteed present before the record is appended (it is written first today) |
| C + B | 1,077 B measured | **9.5 GiB** | 19 GiB | yes | both above | as B |
| D. Monthly archive compression (batched xz 9.7x / gzip 8.9x measured on the stream) | live month uncompressed | archived months ~5.6-6.1 GiB total; live month 9 GiB (9 acc) | 2x | yes if replay can read archives (reader opens `.jsonl.xz`) and the archive is hash-verified and restore-tested (R10 backup role) | archiver job + reader | moderate: an archive step that runs on the server is a new unit with delete-after-verify semantics; must never delete before verifying the archive hash and a sample replay |
| E. Loop 15 s → 60 s | same bytes, 1/4 records | 13.5-14.5 GiB | 27-29 GiB | yes | config only | changes the experiment's decision cadence (a spec parameter, not a storage decision); the model's own caveat: R1 blocked turns skip sleep, so the real rate can exceed nominal at any interval |

## 3. Recommendation for the decision (owner chooses)
C is the change the spec already describes and is the cheapest that keeps every record self-describing: 54 → 25 GiB
(9 accounts), inside 60% of the current disk only if nothing else grows — it is not enough alone for 18 accounts or
for CAS + backups + ledgers. C + B (9.5 GiB) or C + D (live 4 GiB + archives ~3 GiB) fits comfortably; A is the only
option with no code change and should be priced regardless, because backups double whatever is kept. E is an
experiment-design decision, not a storage fix. Compressing or rewriting the existing historical journals is not
proposed.

## 4. Replay dependencies (what must stay true under any option)
1. The envelope `sha256` is computed over the plaintext payload; compression must sit below it.
2. `completed_prefix_sha256` → CAS object → `bar_refs` → `completed_bar` objects: all three object types must be in the
   backup set (CAS directory `signal_inputs/` or the shared object dir).
3. `replay_matches` (capacity model: 366/366) is the regression test; it must be re-run on the new format with the
   same corrected synthetic hours and reach 100%.
4. Archive reads must be hash-verified before replay uses them (R10 "backup restored" test).

## 5. Codex measurement task (smoke run)
Record, per account, over 24 h at the production loop interval: records written, bytes appended to `runner_decisions`,
bytes added to `signal_inputs` (CAS), bytes of ledgers/status/logs, loops where R1 skipped sleep (actual record rate),
and `df` before/after. Report bytes per record and per account-day; recompute the 26-week projection from those
numbers and attach it to the commissioning pack step 1 row "disk".
