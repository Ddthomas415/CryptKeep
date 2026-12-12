# AFC-003 evidence package (2026-12-12): Branch P six-token pilot and Branch V collector

**Status:** the pilot is a **completed but unsuccessful qualification attempt** (accepted provisionally by the owner, 2026-12-12). No expansion. Branch V is in regular production. Nothing here has been independently verified; this package exists for that review.

Labels: SHOWN (from a saved file) / CLAIMED (third-party text) / INFERRED / UNVERIFIED. Times New York, with UTC where stamped.

## How to review
1. Start with `docs/PILOT_REPORT_20261212.md` (gates, classification, consumption), then `docs/OUTSTANDING_AND_VIOLATIONS_20261212.md`.
2. Check integrity with `MANIFEST_SHA256.txt` (every file in this package) and the span-cache manifests (raw data kept in place; see below).
3. Re-run any reconciliation **offline** from the caches: `labelrec.py`, `beigen_rec.py` and `reconcile_stage1.py` read only the caches, plus a few end-block `eth_call`s. The checks are deterministic.

## Contents (copies; originals untouched in `../branchp_pilot/` and `../branchv_deploy/`)
| Folder | What |
|---|---|
| `docs/` | Pilot report; Stage 1 report as first written and the version with its dated correction; LDO governance reconciliation plus the 2027-01-01 addendum; frozen pilot plan; Branch P register v0; Branch V deployment and production-run records; this package's outstanding-items and violations list |
| `register/` | `labels_v1.json` (frozen address register), `classify_probes.json` (contract-code evidence), `discovery/` (allocation traces) |
| `reconciliation/` | `stage1_reconcile.json`, `labelpass_reconcile.json`, `beigen_reconcile.json`, `unmatched_wrap_flows.json`, EIGEN probes, LDO receipts and vesting checks |
| `request_accounting/` | every request file (counts per HTTP attempt), `usage_ledger_20261211.json` (unrecorded attempts, lower bounds), run logs |
| `scripts/` | every script version used, including superseded ones, with their hashes |
| `checksums/` | the original checksum lists and span-cache manifests |
| `branchv_server/` | server journal, unit files, installed-code hashes, a state snapshot for 2026-12-12 (the 2026-12-11 snapshot is in `../branchv_deploy/server_evidence_20261211/`) |
| `branchp_evidence_core.tar.gz` | everything above in one archive |

## Raw data not duplicated (kept in place, hashed)
| Cache | Location | Files | Manifest |
|---|---|---|---|
| Stage 1 mint/burn logs | `../branchp_pilot/stage1_multi/span_cache/` | 3,178 | `span_cache_manifest.sha256` |
| Label-set in/out logs | `../branchp_pilot/labelpass_v1/span_cache/` | see manifest (includes `.split` markers) | `span_cache_manifest.sha256` |
| bEIGEN logs | `../branchp_pilot/beigen_v1/span_cache/` | see manifest | `span_cache_manifest.sha256` |
| LDO revoke search | `../branchp_pilot/ldo_governance/span_cache/` | see manifest | `span_cache_manifest.sha256` |
| Discovery traces | `../branchp_pilot/trace*/*/span_cache/` | — | hashed via the discovery outputs |

## Credentials
The Infura key file is not in this package or in any evidence file (checked by content match). Endpoints are recorded as `https://mainnet.infura.io/v3/[REDACTED]`.
