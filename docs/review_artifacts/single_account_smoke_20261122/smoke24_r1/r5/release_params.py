"""Release-specific values for this packet, read from its pinned run record (24 h assignment item 5).

The packet carries run_record.json; its SHA-256 is the one line for that name in the packet's SHA256SUMS, which the
owner pins as a whole before any host step. run_record.py (byte copy of the canonical smoke24_r1/a1/run_record.py,
enforced by test) validates the record and derives every value. Scripts import the names below instead of literals.
Importing this module stops (RecordError) on a missing or ambiguous pin, mismatched bytes or an invalid record."""
import importlib.util
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("run_record", HERE / "run_record.py")
run_record = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(run_record)


def _pin(name):
    rows = [l.split("  ", 1)[0] for l in (HERE / "SHA256SUMS").read_text().splitlines()
            if re.fullmatch(r"[0-9a-f]{64}  " + re.escape(name), l)]
    if len(rows) != 1:
        raise run_record.RecordError(f"SHA256SUMS must pin {name} exactly once")
    return rows[0]


REC = run_record.load(HERE / "run_record.json", _pin("run_record.json"))
INPUTS, DERIVED = REC["inputs"], REC["derived"]
REL = INPUTS["release"]
ROOT = Path(INPUTS["smoke_root"])
PAPER, STOP = INPUTS["accounts"]["paper"], INPUTS["accounts"]["stop"]
READER_GROUP = DERIVED["reader_group"]
PREFIX = DERIVED["prefix"]
PREFIXES = tuple(DERIVED["prefixes"])
FIRE = INPUTS["times"]["cutoff"]
JOURNAL_SINCE = DERIVED["journal_since"]
MANIFEST_SHA = INPUTS["artifacts"]["manifest"]["sha256"]
RULE_SHA = INPUTS["artifacts"]["rule"]["sha256"]
RULE_DEST = Path(DERIVED["rule_dest"])
RULE_TEMP_PREFIX = DERIVED["rule_temp_prefix"]
LEDGER = Path(INPUTS["journal"]["ledger"])
KIND = INPUTS["kind"]
HEALTH = INPUTS["accounts"]["health"]
# Identity plan. drill: Stage 1 created both accounts and the reader group (R4, unchanged).
# smoke24 (owner D4 option B): the drill's two accounts are reused after verification against the drill's Stage 1
# receipts; Stage 1 creates only the new reader group and the A1 health account (own group, member of the reader group).
if KIND == "drill":
    CREATE_USERS, CREATE_GROUPS, REUSED_USERS = (PAPER, STOP), (PAPER, STOP, READER_GROUP), ()
    IDENTITIES = (PAPER, STOP, READER_GROUP)
else:
    CREATE_USERS, CREATE_GROUPS, REUSED_USERS = (HEALTH,), (READER_GROUP, HEALTH), (PAPER, STOP)
    IDENTITIES = (PAPER, STOP, READER_GROUP, HEALTH)
