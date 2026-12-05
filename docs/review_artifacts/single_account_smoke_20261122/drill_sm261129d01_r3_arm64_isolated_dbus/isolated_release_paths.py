"""Apply the smoke-only path delta after the builder verifies the frozen release."""
from pathlib import Path
import sys


EDITS = {
    "scripts/run_group_a_quote_publisher.py": (
        ('    parser.add_argument("release")\n    release = parser.parse_args(argv).release',
         '    parser.add_argument("release")\n    parser.add_argument("--smoke-btc", action="store_true")'
         '\n    args = parser.parse_args(argv)\n    release = args.release'),
        ('        root = Path(f"/srv/cryptkeep/state/{release}/support/publisher")',
         '        base = "/srv/cryptkeep-smoke" if args.smoke_btc else "/srv/cryptkeep"'
         '\n        root = Path(f"{base}/state/{release}/support/publisher")'),
    ),
    "scripts/run_group_a_rules_refresh.py": (
        ('        result = run(release, Path("/srv/cryptkeep/state") / release, **scope)',
         '        base = "/srv/cryptkeep-smoke" if args.smoke_btc else "/srv/cryptkeep"'
         '\n        result = run(release, Path(base) / "state" / release, **scope)'),
    ),
    "scripts/refresh_market_rules.py": (
        ('        paths = ([release_lock] if managed else [])',
         '        smoke = (root.parent.parent == Path("/srv/cryptkeep-smoke/state") and'
         '\n                 root.name == "breakout-default-btc")'
         '\n        paths = ([release_lock] if managed or smoke else [])'),
    ),
}


def apply(root):
    prepared = {}
    for relative, edits in EDITS.items():
        path = root / relative
        body = path.read_bytes()
        for old, new in edits:
            old, new = old.encode("ascii"), new.encode("ascii")
            if body.count(old) != 1 or new in body:
                raise ValueError(f"release path delta input mismatch: {relative}")
            body = body.replace(old, new, 1)
        prepared[path] = body
    for path, body in prepared.items():
        path.write_bytes(body)


if __name__ == "__main__":
    apply(Path(sys.argv[1]))
