"""BA-65: both alternatives exercised offline on rendered text (owner request 2026-11-16).
'whole_target' = the policy as composed today. 'exempt' = the same policy with the T2 change applied as a text
transform here (support units' OnFailure → a non-propagating instance `<prefix>-support-failed@<unit>.service` whose
hook has no PartOf). The test shows which stop/restart properties each alternative keeps, on the same assertions."""
import re
import pytest
from services.control.group_a_systemd_policy import render_group_a_policy

RELEASE = "frozen42"
SUPPORT = ("publisher", "watcher", "backup")


def _apply_exempt(policy):
    prefix = policy.target.removesuffix(".target")
    files = dict(policy.files)
    for comp in SUPPORT:
        unit = f"{prefix}-{comp}.service"
        key = f"{unit}.d/50-group-a-lifecycle.conf"
        files[key] = files[key].replace(f"OnFailure={prefix}-failed@{unit.removesuffix('.service')}.service",
                                        f"OnFailure={prefix}-support-failed@{unit.removesuffix('.service')}.service")
    files[f"{prefix}-support-failed@.service.d/50-group-a-lifecycle.conf"] = "[Unit]\nJobTimeoutSec=50s\n\n[Service]\nKillMode=control-group\nTimeoutStopSec=20s\n"
    return files


def _props(policy, files):
    prefix = policy.target.removesuffix(".target")
    out = {}
    for unit in policy.services:
        text = files[f"{unit}.d/50-group-a-lifecycle.conf"]
        hook_name = re.search(r"OnFailure=(\S+)", text).group(1)
        template = hook_name.split("@")[0] + "@.service"
        hook = files.get(f"{template}.d/50-group-a-lifecycle.conf", "")
        out[unit] = {
            "stops_with_target": f"PartOf={policy.target}" in text,
            "restart_bounded": "Restart=on-failure" in text and "StartLimitBurst=4" in text,
            "failure_hook_present": bool(hook_name),
            "failure_propagates_to_target": f"PartOf={policy.target}" in hook,
        }
    return out


@pytest.mark.parametrize("alt", ["whole_target", "exempt"])
def test_ba65_alternative_properties(alt):
    p = render_group_a_policy(RELEASE)
    files = dict(p.files) if alt == "whole_target" else _apply_exempt(p)
    props = _props(p, files)
    prefix = p.target.removesuffix(".target")
    accounts = [u for u in p.services if not any(u.endswith(f"-{c}.service") for c in SUPPORT)]
    support = [f"{prefix}-{c}.service" for c in SUPPORT]
    # Properties that must hold under BOTH alternatives
    assert all(props[u]["stops_with_target"] for u in p.services), "a deliberate stop must reach every unit"
    oneshots = {u for u in p.services if u.endswith("-rules-refresh.service")}   # timer-driven, no Restart= (2026-11-21)
    assert all(props[u]["restart_bounded"] for u in p.services if u not in oneshots)
    assert all(props[u]["failure_hook_present"] for u in p.services), "every failure must still be reported"
    assert all(props[u]["failure_propagates_to_target"] for u in accounts), "an account fault still stops the group"
    # The one property that differs
    if alt == "whole_target":
        assert all(props[u]["failure_propagates_to_target"] for u in support)
    else:
        assert not any(props[u]["failure_propagates_to_target"] for u in support), "support fault must not stop accounts"
