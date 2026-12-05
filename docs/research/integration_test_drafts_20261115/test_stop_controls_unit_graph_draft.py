"""DRAFT stop-control assertions on the composed Group A unit fragments (Stream C, 2026-11-16). Read-only, offline.

Answers, on the rendered text (not on a host), the owner's stop questions that can be settled without systemd:
every service is PartOf the target, has OnFailure to its failure instance, control-group kill with SIGKILL fallback,
a stop timeout that fits the 60 s criterion, and the target is not auto-enabled. Expected on HEAD: PASS for the
roster/graph rows, FAIL for the two rows that encode today's gaps (stop-time budget; [Install] on the target).
"""
import re

import pytest

from services.control.group_a_systemd_policy import render_group_a_policy

RELEASE = "frozen42"


def _dropins(policy):
    return {name: text for name, text in policy.files if name.endswith("50-group-a-lifecycle.conf")}


def test_every_service_is_partof_target_with_failure_hook():
    p = render_group_a_policy(RELEASE)
    d = _dropins(p)
    for unit, failure in zip(p.services, p.failure_services, strict=True):
        text = d[f"{unit}.d/50-group-a-lifecycle.conf"]
        assert f"PartOf={p.target}" in text
        assert f"OnFailure={failure}" in text and "OnFailureJobMode=fail" in text
        # systemd defaults are KillMode=control-group and SendSIGKILL=yes; refuse only weaker overrides (2026-11-21)
        assert "KillMode=none" not in text and "KillMode=process" not in text and "SendSIGKILL=no" not in text


def test_stop_argv_names_target_every_service_and_every_failure_instance():
    p = render_group_a_policy(RELEASE)
    assert p.stop_argv[:4] == ("systemctl", "--system", "stop", "--")
    timers = {name for name, _ in p.files if name.endswith(".timer")}   # T1 adds the rules-refresh timer (2026-11-21)
    assert set(p.stop_argv[4:]) == {p.target, *timers, *p.services, *p.failure_services}
    assert len(p.services) == len(p.failure_services) >= 21


def test_restart_policy_is_bounded_and_documented():
    p = render_group_a_policy(RELEASE)
    text = _dropins(p)[f"{p.services[0]}.d/50-group-a-lifecycle.conf"]
    assert "Restart=on-failure" in text and "StartLimitBurst=4" in text and "StartLimitIntervalSec=300s" in text


def test_stop_time_budget_fits_the_60s_criterion():
    """Spec R2: one stop command stops everything in 1 minute. Target JobTimeoutSec + per-unit TimeoutStopSec must be
    <= 60 s in the worst case. FAIL on HEAD: 50 s + 20 s = 70 s."""
    p = render_group_a_policy(RELEASE)
    target_text = dict(p.files)[p.target]
    job = int(re.search(r"JobTimeoutSec=(\d+)s", target_text).group(1))
    stop = int(re.search(r"TimeoutStopSec=(\d+)s", _dropins(p)[f"{p.services[0]}.d/50-group-a-lifecycle.conf"]).group(1))
    assert job + stop <= 60, f"worst-case stop {job + stop}s exceeds the 60 s criterion"


def test_target_is_not_auto_enabled_on_boot():
    """A stopped target must not come back on reboot unless the operator re-enables it. FAIL on HEAD: the target text
    carries [Install] WantedBy=multi-user.target, so an `enable`d target restarts after a reboot that follows a stop."""
    p = render_group_a_policy(RELEASE)
    target_text = dict(p.files)[p.target]
    assert "[Install]" not in target_text, "target has an [Install] section; a reboot after a stop can restart the group"
