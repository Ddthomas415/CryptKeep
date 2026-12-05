# Group B operational roster: what exists, what is missing (BA-66; queue Q38; 2026-11-15T20:2xZ; read-only)

Spec section 4 (frozen 2026-10-31) defines Group B; the runtime side was built 2026-11-13 (`group_b_slots_20261113`,
606 synthetic tests, default-off). Nothing under `services/control/` knows Group B: `render_group_a_policy` hard-codes
3 strategies × 3 assets, and `render_group_a_account_units` the same nine accounts. This note lists what a Group B
roster needs so the task card is complete when the owner approves Group B; it proposes nothing be built now.

| Need | Group A today | Group B difference | Where it goes |
|---|---|---|---|
| Accounts | 9 fixed: `<strategy>-<asset>` | 9 = 3 strategies × 3 **slots** (`<strategy>-slot<1-3>`); the coin changes weekly, the account does not | policy renderer: second roster or a `group` parameter; unit names `cbp-group-b-<release>-<strategy>-slot<n>-{strategy,paper}` |
| Symbols env | `CBP_COMPONENT_SYMBOLS=<ASSET>/USD` fixed in the unit | the runner reads its symbol from the slot state (`resolve_slot`), not from env; `symbols` in the profile must list the slot's configured fallback (one symbol) and `group_b_selection {policy, slot, directory}` | account units: no symbol env, or a placeholder the runner ignores — needs a decision; the publisher must publish **all 25 universe coins** (MARKETS is BTC/ETH/SOL today → publisher change) |
| Quote publisher | 3 markets | up to 25 Coinbase USD pairs every 2 s (BA-68 worsens: 25 sequential `fetch_ticker` calls cannot fit a 5 s freshness budget → `fetch_tickers` batch call is required, not optional) | `group_a_quote_publisher.MARKETS`; `system_status_publisher.fetch_status` |
| Market-rules refresh | 3 symbols fixed | the selected + still-held coin per slot each run (refresh spec section 2 already covers it; `_paper_target` already validates Group B scope) | refresh service reads slot state |
| Weekly ranking job | none | `scripts.research.build_group_b_weekly_selection` Monday 00:05 UTC as its own unit + timer, writing the dated slot file to the directory the accounts read; the BA-51 record-only fix (producer identity) first | new support unit `…-selection.timer`; never imported by the runner (spec) |
| Stop roster / R2 | 21 + 21 | +18 account units, +1 selection unit, +18/+1 failure instances; one target per group or one combined target (F10 must stop both) | policy renderer |
| Watcher | 9 account scopes | +9 scopes; `selection_refused` rule (watcher coverage note) | `_account_names`, `_ACCOUNT_RULES` |
| Capacity | 9 accounts, 54-58 GiB design | ×2 journals (109-116 GiB design; 19 GiB with C+B) and memory (spec: "Codex measures memory with Group A") | BA-59 route must be decided before Group B |
| Tests | ED-002 16-account integration (runner side) | BA-54 end-to-end rotation (design written); policy/unit tests for the second roster | `integration_test_drafts_20261115/ba54_group_b_end_to_end_design.md` |

Order of work when approved: BA-51 fix → policy renderer with a group parameter + tests → publisher batch fetch
(25 markets) → selection unit/timer → refresh covers slots → watcher scopes → BA-54 end-to-end → commissioning rows
for Group B (F1-F11 repeated on one Group B slot). Capacity decision (BA-59) precedes all of it.

## T8 renderer spec (queue Q64; 2026-11-16T08:1xZ) — ready for a card when BA-66 is scheduled
Signature: `render_group_b_policy(release: str) -> GroupBPolicy` in `services/control/group_b_systemd_policy.py`,
same dataclass shape as `GroupAPolicy` (target, services, failure_services, stop_argv, files); shared helpers
factored out of `group_a_systemd_policy.py` only if the Group A rendered bytes stay identical (test: Group A
`files` unchanged before/after, hash-compared).
Roster: prefix `cbp-group-b-<release>`; accounts `<strategy>-slot<n>` for the three strategies × slots 1-3 =
nine; components `strategy`, `paper` → 18 account units; support `selection` (the weekly ranking job, Monday
00:05 UTC timer, `Persistent=true`, runs `scripts.research.build_group_b_weekly_selection --inputs <ranking inputs
file produced by the collector> --rank-at <Monday 00:05Z> --previous <last artifact> --output-directory
<selection dir>`), plus `rules-refresh` (T1 instance covering slot symbols), and **no second publisher**: Group B
reads the Group A publisher's snapshot directory extended to the 25-market universe (T3 batch fetch is the
prerequisite; `MARKETS` becomes the universe when Group B is enabled). Failure instances and `stop_argv` as Group A.
Drop-ins identical to Group A (T2's BA-65/70/71 outcomes inherited).
Account units (`render_group_b_account_units`): same fragment as Group A except `CBP_COMPONENT_SYMBOLS` is omitted
(the runner takes its symbol from slot state; the profile's `symbols` holds the slot's fallback), and
`AssertPathExists=<selection dir>` is added so a slot cannot start without a published selection directory.
Profiles: nine `group_b/<strategy>-slot<n>.yaml` with `group_b_selection: {policy: group_b_weekly_v1, slot: n,
directory: <selection dir>}`; all other keys equal to the Group A profile (hash-diff test: only the three keys differ).
Watcher: `_account_names` returns both rosters; `selection_refused` rule (watcher coverage note) reads slot state.
Tests: A9 draft + A1-A7 parametrised over both groups; account-units roster/paths-disjoint tests mirrored;
profile hash-diff; selection timer text. Capacity: BA-59 route decided first (×2 journals).
