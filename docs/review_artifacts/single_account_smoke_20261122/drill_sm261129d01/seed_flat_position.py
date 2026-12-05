"""Stage step (proposal, needs owner OK): record that a brand-new paper account holds no BTC.
Refuses unless the account has no position row and no paper fills database yet. Run as the paper user."""
import os, sys
from pathlib import Path
state = Path(os.environ["CBP_STATE_DIR"])
assert state.name == "breakout-default-btc" and not (state / "data" / "position_state.sqlite").exists(), "position_state already exists"
assert not any((state / "data").glob("*.sqlite")), "account data already present"
from storage.position_state_sqlite import PositionStateSQLite
db = PositionStateSQLite()
assert db.get(venue="coinbase", symbol="BTC/USD") is None
db.upsert(venue="coinbase", symbol="BTC/USD", base="BTC", quote="USD", qty=0.0, status="flat",
          note="fresh paper account sm261129d01 seeded flat at staging", raw={"seeded_by": "stage_drill", "release": "sm261129d01"})
print(db.get(venue="coinbase", symbol="BTC/USD"))
