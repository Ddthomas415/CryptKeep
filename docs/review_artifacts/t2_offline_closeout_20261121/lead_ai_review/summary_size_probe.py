"""Claude probe (T2 review): worst-case summary body with T2's two new host codes; source tree = cwd."""
import sys; sys.path.insert(0, '.')
from services.alerts import group_a_summary_protocol as protocol
from services.alerts.group_a_watch import _ACCOUNT_RULES, _HOST_RULES, _account_names, _policy
release = "z" * 40; policy = _policy(release); epoch = protocol.MAX_EPOCH
base = tuple((s, r[1], epoch) for s in _account_names(policy) for r in _ACCOUNT_RULES) + tuple((policy.target, r[1], epoch) for r in _HOST_RULES)
new = base + ((policy.target, "stop_failed", epoch), (policy.target, "stop_inbox_unavailable", epoch))
h = protocol.Health(protocol.ALL_HEALTH, 0, 0)
for name, f in (("base_set", base), ("with_t2_codes", new)):
    print(name, len(f), "findings", len(protocol.summary_body(release, epoch, f, h, protocol.ALL_HEALTH)), "bytes (cap 24576)")
try:
    protocol.summary_body(release, epoch, new + ((policy.target, "stop_failed", epoch),), h, protocol.ALL_HEALTH); print("96: ACCEPTED")
except ValueError as e:
    print("96: refused", e)
