# Repository security audit (owner request 2026-11-15; priority item: `.env.docker`)

Method: local git and file checks only; no credential value was printed, copied or transmitted; files on the
no-read list (`.env`, `.env.private.local`, `config/user.yaml`, `.browser-*`) were checked by name, size and ignore
status only. Historical blobs were scanned by `blobscan_tool.py` (regex over every blob <= 256 KiB in every ref,
20,911 of 22,413 blobs; output is object ids and key names only). Checked at 2026-11-15T19:20-19:28Z on HEAD a167d88c6,
branch backup/2026-10-31. Prior record: OV-01 (PROJECT_STATE, 2026-10-31) already named the tracked `.env.docker`;
this audit resolves what it contains.

## 1. `.env.docker` — resolved: NOT a credential exposure (CONFIRMED)
| Question | Answer | Evidence |
|---|---|---|
| First committed | b6476a5b1, 2026-01-22T13:58Z, "baseline snapshot"; the only commit that ever touched it | `git log --follow --diff-filter=A` |
| Where it exists | HEAD and every branch descending from b6476a5b1: 265 local, 273 remote (`origin/master`, `origin/backup/2026-10-31`, all `origin/codex/*`, `origin/fix/*`, `origin/audit/*`) | `git branch -a --contains b6476a5b1` |
| Contents | 24 lines: `CBP_ALLOW_LIVE=0`, three local paths, one `BACKEND_URL`, and **eight credential keys (Binance 2, Coinbase 3, Gate.io 2 + passphrase) all with EMPTY values** | key-name/length classifier, values never read into output |
| Differs from original? | No: byte-identical to b6476a5b1 and the working tree matches HEAD | `git diff --stat b6476a5b1 HEAD -- .env.docker` empty |
| A copy `.safe_apply_tmp/.env.docker` | added b6476a5b1, removed d9ece3598 (2026-02-26); same empty slots | blob scan |
So the file exposed key names and layout, never values. No rotation is required on its account. It still should not be
tracked (section 4), because a future edit on the Mac would commit real values.

## 2. Other tracked or once-tracked credential-bearing files
| File | Status | Finding |
|---|---|---|
| `runtime/config/user.yaml`, `.safe_apply_tmp/runtime/config/user.yaml` | tracked b6476a5b1 → removed 56a9474c9 / d9ece3598 (2026-02-26) | 624-byte blobs; **zero credential-named keys** (key-name scan only; values not read). Trading settings were exposed, not secrets. POTENTIAL (settings), not credential. |
| `config/templates/.env.template`, `*/.env.example` | tracked, intended | placeholder values only (classifier) |
| `.env` (602 B), `.env.private.local` (217 B), `config/user.yaml` (184 B) | on disk, **untracked and ignored** | never in history (all-refs path scan) |
| `.browser-access-token`, `.browser-compose-override.json` | not present on disk today; never tracked | — |

## 3. Secrets in historical commits (all refs, 22 blobs matched patterns)
Every match classified without printing values: placeholders in templates/examples; test fixtures in
`tests/test_backup_artifact_secret_scan.py`, `tests/test_companion_probe_policy.py` (a hyphenated "not a credential"
literal), `tests/test_verify_companion_stack.py` (5 hyphen-separated lowercase words), `tests/test_explain_diagnostics.py`,
`docs/review_artifacts/coinbase_scope_probe_20261029/test_probe.py`, `recovery_copy_20261018/*.json`,
`crypto-trading-ai/frontend/tests/unit/api.live.integration.test.ts` (10 blobs, same placeholder); one false positive in
vendored pip (`attic/.../auth.py`). Provider prefixes (AWS, GitHub PAT, OpenAI `sk-`, Slack, Telegram, Tailscale,
Coinbase CDP key paths, PEM private keys): **no real-format hit anywhere in history.** CONFIRMED: no credential exposure
found by this method. Limits: blobs > 256 KiB (1,502) not scanned; binary blobs skipped; a secret in an unusual format
would not match. GitGuardian runs on the GitHub side (docs/GITHUB_BRANCH_PROTECTION.md) and passed on the 2026-10-07 PR.

## 4. Findings by severity
| ID | Severity | Finding | Confirmed / potential | Remediation (needs owner approval to execute) |
|---|---|---|---|---|
| SEC-01 | MEDIUM | `.env.docker` tracked and not ignored; `.gitignore` has `.env` only, no `.env.*` pattern; `.browser-access-token`, `.browser-compose-override.json`, `config/user.yaml` are ignored by other rules but the env family is not | Confirmed (empty today) | `git rm --cached .env.docker`; add `.env.*`, `!.env.example`, `!.env.template`, `.browser-access-token`, `.browser-compose-override.json` to `.gitignore`; keep a `config/templates/.env.docker.template`. **History rewrite not necessary** (no values ever committed). |
| SEC-02 | MEDIUM | CI supply chain: all 14 workflows pin actions by tag (`@v4`, `@v5`, `softprops/action-gh-release@v2`, `skymatic/code-sign-action@v3.0.1`), none by commit SHA; 10 of 14 workflows have no `permissions:` block (default token scope); `requirements-pinned.txt` pins 82 versions with **0 hashes**, and `release.yml` runs `pip install -r requirements.txt` without `--require-hashes` | Confirmed gap, no exploitation evidence | Pin actions to SHAs; add `permissions: contents: read` to every workflow and widen only in release jobs; generate hashes (`pip-compile --generate-hashes`) and install with `--require-hashes`. Prior record: `codex/supply-chain-policy-guard`, `remediate-supply-chain-audit-findings` (Aug 2026) covered the host, not CI. |
| SEC-03 | LOW | 26 distinct signing/notarization secrets referenced across release workflows (Apple, Windows PFX, keychain passwords); the workflows run on tag push with no environment protection rule visible in the repo | Potential | Move release secrets to a GitHub Environment with required reviewers; confirm which of the 26 are still set (owner, GitHub UI). |
| SEC-04 | LOW | `runtime/config/user.yaml` trading settings were public in history Jan–Feb 2026 (no secrets) | Confirmed, settings only | None required; noted for completeness. |
| SEC-05 | INFO | 382 `tmp_obj_*` files under `.git/objects` (4.0 GB objects dir, 3.44 GiB pack): interrupted object writes from the VM's no-delete mount; harmless but `git gc` cannot run without delete permission | Confirmed | `git gc --prune=now` from the Mac after a commit; approval-gated (deletes). |
| SEC-06 | INFO | Logging: no `log/print` call in `services/`, `scripts/`, `dashboard/` passes a credential-named variable unmasked (grep over `api_key|api_secret|passphrase|secret_key|private_key`) | Confirmed by grep (not by execution) | None. Codex's `services/audit/backup_artifact_secret_scan.py` covers backups. |
| SEC-07 | INFO | Defaults: `.env.docker` ships `CBP_ALLOW_LIVE=0`; the template's live-arming keys default off (earlier audit BA-1x live-guard rows) | Confirmed | None. |

Prior records (added 2026-11-16, Q54): `docs/SUPPLY_CHAIN_RELEASE_POLICY.md` (2026-07-10) already lists "no hash-locked `--require-hashes` install path" and "no dependency vulnerability audit as a required gate" as UNVERIFIED, with `scripts/check_supply_chain.py` (`make` targets 342-349) verifying exact pins and an optional `pip-audit` lane; its paper-phase policy says pinned dependencies are sufficient and hash locking belongs to the capped-live packet. SEC-02 therefore restates a known, deliberately deferred gap plus two items that policy does not mention (SHA-pinned actions, `permissions:` blocks). `docs/GITHUB_BRANCH_PROTECTION.md` covers the GitHub-side settings this audit excluded; `docs/SERVER_SECRETS_ROTATION_MODEL.md` is the rotation model SEC-01 would feed. SEC-02's severity stays MEDIUM only for the two unlisted items; the hash-lock part is ACCEPTED-RISK for the paper phase per that policy.

Scope exclusions: GitHub-side settings (branch protection, secret scanning alerts, environment rules) were not read;
the server's `/etc`, systemd credentials and keyring were not touched; blobs over 256 KiB not scanned.

## 5. Exact remediation steps for SEC-01 (prepared, not executed)
```
GIT_OPTIONAL_LOCKS=0 git rm --cached .env.docker
cp .env.docker config/templates/.env.docker.template          # same empty slots, tracked
printf '%s\n' '.env.*' '!.env.example' '!.env.template' '!*.env.template' '.browser-access-token' '.browser-compose-override.json' >> .gitignore
git check-ignore -v .env.docker .browser-access-token          # both must print a rule
git add .gitignore config/templates/.env.docker.template
git commit -m "security: untrack .env.docker, ignore env family (SEC-01)"
```
Rotation: not required for `.env.docker` (no values). History cleanup: not required (no values in any blob).
Escalation condition met? No: no real credential confirmed exposed.
