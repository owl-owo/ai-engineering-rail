"""Exercise delayed Release visibility without sleeping or contacting GitHub."""

import subprocess
import time
from unittest.mock import Mock

import pytest
from scripts import release_guard

from test_release_guard import PENDING, RELEASE
from test_release_guard import github as github


@pytest.fixture
def delays(monkeypatch):
    waits = []
    monkeypatch.setattr(time, "sleep", waits.append)
    return waits


@pytest.mark.parametrize(
    "misses,expected", [(0, []), (1, [1]), (2, [1, 2]), (3, [1, 2, 4]), (4, [1, 2, 4])]
)
def test_visibility_after_creation(github, delays, monkeypatch, misses, expected):
    # The first lookup is the preflight check, before the single creation request.
    visible = Mock(side_effect=[False] + [False] * misses + [True])
    monkeypatch.setattr(release_guard, "release_exists", visible)
    exhausted = misses == 4
    github.execute(blocked=exhausted)
    assert delays == expected
    assert visible.call_count == 2 + len(expected)
    assert github.writes.count(("POST", "releases")) == 1
    assert github.writes.count(("POST", "git/refs")) == 1
    assert ({"name": PENDING} in github.pr["labels"]) == exhausted
    if exhausted:
        assert len(github.writes) == 2


@pytest.mark.parametrize(
    "error", [ValueError("conflicting SHA"), subprocess.CalledProcessError(1, "gh")]
)
def test_verification_errors_stop_immediately(github, delays, monkeypatch, error):
    visible = Mock(side_effect=[False, error])
    monkeypatch.setattr(release_guard, "release_exists", visible)
    github.execute(blocked=True)
    assert not delays and visible.call_count == 2
    assert github.writes == [("POST", "git/refs"), ("POST", "releases")]


def test_existing_release_is_not_retried(github, delays, monkeypatch):
    github.tags = [github.tag(github.main)]
    github.releases = [RELEASE.copy()]
    visible = Mock(side_effect=[True, False])
    monkeypatch.setattr(release_guard, "release_exists", visible)
    github.execute(blocked=True)
    assert not delays and visible.call_count == 2
    assert not github.writes
