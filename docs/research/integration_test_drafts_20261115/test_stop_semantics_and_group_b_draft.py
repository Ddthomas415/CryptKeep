"""DRAFT: A8 (BA-65 semantics, both outcomes) and A9 (Group B roster) for the stop-control acceptance test.
Stream B, 2026-11-16. Offline; renders text only. The A8 test is parametrised over the owner's two choices so the
right half is ready the moment digest row 14 is decided; A9 fails until a Group B renderer exists (BA-66, T8).
"""
import pytest

from services.control import group_a_systemd_policy as gap

RELEASE = "frozen42"
SUPPORT = ("publisher", "watcher", "backup")


def _dropin(policy, unit):
    return dict(policy.files)[f"{unit}.d/50-group-a-lifecycle.conf"]


@pytest.mark.parametrize("semantics", ["exempt", "whole_target"])
def test_a8_support_unit_failure_semantics(semantics):
    """exempt: a support unit's failure instance must NOT be PartOf the target (its failure logs/alerts only);
    whole_target: as composed today (hook PartOf target). Exactly one of the two must hold after the decision."""
    p = gap.render_group_a_policy(RELEASE)
    prefix = p.target.removesuffix(".target")
    hook = dict(p.files)[f"{prefix}-failed@.service.d/50-group-a-lifecycle.conf"]
    for comp in SUPPORT:
        unit = f"{prefix}-{comp}.service"
        text = _dropin(p, unit)
        assert f"PartOf={p.target}" in text, "support units must still stop with the target"
        if semantics == "exempt":
            # Expected shape after T2 (owner default): support units point at a non-propagating failure instance.
            assert "OnFailure=" in text and f"{prefix}-failed@" not in text.split("OnFailure=")[1].split("\n")[0], \
                f"{comp}: OnFailure still targets the propagating failure template"
        else:
            assert f"OnFailure={prefix}-failed@{unit.removesuffix('.service')}.service" in text
            assert f"PartOf={p.target}" in hook


def test_a9_group_b_roster_exists_with_its_own_target_and_stop_argv():
    """BA-66 / T8: a Group B renderer with nine slot accounts, a selection support unit, failure instances and a
    stop_argv of the same shape as Group A."""
    render = getattr(gap, "render_group_b_policy", None)
    assert render is not None, "no render_group_b_policy (BA-66)"
    p = render(RELEASE)
    assert p.target == f"cbp-group-b-{RELEASE}.target"
    accounts = [u for u in p.services if "-slot" in u]
    assert len(accounts) == 18, "nine slot accounts x strategy/paper"
    assert any(u.endswith("-selection.service") for u in p.services)
    assert set(p.stop_argv[4:]) == {p.target, *p.services, *p.failure_services}
