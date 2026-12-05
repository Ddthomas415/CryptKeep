# Chain of custody

| Seal | Value |
|---|---|
| Snapshot | `docs/audit/snapshot_20261204T231029Z/manifest.csv` |
| Started (UTC) | 20261204T231029Z (6:10 PM New York, 2026-12-04) |
| Files | 67603 (tracked clean 14,624; tracked modified 22; untracked 1,241; git-ignored 51,670; symlinks 46 recorded, not followed) |
| Not opened | 28 secret-named files: name and size only |
| Git HEAD | `d706825657d712bd4456579000200f08a272d22a` on `backup/2026-10-31` |
| Manifest SHA-256 | `03eb0379c8acf720ee576f0a474855a1fffea040e30bdc525b9bc8a01c1eb904` |
| Method | `docs/audit/snapshot.py` (stdlib + git), per-file SHA-256 streamed in 1 MB chunks; runs: git set, then .cbp_state_challengers, attic, data, logs, .cbp_state/runtime, .cbp_state/audit_reports, .cbp_state, build, dist, .venv, .venv_x86_backup |
| Classification fix | area/tier/checklist columns recomputed in place before sealing (runtime-state files had been labelled by extension); path, bytes, SHA-256, lines and git status verified identical before and after |
| Examiner | former research AI (inventory only; no file contents examined) |

Limits: files were hashed over about 15 minutes, not at one instant; databases written by running services (for example .cbp_state SQLite files and their -wal sidecars) may change and will show as CHANGED on re-verification. The Lead AI wrote to the work log during the snapshot. Exhibits outside the repo are listed in `FORENSIC_CHECKLIST.md` Phase 1 and are not in this seal.

## Re-verification log
| When (UTC) | Result | Explanation |
|---|---|---|
| 2026-12-04T23:15:47Z | 67,603 files; 1 changed; 0 missing | `docs/audit/snapshot.py` changed: the examiner fixed its classifier after the git set was hashed (the fix is recorded above). No other file changed, including the work log. |
