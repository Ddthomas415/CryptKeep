# T4 strict paper profile: independent review (Claude, Stream B)

**Verdict (source only): ACCEPTED for `t4.patch` sha256 dcbc36c2cba3fd868360341b110c9b110bf9f6eef6509c4a14439069f485a53e on a167d88c6.**
Not host acceptance, provisioning, merge or commissioning. Review ran 2026-11-22T01:32Z to 01:38Z (UTC), disposable cloud Linux
workspace, non-root, temporary state directories only. No operational changes, accounts, host, merge or trading.

## Inputs (SHOWN)
Packet `SHA256SUMS` 5/5 OK. Fresh tree from the 14,634 verified a167d88c6 blobs; all 6 modified files' pre-image blob ids match; the new
`tests/test_t4_required_profile.py` is absent at base; applies cleanly.

## Task card
| Card item | Evidence | Status |
|---|---|---|
| `paper_engine._cfg` strict; no `initialize_account` on failure | `_cfg` now uses `load_required_paper_profile()` (strict + file required); profile loaded **before** `PaperTradingSQLite()` | SHOWN |
| `paper_runner.run_forever` strict | profile loaded first, before `ensure_dirs` and the lock; engine failure after the lock releases it | SHOWN |
| Unit exits non-zero | real `scripts/run_paper_engine.py run` with a corrupt profile: exit 1, `ConfigLoadError`, no DB, no lock (`entrypoint_probe_output.txt`) | SHOWN |
| Missing file must still raise | `FileNotFoundError` → `config_load_failed:…:missing` only when `require_file`; legacy `load_user_yaml()` callers still get `{}` | SHOWN |
| Kernel pre-check: choose and record | fail-closed chosen: exception → `(False, "kernel_check_failed:<type>")`, type name only; `--skip-kernel-check` unchanged | SHOWN |

## Failure matrix on real temporary state (`startup_state_probe.py`; each case a fresh interpreter, files checked on disk)
| Profile | Base a167d88c6 | Patched |
|---|---|---|
| missing / corrupt / list / empty, engine | **ledger created with defaults (10000 USDT)** | `ConfigLoadError` (`missing`, `ParserError`, `not_mapping`, `not_mapping`); no DB |
| same four, runner | **runner starts**: DB, status and lock present after 8 s | `ConfigLoadError`; no DB, no lock |
| valid (USD 1234), engine | account initialised 1234 USD | same |
| valid, runner | running status, lock held, clean stop releases lock | same |
| valid profile, engine fails after lock | **stale lock left** | lock released, exception propagates |
Kernel pre-check (patched, temporary stage store): no record → allowed `stage:paper` (a fresh Group A account starts); `safe_degraded`
→ blocked; unknown stage value → `kernel_check_failed:ValueError`; corrupt record → read as paper (pre-existing `load_stage`
behaviour, recorded in `docs/research/capped_live_gate_scope_review_20261005.md`; outside T4).

## Tests and the three failures (SHOWN)
| Run | Base | Patched |
|---|---|---|
| Registered selection: 48 files from the regression-map grep + Claude's T4 draft (patched adds the new test file) | 862 passed, 3 failed | 872 passed, 3 failed; matches Codex `t4-final.xml` |
| Status changes on the 865 common tests | — | none |
- `test_paper_runner_decide_order::test_allowed_reaches_submit` and `test_paper_strategy_journal_flow::test_queued_strategy_intent_becomes_journaled_paper_fill`:
  identical on base and patched, and the same two identities as the archived `base_counts_a167d88c6/t4.xml` (BA-73). Not T4.
- Claude's draft `test_t4_paper_engine_refuses_corrupt_profile_without_initialising_ledger`: on base "DID NOT RAISE ConfigLoadError"
  (genuine fail-before); on patched it raises `ConfigLoadError` from the **reloaded** `config_editor`, which the draft's
  `pytest.raises` does not match because the draft imported the class before reloading. **Draft defect (Claude's), confirmed.**
  Codex's diagnostic copy, which catches the reloaded class: base fails ("DID NOT RAISE"), patched passes.

## Notes (no change required for source acceptance)
- **N1 (LOW, scope wording):** README says legacy callers do not opt in. That holds for direct `load_user_yaml()` callers, but every
  `PaperEngine()` is now strict, including `PaperEngineAdapter` reached through `intent_executor` in paper mode. A legacy paper-mode
  executor without `user.yaml` now fails closed. Consistent with the card (strictness lives in `_cfg`).
- **N2 (LOW):** fail-closed kernel pre-check means a stage-store exception (unknown stage value, `mkdir` failure under the state dir)
  now blocks the strategy runner. Group A units have `ReadWritePaths` on their state dir, so the normal path is allowed (probe).
- **N3:** profile field values (cash, currency, risk) are not validated; a valid mapping uses defaults. Stated by the author; not in the card.
- Pre-existing, outside T4: a failure in `IntentQueueSQLite()` or `TradeJournalSQLite()` after the lock is not covered by the new release.

## Not verified (named)
Host provisioning of each account's `user.yaml` and permissions, systemd exit handling, boot behaviour, and T1-T4 integration.
