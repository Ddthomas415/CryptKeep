# Off-repository evidence, copied for independent review (2026-12-12)

**Why this exists:** research from 2026-12-10 to 2026-12-12 was stored outside the repository, as the owner instructed, in `~/Documents/cryptkeep_data_archive/` on the owner's Mac. The owner asked on 2026-12-12 for it to be in Git so an independent reviewer has the latest work. These are **copies**. The originals stay in the archive unchanged and remain the reference.

**Folders copied:** afc003_20261211, afc004_005_20261212, afc005_20261212, afc004_20261212, afc006_008_20261212, afc006_reg1_20261212, near52_20261211, correction_package_20261211, e1_evidence_20261210.

## Inclusion rule (owner choice: reports, code and small results)
- **Included:** `.md .py .sh .json .jsonl .txt .csv .log .html`, small `.tar/.tar.gz`, and `SHA256SUMS*` / `MANIFEST*` files, each under 1 MB. 1,338 files, 5.65 MB. Every file and its hash is in `INCLUDED_SHA256.csv`.
- **Excluded:**
  - **Raw blockchain log caches:** `afc003_20261211/branchp_pilot/{stage1_multi,beigen_v1,labelpass_v1,trace,trace_ext}`, about 1.5 GB. Listed by directory with file counts and bytes in `EXCLUDED_RAW_DIRS.csv`. They are hashed file by file in the archive's own manifests, which are included (e.g. `afc003_20261211/EVIDENCE_PACKAGE_20261212/MANIFEST_SHA256.txt`).
  - **Every other excluded file:** listed with size, reason (file type, or 1 MB or larger) and SHA-256 in `EXCLUDED_FILES.csv`.
  - **The archive's `.secrets` folder** was never read for copying and isn't listed.
- **Checks on the copy (2026-12-12):**
  - no file contains the research API key (checked by exact match against the key file, without printing it);
  - no unredacted Infura endpoint;
  - no common credential patterns;
  - no AI vendor names in any path.

## Copies that differ from the archive originals
The owner's 2026-12-04 rule bans AI vendor names in project documents. Three of the Lead AI's own reports used them in prose. Only those words were changed in the repo copies; the archive originals are unchanged.

| File | Change | Archive original SHA-256 | Repo copy SHA-256 |
|---|---|---|---|
| afc004_005_20261212/AFC004_005_REASSESSMENT_20261212.md | "Codex's" → "the engineering Lead AI's" | 6ced9ea3202346e59b3074a80099c557d35c58b76f22b534a1d3b33c1079e508 | 5421bb03b0b9088e5162ec4b3b5e7ed3d09dd0a97b3583705765da21ea54177b |
| afc006_008_20261212/AFC006_008_ASSESSMENT_20261212.md | "Codex sessions" → "engineering Lead AI sessions" | 0855d8594d5f2e71f37678915a5d402e22dd4e157d07440c8b1ea0b951b4a9ae | 0e2023226cb8d6ea757437a18677a02b7a4362f0432cf6e42ac48687d528b810 |
| correction_package_20261211/SCHEDULED_TASKS_20261201_20261210.md | "Claude one-shot/recurring" → "Lead AI (research) one-shot/recurring" (4 places) | 9180cf26cac19be7a4435a5efe9b999b3c9e9ed398f49f167a853689c34b8165 | 25ef99237c18da506c31ace8c2a7126dd41e6e79207a6df3ec5320bc4791a047 |

The folders' own `SHA256SUMS` files describe the originals, so they won't match these three copies. `INCLUDED_SHA256.csv` describes the copies.

**Remaining vendor-name matches in contents are file paths, quotes or source locations, not prose:** e.g. `~/.codex/...`, `docs/checkpoints/claude_cowork_...`, `CODEX_VERIFICATION_20261113.md`, a "claude.ai chats" source location, a quoted owner message, and the workspace path `/home/claude/...` inside two REG-1 qualification scripts.

## Status of the contents
Each report carries its own status (draft, submitted, accepted with qualifications, independently verified or not). Copying into Git doesn't change any status. REG-1 is a draft protocol, not frozen and not run.
