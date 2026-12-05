"""Create a read-only finding aid from local repository evidence; run no repository code."""
import ast
from collections import Counter
import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

root = Path(sys.argv[1]).resolve()
program = Path(__file__).resolve().parent
out = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else program
env = dict(os.environ, GIT_OPTIONAL_LOCKS="0")


def git(*args):
    return subprocess.check_output(["git", "-C", str(root), *args], env=env).decode("utf-8", "replace")


head = git("rev-parse", "HEAD").strip()
branch = git("branch", "--show-current").strip() or "(detached)"
dirty_before = git("status", "--porcelain=v1", "-z")
files = sorted(set(git("ls-files", "-z", "--cached", "--others", "--exclude-standard").split("\0")) - {""})
rows = []
seen = set()
read_gaps = []


def clean(value, limit=380):
    s = re.sub(r"<[^>]{1,160}>", "", str(value or ""))
    s = re.sub(r"https?://[^\s)>]+", "[URL in source]", s)
    s = re.sub(r"(?i)\b(?:codex|chatgpt|claude|anthropic|openai|grok)\b", "agent", s)
    s = re.sub(r"(?i)\b(?:password|secret|token|api[_ -]?key)\s*[:=]\s*\S+", "[value omitted]", s)
    return " ".join(s.split())[:limit]


def add(kind, key, title, status, path, line="", detail=""):
    row = (kind, clean(key, 100), clean(title, 340), clean(status, 330), str(path), str(line), clean(detail, 10000))
    if row not in seen:
        rows.append(row)
        seen.add(row)


def read(path, limit=8_000_000):
    p = root / path
    try:
        if p.is_symlink() or not p.is_file() or p.stat().st_size > limit:
            read_gaps.append(path)
            return ""
        return p.read_text("utf-8", errors="replace")
    except OSError:
        read_gaps.append(path)
        return ""


def slug(path):
    return Path(path).stem.replace("_", " ").replace("-", " ")


def md_title(text, default):
    return next((m[1] for line in text.splitlines()[:25] if (m := re.match(r"^#{1,4}\s+(.+)$", line))), default)


state = "docs/PROJECT_STATE.md"
state_lines = read(state).splitlines()
area = ""
for n, line in enumerate(state_lines, 1):
    if line.startswith("## "):
        area = line[3:]
    if line.startswith("| U-"):
        cells = [v.strip() for v in line.strip("|").split("|")]
        if len(cells) >= 6:
            ident, name, raised, outcome, source, decision = cells[:6]
            add("Undecided idea", ident, name, decision or "Decision cell blank in source", state, n,
                f"Prior handling: {outcome} | Raised: {raised} | Source pointer: {source}")
    if re.match(r"\| O-\d+\s*\|", line):
        cells = [v.strip() for v in line.strip("|").split("|")]
        add("Omission record", cells[0], cells[1], "Recorded omission; see source for disposition", state, n,
            " | ".join(cells[4:7]))
    if re.match(r"\| (Eng|Research) \d+ - ", line):
        cells = [v.strip() for v in line.strip("|").split("|")]
        ident, _, name = cells[0].partition(" - ")
        add("Queue", ident, name, "Existing queue entry; not authorization", state, n, " | ".join(cells[1:]))
    if "Owner decisions" in area and re.match(r"^(?:\d+\. \*\*|- (?:Decided|Owner|Blocking|RESOLVED|Next))", line):
        add("Decision record", f"STATE:{n}", line, "As recorded; check later entries", state, n)
    if area.startswith(("Parked", "Closed", "Open caveats", "Recurring")) and (line.startswith("- ") or line.startswith(("Done ", "E6,"))):
        add("Project state", f"STATE:{n}", line.lstrip("- "), area, state, n)


structured = []
for path in files:
    name = Path(path).name
    if name in {"trial_inventory.csv", "trial_additions.csv", "result_labels.csv", "symbol_coverage.csv", "pass2_family_counts_20261015.csv"} and path.startswith(("docs/research/", "research/")):
        parsed = list(csv.DictReader(read(path).splitlines()))
        structured.append((path, len(parsed)))
        for n, row in enumerate(parsed, 2):
            if name == "symbol_coverage.csv":
                add("Coverage record", row.get("symbol"), row.get("strategy_family"), row.get("status"), path, n,
                    " | ".join(row.get(k) or "" for k in ("scope_tested", "evidence", "exclusion_reason", "note", "updated")))
            else:
                status = row.get("recorded_verdict") or row.get("verdict") or row.get("count_status") or "Ledger entry; see source"
                subject = row.get("family") or row.get("mechanism_group") or row.get("study_id") or next(iter(row.values()), "")
                identity = row.get("study_id") or row.get("source_id") or row.get("family") or f"ROW:{n}"
                add("Experiment ledger", identity, subject, status, path, n,
                    " | ".join(f"{k}: {v}" for k, v in row.items() if k and v and k not in {"family", "study_id", "source_id", "recorded_verdict", "verdict"}))


worklog = "docs/work_log/review_stabilized_work_log.md"
raw_log = read(worklog)
log_lines = raw_log.splitlines()
stamp_heading = re.compile(r"^#{1,5}\s+(.+)$")
standalone_stamp = re.compile(r"^\d{4}-\d{2}-\d{2}(?:T| )\d{2}:\d{2}(?::\d{2})?(?:Z| UTC)?\s+(?:\||[-–—])")
marks = [(n, m[1]) for n, line in enumerate(log_lines, 1) if (m := stamp_heading.match(line))]
marks.extend((n, line) for n, line in enumerate(log_lines, 1) if standalone_stamp.match(line))
marks.sort()
test_mention = re.compile(r"(?i)(?:\b\d+\s+(?:passed|tests? pass|failed|skipped|errors?)\b|\b\d+/\d+\s+(?:pass|ok|tests?)\b|\b(?:pytest|unittest)\b|suite.{0,50}(?:pass|fail|timed out)|\b(?:fail.before|pass.after)\b)")
for i, (n, title) in enumerate(marks):
    end = marks[i+1][0] - 1 if i+1 < len(marks) else len(log_lines)
    segment = log_lines[n:end]
    evidence = list(dict.fromkeys(clean(line, 175) for line in segment if test_mention.search(line)))[:4]
    add("Work-log test reference" if evidence else "Work-log checkpoint", f"LOG:{n}", title,
        "Find the actual outcome in source; a mention is not a pass" if evidence else "Dated or headed record; may be historical",
        worklog, n, " | ".join(evidence))


for p in ["REMAINING_TASKS.md", "docs/research/RESEARCH_BRIEF.md"]:
    for n, line in enumerate(read(p).splitlines(), 1):
        if m := stamp_heading.match(line):
            add("Historical index", f"LINE:{n}", m[1], "Index heading, not a current status", p, n)


receipt_name = re.compile(r"(?i)(?:pytest|unittest|test[_-]?(?:output|results?|run|receipt|log)|full[_-]?suite|demo_(?:after|before|review_(?:after|before))|tests_pass|validation|validate_(?:\w*day|day\d))")
doc_name = re.compile(r"(?i)(?:proposal|prereg|protocol|experiment|result|backtest|report|summary|plan|audit|review|handoff|decision|roadmap|ledger|commission|simulation|replay|study|baseline|checkpoint|freeze|acceptance)")
test_files = re.compile(r"(?i)(?:^test_.*\.py$|_test\.py$|^test-.*\.sh$|\.(?:test|spec)\.[cm]?[jt]sx?$|test_.*\.sh$)")
test_totals = re.compile(r"(?im)^.*?(?:Ran \d+ tests? in [\d.]+s|\d+ passed|\d+ failed|\d+ skipped|\d+ errors?|^OK$|FAILED \(|^.*timed out).*$")
blocked_parts = {"raw", ".git", ".codex", "attachments", "attachment_supplement_20261103", "node_modules", "secrets", ".cbp_state"}

for path in files:
    p = Path(path)
    name = p.name
    if not p.parts or any(part.lower() in blocked_parts or part.startswith(".env") for part in p.parts):
        continue
    if p.parts[0] not in {"docs", "research", "tests", "scripts", "tools", "services", "dashboard", "packaging", "core", "adapters"} and len(p.parts) > 1:
        continue
    if test_files.search(name):
        names = []
        if p.suffix == ".py":
            try:
                nodes = ast.parse(read(path))
                for node in nodes.body:
                    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test"):
                        names.append(node.name)
                    if isinstance(node, ast.ClassDef):
                        names.extend(f"{node.name}.{m.name}" for m in node.body
                                     if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)) and m.name.startswith("test"))
            except (SyntaxError, ValueError, RecursionError):
                read_gaps.append(path)
        add("Test definition", name, slug(path), f"{len(names)} Python test definitions found; execution not implied" if names
            else "Test file located; execution not implied", path, detail=", ".join(names))
    if "research_scout/reports/" in path and p.suffix == ".md":
        text = read(path)
        add("Scout report", name, md_title(text, name), "Scout report is not an executed strategy test", path, 1)
        heads = [(n, m[1]) for n, l in enumerate(text.splitlines(), 1)
                 if (m := re.match(r"^#{2,4}\s+(?:Lead\s+)?\d+[.) :]+(.+)$", l, re.I))]
        ls = text.splitlines()
        for i, (n, title) in enumerate(heads):
            region = ls[n:(heads[i+1][0]-1 if i+1 < len(heads) else len(ls))]
            status = next((l.split("**Status:**", 1)[1].strip() for l in region if "**Status:**" in l),
                          "Scout lead; not a local test result")
            add("Scout lead", f"{name}:{n}", title, status, path, n)
        continue
    if path.startswith(("docs/research/", "research/", "docs/checkpoints/", "docs/review_artifacts/", "docs/audit/")) or (p.parts[0] == "docs" and len(p.parts) == 2):
        if receipt_name.search(name) and p.suffix.lower() in {".txt", ".log", ".out", ".xml", ".json"}:
            summary = []
            if p.suffix.lower() == ".xml":
                try:
                    tree = ET.fromstring(read(path, 8_000_000))
                    for suite in ([tree] if tree.tag == "testsuite" else list(tree.findall("testsuite"))):
                        summary.append(" ".join(f"{a}={suite.attrib[a]}" for a in ("tests", "failures", "errors", "skipped", "time") if a in suite.attrib))
                except ET.ParseError:
                    read_gaps.append(path)
            elif p.suffix.lower() in {".txt", ".log", ".out"}:
                summary = [clean(l, 175) for l in test_totals.findall(read(path, 2_000_000))[-5:]]
            add("Test receipt", name, slug(path), "Saved record; authorship and environment in source", path, detail=" | ".join(summary[:5]))
        elif p.suffix.lower() in {".md", ".rst"} and (doc_name.search(name) or name.lower() == "readme.md" or (path.startswith("docs/research/") and len(p.parts) == 3)):
            text = read(path, 2_500_000)
            if re.search(r"(?i)prereg|protocol|freeze", name):
                kind, note = "Study design", "Protocol/freeze record; not proof of execution"
            elif re.search(r"(?i)proposal|plan|decision|architecture", name):
                kind, note = "Proposal or decision artifact", "Check source and later decisions; not approval"
            elif path.startswith(("docs/checkpoints/", "docs/review_artifacts/", "docs/audit/")):
                kind, note = "Engineering evidence", "Saved checkpoint/review; distinguish test, deployment and runtime"
            else:
                kind, note = "Research evidence", "Candidate result/supporting document; inspect source for outcome"
            add(kind, name, md_title(text, slug(path)), note, path, 1, p.parent.name)
        elif p.suffix.lower() == ".json" and re.search(r"(?i)(?:^results?\.json$|_results?\.json$|backtest.*\.json$|ledger.*\.json$)", name):
            add("Research evidence", name, slug(path), "Result artifact located; content not re-evaluated", path, detail=p.parent.name)


commits = git("log", "--all", "--format=%H%x09%cs%x09%s").splitlines()
for line in commits:
    oid, _, data = line.partition("\t")
    day, _, subject = data.partition("\t")
    if re.search(r"(?i)\b(test\w*|validat\w*|audit\w*|research|experiment\w*|backtest\w*|paper|propos\w*|pilot|replay\w*|benchmark\w*|commission\w*|review\w*|strategy|snapshot|spec)\b", subject):
        add("Git history lead", oid, subject, "Commit subject only; not execution or approval proof", "", detail=day)


assert git("status", "--porcelain=v1", "-z") == dirty_before, "Checkout changed while indexing; refresh before publishing counts."
count = Counter(row[0] for row in rows)
with (out / "inventory.csv").open("x", newline="", encoding="utf-8-sig") as f:
    writer = csv.writer(f)
    writer.writerow(("category", "reference", "item", "recorded_status_or_limit", "source_path", "source_line", "details"))
    for row in rows:
        writer.writerow(["'" + value if re.match(r"^[=+\-@\t\r]", value) else value for value in row])

time = datetime.now(timezone.utc)
stats = dict(checked_utc=time.isoformat(timespec="seconds"), checked_new_york=time.astimezone(ZoneInfo("America/New_York")).isoformat(timespec="seconds"),
             branch=branch, head=head, tracked_and_visible_untracked_paths=len(files), git_commit_subjects_seen=len(commits),
             work_log_lines=len(log_lines), work_log_records=len(marks), total_index_rows=len(rows),
             counts=dict(sorted(count.items())), structured_inputs=dict(structured), unread_or_not_parsed=sorted(set(read_gaps)))
(out / "coverage.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
data = json.dumps({"rows": rows, "stats": stats, "root": root.as_uri()}, ensure_ascii=True).replace("</", "<\\/")
template = (program / "template.html").read_text("utf-8")
(out / "inventory.html").write_text(template.replace("/*__INVENTORY__*/", data, 1), encoding="utf-8")
print(json.dumps(stats, indent=2))
