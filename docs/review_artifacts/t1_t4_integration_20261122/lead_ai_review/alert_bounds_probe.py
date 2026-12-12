"""Claude probe (integration review): worst-case summary with T1 account rules + T2 host codes; run from the tree root."""
import sys; sys.path.insert(0, ".")
from services.alerts import group_a_summary_protocol as protocol
from services.alerts.group_a_watch import _ACCOUNT_RULES, _HOST_RULES, _account_names, _policy
release = "z" * 40; policy = _policy(release); epoch = protocol.MAX_EPOCH
acct = tuple((s, r[1], epoch) for s in _account_names(policy) for r in _ACCOUNT_RULES)
host = tuple((policy.target, r[1], epoch) for r in _HOST_RULES)
t2 = ((policy.target, "stop_failed", epoch), (policy.target, "stop_inbox_unavailable", epoch))
allf = acct + host + t2
print("account rules", len(_ACCOUNT_RULES), "x accounts", len(_account_names(policy)), "=", len(acct), "; host", len(host), "; T2 codes", len(t2), "; total", len(allf))
print("rules_refresh codes present:", sorted({r[1] for r in _ACCOUNT_RULES if r[1].startswith("rules_refresh")}))
h = protocol.Health(protocol.ALL_HEALTH, 0, 0)
body = protocol.summary_body(release, epoch, allf, h, protocol.ALL_HEALTH)
print("max body bytes", len(body), "cap 24576; headroom", 24576 - len(body))
try:
    protocol.summary_body(release, epoch, allf + (allf[0],), h, protocol.ALL_HEALTH); print("114: ACCEPTED (unexpected)")
except ValueError as e: print("114 (one extra): refused", e)
try:
    protocol.summary_body(release, epoch, allf[:-1] + ((policy.target, "not_a_code", epoch),), h, protocol.ALL_HEALTH); print("unknown code: ACCEPTED (unexpected)")
except ValueError as e: print("unknown code: refused", e)
