# T3 R1 delta re-review (Claude, Stream B)

**Verdict (source only): R1 CLOSED; T3 ACCEPTED for `t3.patch` fd91b0178196e9d6f64b040fa1eb6e57312448edfea3e1ae54d6648f7d2ecaa4 followed by
`r1/r1.patch` 0cc6b1f376f5224d72f83b15f7987c415ec3599bebfb10e3dd3da5bac9880444 on a167d88c6.** Not host acceptance, merge or commissioning.
Run 2026-11-22T01:13Z to 01:16Z (UTC), disposable cloud Linux workspace, non-root, fake exchanges only. Original logging receipt not rerun
(per request). No implementation edits, host, external services, merge or deployment.

## Inputs (SHOWN)
`r1/SHA256SUMS` 3/3 OK; `t3.patch` hash re-checked. Fresh tree from the 14,634 verified a167d88c6 blobs; `t3.patch` then `r1.patch`
applied cleanly. Resulting `system_status_publisher.py` sha256 cd5c7b8c69105064f7a575a4432501a2a0deb58d85ed919dae084e3b399e8cd4 differs from the original patched file only by R1's four hunks
(an `allow_fallback` flag replaces `break`; when it is off, rows missing from the batch are skipped without a request).

## R1 probe, reproduced and extended (`r1_probe.py`, output in `r1_probe_output.txt`)
| Case | Original patch | Patch + R1 |
|---|---|---|
| A: BTC absent from batch, its fallback raises `RequestTimeout` | nothing published | ETH, SOL published |
| B: same with `BadSymbol` | nothing published | ETH, SOL published |
| F: no extra request (BTC and ETH absent, BTC fallback fails) | nothing published | SOL published; calls = one batch + one BTC single; **no ETH request** |
| G: batch timestamps preserved (batch costs 1.0 s, failing fallback 1.5 s) | nothing published | ETH, SOL `ts_ms` = batch start (offset 0.0 s), snapshot `ts_ms` = batch start; not re-stamped after the failure |
| H: client recycling (one session, two polls; failure in poll 1 only) | poll 1 empty, poll 2 all three | poll 1 ETH+SOL, poll 2 all three; client 1 closed at the failure, client 2 built for poll 2, no call on a closed client, both closed at session end |

## Tests (SHOWN)
| Run | Result |
|---|---|
| R1's tests on the original patch | 4 failed (both errors × both availability sets), 7 passed; matches Codex `red.xml` (4 failed) |
| R1 tree: `test_t3_publisher_failures`, `test_group_a_quote_publisher`, `test_tick_publisher_runtime`, `test_paper_snapshot_quote` | 76 passed; matches Codex `green.xml` (76) |
| Regression, the same 30 files as the original review | 677 passed; identical to base a167d88c6 |

## Notes (no change required)
- A market still missing after a failed fallback is not retried that poll (by design: no fan-out); it returns on the next poll.
- When other rows succeed, the venue status reads `ok: true` and the failed fallback's reason is not recorded there. Same as base.
- Unchanged from the original review's "Not verified": real Coinbase batch and 429 behaviour, real latency, journald volume, systemd,
  and the shared `render_group_a_policy` text after T1/T2/T3 integration.
