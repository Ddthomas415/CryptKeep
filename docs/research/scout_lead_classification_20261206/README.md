# Scout lead classification, 2026-12-06

Lead-by-lead classification of the 214 leads in the 22 mechanism-topic scout reports (T00-T06, T11) under
`docs/research/research_scout/reports/`. Prepared by the Lead AI (research) for the owner's request for the underlying
lead-by-lead classifications. Desk work on saved reports and public sources only; nothing was run on market data.

Current version: `v4_scout_lead_classification_20261206.csv`. Earlier versions are kept unchanged as the correction record.

## Check it
`python3 -I -B verify_scout_csv.py v4_scout_lead_classification_20261206.csv ../research_scout/reports`
re-reads every row's report lines and compares text, length and SHA-256. Result on 2026-12-06 (SHOWN):
"leads in source reports (T00-T06, T11): 214; rows: 214; unique keys: 214; rows identical to source lines: 214;
problems: none". Cells contain line breaks; a spreadsheet viewer may show only a cell's first line. That is display,
not missing text; the script checks the file itself.

## Columns (v4)
- `key`: report date, topic and lead number. `report`, `report_line_start`, `report_line_end`: exact source lines.
- `code_v1`, `code_v2`: classification codes (judgments, not computed). Letter 1: R return generation, L loss avoidance,
  E execution, C capital efficiency, D data or method, O operations. Character 2: evidence (0 no economic claim; 1 limited, mixed or contested; 2 peer-reviewed or out-of-sample
  significant; 3 stronger; N scoped negative evidence).
  Letter 3: feasibility (F free data and fits long-only Coinbase spot; P paid data or forward collection needed;
  V needs another venue, derivatives or shorting, an owner routing question). `code_v2` corrects ten
  negative v1 codes (see `change_reason`).
- `evidence_conclusion`, `change_reason`, `role`, `feasibility`, `overlap_in_repo`, `primary_check`, `disposition`:
  short classification fields written for this file, not source text.
- `evidence_group`, `independence_note` (v4): 18 overlap groups covering 44 leads, from URL clustering, title review of
  all rows and reading of the members marked "(read)". Groups marked INFERRED were not checked study by study.
  "none found" is not proof of independence.
- `primary_urls`, `all_urls_in_lead`, `lead_chars`, `lead_sha256`, `lead_text_verbatim`: source text and its checks.
- Third-party names in quoted source text (for example a GitHub repository named "Codex", a paper using a commercial
  language model) are verbatim evidence and refer to no project agent.

## Version record
| File | SHA-256 | Defects found (kept unchanged) |
| --- | --- | --- |
| v1 | 996ce4ac1f8d6fbda2b1b9fd4a15b89ab8dd3c9567eb6798b261229b336e0d49 | Field regex mismatched (summary captured as claimed effect); ten negative codes distorted the evidence (corrected in v2's `code_v2`). |
| v2 | ea1e4a36b0f6827898bbcdc899438293f3c005ccd95d130d8e0ed5a54ea898c5 | `lead_text_verbatim` exact (214/214 substrings of the source), but line ranges end one line short, T04 2026-10-19 #8 `primary_url` is "-" (the report lists three URLs at lines 173-175), and the summary columns are whitespace-collapsed. It was described as complete when it was not. |
| v3 | 66806053af0895ae6ba2eec2740cff71602a4292798fa88c696516664772df01 | Exact line ranges, all URLs, per-lead length and hash; summary columns dropped. Passes the check. |
| v4 | fde84ee0a90ba1c5b7b8e016ce64c96f3c9ec183cb26f908d1500a00990c309f | v3 plus `evidence_group` and `independence_note`. Passes the check. |

Scripts: `build_v1.py` (v1), `build_v2_rows.py` (v2 field extraction; the merge with the codes was not retained as a
script), `build_v3.py` (reads v2 for the codes), `build_v4.py` (reads v3), `verify_scout_csv.py`. Their source path
points to a staged copy of `docs/research/research_scout/reports/`; that copy's combined SHA-256 matched the repo
reports (346279a5681d035750289ee7bdb29c52815336a1dd331462e6fc9382477bc099).
