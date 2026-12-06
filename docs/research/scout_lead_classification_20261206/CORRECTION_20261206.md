# Correction to README.md (2026-12-06)

README.md and SHA256SUMS are unchanged; this file adds to them.
- An independent review supplied by the owner (2026-12-05 evening, New York) checked v4 against the 22 reports at
  commit 8238a4f: 214/214 verbatim text, lengths, hashes and line bounds; no missing primary URL; no primary URL
  absent from its source text. It accepted source-text integrity only, not the classifications, conclusions or
  completeness beyond those reports.
- It named three weaknesses of `verify_scout_csv.py`: no failing exit code; no enforced equality of headings, rows and
  keys; the URL field checked for presence only. `verify_scout_csv_v2.py` fixes all three (exit 1 on any problem;
  on a deliberately corrupted copy it reported 4 problems and exited 1). It needs the v3 or later columns. The
  original script is kept unchanged.
- `evidence_group` and `independence_note` are annotations of shared authors, events, data sources or periods. They
  are not an effective independent-trial count and not a finding of statistical independence or dependence.
  Overlapping periods do not by themselves make distinct studies one evidence base, and different authors or venues
  do not by themselves make studies independent. Where v4 says "counts once" (G01, G03, G04) or "not independent
  samples" (G06), read "shares authors, events or series; independence not established". The CSV is not edited.
