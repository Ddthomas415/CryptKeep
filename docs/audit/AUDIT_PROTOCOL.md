# Audit protocol: traceable evidence for every finding (owner rule, 2026-12-04)

Owner: "I would need everything documented with traceable factual evidence in a manner where it can be reviewed by an engineer and an AI."
This protocol defines how. It applies to any audit of this repository and to any agent or person doing it. Nothing here authorizes an audit to start; scope and auditor are owner decisions.

## 1. What every finding must contain
One finding = one JSON object on one line of `docs/audit/findings.jsonl`, matching `finding.schema.json`. Required:
- **Where:** the git commit examined, and each cited file with its line range and the file's SHA-256 at that commit.
- **Claim:** one sentence, testable, no adjectives in place of facts.
- **Evidence type:** `code_read`, `test_run`, `probe_script`, `data_recompute`, `record_crosscheck` or `git_history`.
- **How to reproduce:** exact shell commands an engineer or an AI can run from the repo root, the expected output, and the observed output (or an output file under `docs/audit/evidence/<id>/` with its SHA-256).
- **Label:** SHOWN (reproduced by the command), CLAIMED (someone said it; source named), UNVERIFIED, or INFERRED (reasoned, not established).
- **Severity and consequence:** P0-P3 (section 3), with the consequence demonstrated, not assumed. An unverified consequence caps severity at P3 and says so.
- **Prior records:** the searches run for earlier work (exact commands) and the IDs found (BA-, O-, U-, LP-, CP-, C-, E-). A finding already recorded is linked, not re-reported as new.
- **Examiner and independent check:** who examined it (role), and who re-checked it (a different role), when, and the result.

## 2. Evidence rules
1. No finding without either a reproduce command or an exact file, line range and hash. "I read it" is not evidence.
2. A "not found" or "never" claim states the search command and its scope (paths, file types, commit).
3. Claims about runtime behaviour name the evidence type (source code, default configuration, runtime configuration, runtime state, execution logs, backtests, paper results; AGENTS.md "Evidence and omissions"). Source code alone does not establish runtime behaviour.
4. Evidence files (probe scripts, outputs, data extracts) live in `docs/audit/evidence/<id>/` with a `SHA256SUMS`. They never contain secrets; `.env*`, `.browser-access-token`, `.browser-compose-override.json` and runtime configuration files are never read except through the reviewed whitelist script (AGENTS.md).
5. Research results are re-run from their saved inputs with hash checks; a result that cannot be re-run is labelled UNVERIFIED with the reason (for example, data held outside the repo).
6. Nothing is overwritten. A correction is a new finding that names the one it corrects.

## 3. Severity (consequence must be shown)
- **P0:** can lose money, leak a credential or place an unintended order on a live path.
- **P1:** can make a decision rest on a wrong number (research, records, paper results) or break a safety control.
- **P2:** wrong behaviour off the money and decision paths.
- **P3:** documentation, clarity, or an unverified consequence.

## 4. Coverage: proving what was examined
`docs/audit/coverage.csv` lists every tracked file at the audited commit: path, SHA-256, lines, depth (`line_by_line`, `scanned`, `not_examined`), examiner, date, finding IDs. A claim that an area is "fully audited" is true only if every file in it is `line_by_line` in this ledger. Unexamined files are listed, never omitted.

## 5. Independence
- The examiner of a file never verifies findings about work it wrote (AGENTS.md "Cross-review").
- Per batch, an independent reviewer (an engineer, or an AI with no part in the work) re-runs a random sample: 10% of findings, at least 5, drawn with a recorded seed. Any material mismatch rejects the batch until fixed and re-sampled.
- Findings stay "self-checked" until independently checked.

## 6. Status flow
`OPEN` -> `FIXED` (with the commit and a test that fails before and passes after) -> `INDEPENDENTLY_VERIFIED`; or `ACCEPTED_RISK` (owner decision, quoted) or `NOT_A_DEFECT` (with evidence). Confirmations of correct behaviour use `finding_type: confirmation`.

## 7. Machine check
`python3 -B docs/audit/validate_findings.py <findings.jsonl>` checks every record against the schema, confirms each cited file exists at the stated commit with the stated SHA-256 and that the line range exists, and checks evidence files against their SHA256SUMS. A record that fails is not accepted. The checker verifies traceability, not correctness; correctness is what the reproduce commands and the independent check establish.

## 8. Reports
Each batch report is generated from `findings.jsonl` (counts by area, severity, status and label; open P0/P1 first) and states coverage from `coverage.csv`. A report never states more than the records show.
