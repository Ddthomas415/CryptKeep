# Credential inventory and rotation checklist (the former research AI, 2026-11-15; OV-01, queue Q7). Names and locations only; no value was read.

Owner action per PROJECT_STATE (OV-01): assess and rotate any real credential affected by historical exposure. This
checklist lists where credentials are referenced so the rotation is complete; it changes nothing. Bot relation:
STANDALONE (security hygiene). The former research AI did not open `.env*`, `user.yaml`, keychain items or `/run/credentials`.

## 1. Exposure facts (SHOWN, git metadata only)
- `.env.docker` was committed on 2026-01-22 (commit `b6476a5b1`, "baseline snapshot") while the repository was public
  (OV-01). **It is still a tracked file at HEAD and is not in `.gitignore`** (`git ls-files` lists it; `check-ignore`
  does not match). Its current 503 bytes are therefore republished with every push, including 2026-11-14's. Whether it
  holds real values or placeholders is for the owner to check (`git show HEAD:.env.docker`); the former research AI did not read it.
- `.env` (602 bytes) and `.env.private.local` (217 bytes) are ignored and untracked; never committed per `.gitignore`.
- Rotating a value does not remove the old one from GitHub history; only a history rewrite plus force-push does, which
  is a separate decision with its own risks (every clone diverges).

## 2. Where credentials are referenced in code (environment variable names; `grep` over services/scripts/dashboard)
| Name | Used by | Rotate where |
|---|---|---|
| `CBP_API_KEY`, `CBP_API_SECRET`, `CBP_API_PASSPHRASE` | exchange client (Coinbase) | Coinbase API key page: create new, update keychain/env, delete old |
| `OPENAI_API_KEY`, `CBP_OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `CBP_ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`, `CBP_GOOGLE_API_KEY` | AI copilot/engine (deferred features) | provider consoles |
| `SERVICE_TOKEN`, `CK_API_BASE_URL`, `CK_API_TIMEOUT_SECONDS` (7 references each) | companion API client | companion service |
| `CBP_AUTH_PASSWORD`, `CBP_AUTH_BOOTSTRAP_PASSWORD` | dashboard login (env fallback, dev only) | set new, keep env fallback off outside dev |
| `CBP_SMTP_PASSWORD` | email alerts | mail provider |
| `SIGNAL_WEBHOOK_SECRET`, `SIGNAL_WEBHOOK_HEADER` | inbound signal webhook | regenerate secret |
| `SIGN_PFX_PASSWORD` | release signing (CI) | CI secret store |
| `alerts.slack_webhook_url` (config key) | `alert_dispatcher.py`; Group A alerts load `slack-webhook` from `/run/credentials` (`group_a_alert_units.py` 38, encrypted credential) | Slack app: new webhook URL, update config/credential file, revoke old |
| `.browser-access-token`, `.browser-compose-override.json` | browser automation (absent today) | n/a |
| OS keychain items (dashboard auth store, `services/security/user_auth_store`) | dashboard users, MFA | rotate in the app |
| Server SSH key (`cryptkeep@100.86.128.9`, Tailscale) | deployment/preflight | new key pair, update `authorized_keys`, retire old |
| GitHub token/login (push) | owner's machine | GitHub settings |
| The Lead AI's and Claude's app sessions and scheduled-task connectors | automations | re-authenticate in each app if in doubt |

## 3. Rotation checklist (owner; each step a yes/no with date)
1. Read `git show HEAD:.env.docker` and `git show b6476a5b1:.env.docker`; list every real value they contain. [owner]
2. For each real value: create the replacement at the provider, update every place in section 2 that uses it, verify
   the consumer still works (paper/dashboard; nothing live), then revoke the old value. Order: exchange keys first.
3. Untrack `.env.docker` and add it to `.gitignore` (one commit; needs the usual commit approval); keep a template
   `.env.docker.example` with placeholder values if the compose flow needs it.
4. Decide on history rewrite (section 1): if any real exchange or provider secret was in `b6476a5b1`, rotation is
   mandatory regardless; rewrite is optional.
5. Record "rotated on <date>" per name in this file; the agents never see the values.
6. Afterwards: the Group A alert credential (`slack-webhook.cred`) must be re-encrypted for the server when R3 deploys.

## 4. What the agents must never do here
Read, print, copy or transmit any value; rotate anything themselves; commit `.env*`. The former research AI's checks were `git
ls-files`, `git check-ignore`, `git log` and name-only greps.
