# Audit records

- `AUDIT_PROTOCOL.md`: the evidence standard (owner rule, 2026-12-04). Read first.
- `finding.schema.json`: the required fields of one finding.
- `findings.jsonl`: the findings, one JSON object per line. Empty until an audit is authorized.
- `coverage.csv`: every tracked file and how deeply it was examined. Header only until an audit is authorized.
- `evidence/<id>/`: probe scripts, outputs and extracts per finding, with `SHA256SUMS`.
- `validate_findings.py`: traceability checker. `python3 -B docs/audit/validate_findings.py docs/audit/findings.jsonl`
- `FORENSIC_CHECKLIST.md`: the whole-project checklist, phases 0-5 (preserve, map, examine, verify, owner rulings, remediation).
- `CUSTODY.md`: the sealed snapshot (manifest SHA-256, method, limits) and every re-verification.
- `snapshot_<UTC>/manifest.csv`: every file with SHA-256, size, lines, git status, area, tier and checklist ID.
- `snapshot.py`, `verify_snapshot.py`: make and re-verify a snapshot.
- `examples/`: one valid example (AUD-0000, a format demonstration, not an audit finding) and one deliberately broken copy that the checker must reject.

Checker verified 2026-12-04: the valid example passes; the broken copy fails on its SHA-256 and line range.
