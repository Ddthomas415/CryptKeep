# Single-account smoke composition: independent review (Claude, Stream B)

**Verdict (source only): ACCEPTED_WITH_RISK for `smoke.patch` sha256 f4ef67d57637e180662a60a04666c3bb904ea174b66f3f332784f3b6bfb68023
on 109177b0d.** The six-unit graph, BTC-only scope and unchanged full group are verified offline. The risks below are operational
(stop path, scope versus the milestone) and need procedure or an owner decision before the run. Not host acceptance, provisioning or startup.
Review ran 2026-11-23T01:46Z to 01:54Z (UTC), disposable cloud Linux workspace, non-root, temporary directories only. No host,
services, external calls, installs, merge or startup.

## Base and inputs (SHOWN)
- `109177b0d` is a local commit on `codex/t1-t4-reviewed-20261122`, parent a167d88c6. Its 48 source files are byte-identical (git blob
  ids) to Claude's accepted integration tree (`integrated.patch` de227db9); the other three files are Claude's integration review
  (blob matches), `integrated.patch` (de227db9…) and the work log.
- `smoke.patch` hash matches the handoff. Both pre-image blobs match 109177b0d; applies cleanly.

## Six-unit graph (rendered for `smoke001`, `smoke_render_smoke001.txt`)
| Unit | Key settings |
|---|---|
| `cbp-smoke-<r>.target` | `Wants=` strategy, paper, publisher, timer; `JobTimeoutSec=40s`; no `[Install]` |
| `…-breakout-default-btc-strategy.service` / `…-paper.service` | `PartOf` target, `JobTimeoutSec=40s`; `CBP_COMPONENT_SYMBOLS=BTC/USD`; `ReadWritePaths` = the BTC account dir only; snapshot bound read-only; `Restart=no`, `TimeoutStopSec=20s` |
| `…-publisher.service` | as above plus `LogRateLimit*` in `[Service]`; publishes BTC, ETH, SOL (public GETs; existing multi-market publisher retained) |
| `…-rules-refresh.timer` | `PartOf` target; `OnActiveSec=2min`, `OnUnitActiveSec=2h`; no `RandomizedDelaySec`, no `Persistent` |
| `…-rules-refresh.service` | oneshot; `PartOf`+`Requisite`+`After` target; `ReadWritePaths` = support flock + BTC `data` and `runtime/status` only; `TimeoutStartSec=90s`, `TimeoutStopSec=20s`; argv ends `--smoke-btc` |
Closed graph: every unit reference resolves inside the six files; no `cbp-group-a-` name, no other account, no `[Install]`, no
`OnFailure`, no `Restart=` other than `no`. Stop budget per service 40 + 20 = 60 s.

## BTC-only refresh and account effects (`smoke_probe.py`, real temporary state)
| Case | Base 109177b0d | Patched |
|---|---|---|
| Smoke mode, all nine account dirs present | n/a | only `breakout-default-btc` refreshed; one fetch `BTC-USD`; only the BTC dir and `support/` change |
| Smoke mode, BTC dir missing | n/a | refused (`existing_state_directory_required`) before any fetch; nothing changes; `main()` returns 1 |
| Full mode, nine accounts | 9 ok, 9 fetches, 9 dirs + support change | identical |
| Full-group composition, 3 releases × 2 users | digest b147458e… | identical digest |

## Tests (SHOWN)
Union of all T1-T4 selections plus the smoke tests: base 1,815 passed / 3 failed / 3 skipped; patched 1,818 / 3 / 3; no status change on
the 1,821 common tests; the 3 new smoke tests pass; the same 3 pre-existing failures. Codex `smoke.xml` (74 tests): all in this run, no
disagreement. T2 combined-stop test run against each tree's own renderer.

## Findings
- **F1 (MEDIUM, before the run): the T2 stop path does not reach the smoke units.** `render_group_a_policy("smoke001").stop_argv` names
  46 `cbp-group-a-smoke001-*` units and no `cbp-smoke-*` unit. `op.py stop-everything` discovers the release directory under
  `/srv/cryptkeep/state/`, so it will report `stop_failed` (exit 2) for the smoke release while the smoke units keep running (by code;
  not run). The smoke stops only with `systemctl stop cbp-smoke-<release>.target` (`PartOf` stops the other five). Owner decision:
  accept a manual stop command for the smoke, documented in the run procedure, or extend the controller to the smoke prefix.
- **F2 (MEDIUM, scope versus milestone):** no watcher, no restarts, no failure hooks. This meets the owner-approved smoke ("ONE controlled
  single-account 24-hour paper smoke run") and the evidence template's pass criteria (replay, reconciliation, refresh, restarts, capacity).
  It cannot produce the milestone's watcher evidence (template item 7) or rows 7-8 (stop propagation B1/B3/B4, restart F1/F3); those
  move to the full-group commissioning. Nothing alerts during the run: refresh failures (exit 0 at the first failure, T1 R2) and stale
  quotes are visible only in status files and the journal. With `Restart=no`, "zero restarts" is met by construction: the operator
  must check every unit's `ActiveState` through the run instead.
- **F3 (LOW, procedure):** the evidence template's commands use `cbp-group-a-*` (items 1 and 8); this run needs `cbp-smoke-*`.
- **F4 (LOW, procedure):** `render_smoke` accepts any valid release string; nothing prevents reusing a full-group release, which would
  share `/srv/cryptkeep/state/<release>` paths. The docstring requires a fresh release; procedure only.

## Systemd timing and isolation assumptions (not verified on a host)
- First refresh about 2 min after the timer starts (`OnActiveSec`), then every 2 h after each run; the market-rules cache must be
  provisioned before start or sized BUYs refuse until then. Without `Persistent`, a host outage is not caught up (no boot start here).
- The refresh service has no `JobTimeoutSec`; its run is bounded by `TimeoutStartSec=90s`.
- All units run as the same `cbp-ga-*` service user as the full group; the refresh status directory still needs the release-specific
  group with mode 2750 and the traversal layout from the T1 review.
- Effective unit loading, polkit, real timer firing and stop duration are host evidence.
