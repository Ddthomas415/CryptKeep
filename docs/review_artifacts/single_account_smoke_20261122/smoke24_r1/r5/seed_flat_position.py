"""Stage step (proposal, needs owner OK): record that a brand-new paper account holds no BTC.
Refuses unless the account has no position row and no paper fills database yet. Run as the paper user."""
import os, re, sys
from pathlib import Path
state = Path(os.environ["CBP_STATE_DIR"])
assert state.name == "breakout-default-btc", "wrong account"
release = state.parent.name                     # <smoke_root>/state/<release>/breakout-default-btc (run record layout)
assert re.fullmatch(r"[a-z0-9]{8,40}", release), "unexpected state layout"
assert sorted(p.name for p in (state / "data").iterdir()) == [], ("account data directory not empty", sorted(p.name for p in (state / "data").iterdir()))
from storage.position_state_sqlite import PositionStateSQLite
db = PositionStateSQLite()
assert db.get(venue="coinbase", symbol="BTC/USD") is None
db.upsert(venue="coinbase", symbol="BTC/USD", base="BTC", quote="USD", qty=0.0, status="flat",
          note=f"fresh paper account {release} seeded flat at staging", raw={"seeded_by": "stage_drill", "release": release})
print(db.get(venue="coinbase", symbol="BTC/USD"))
