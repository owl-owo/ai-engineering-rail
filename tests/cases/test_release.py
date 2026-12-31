"""检查发布来源、版本一致性、冲突与中断恢复，不连接远端。"""

import subprocess
import time
from unittest.mock import Mock

import pytest
from scripts.tools import release

from env.helpers import ROOT
from env.release_api import A, B, NOTES, PENDING, PR, RELEASE, REPO, TAGGED, VERSION_FILES


def test_workflow_only_allows_guarded_publication():
    workflow = (ROOT / ".github/workflows/release.yml").read_text()
    assert "  push:\n    branches: [main]" in workflow
    assert workflow.count("uses: ./.github/workflows/ci.yml") == 2
    assert "base: ${{ github.event.before }}" in workflow
    assert "base: ${{ github.sha }}" in workflow
    assert workflow.count("googleapis/release-please-action@") == 1
    assert "config-file: .github/release-please-config.json" in workflow
    assert "manifest-file: .github/.release-please-manifest.json" in workflow
    assert "skip-github-release: true" in workflow
    assert "needs: check" in workflow and "group: release-main" in workflow
    assert "ref: ${{ github.sha }}" in workflow
    assert "python3 scripts/tools/release.py" in workflow
    assert "if: steps.decision.outputs.mode == 'candidate'" in workflow
    assert "ref: ${{ needs.prepare.outputs.candidate_sha }}" in workflow


@pytest.mark.parametrize("labels", [[], [{"name": "bug"}]])
def test_ordinary_push_only_maintains_candidate(github, labels):
    github.pr.update(labels=labels, head={"ref": "feature"})
    old = dict(PR, merge_commit_sha=B, labels=[{"name": TAGGED}])
    github.pages.append([dict(PR, merged_at=None), old])
    assert github.execute() == "mode=candidate"
    assert not github.writes


def test_publish_and_repeat(github):
    assert github.execute() == "mode=publish"
    assert github.writes == [
        ("POST", "git/refs"),
        ("POST", "releases"),
        ("POST", "issues/2/labels"),
        ("DELETE", f"issues/2/labels/{PENDING}"),
    ]
    assert github.pr["labels"] == [{"name": "keep"}, {"name": TAGGED}]
    assert github.execute() == "mode=complete"
    assert len(github.writes) == 4


@pytest.mark.parametrize("pages", [1, 2], ids=["first_page", "later_page"])
def test_cross_push_never_releases_old_merge(github, capsys, pages):
    # B's message and A's failure cause are irrelevant to authorization.
    github.main = B
    if pages == 2:
        github.pages.insert(0, [dict(PR, number=1, labels=[])])
    github.execute(B, blocked=True)
    error = capsys.readouterr().err
    assert A in error and B in error and "#2" in error
    assert not github.writes


def test_superseded_run(github):
    github.main = B
    assert github.execute() == "mode=skip"
    assert not github.writes


def test_multiple_pending_across_pages(github):
    github.pages.append([dict(PR, number=3, merge_commit_sha=B)])
    github.expect_blocked()


def test_main_moves_before_writing(github):
    github.moves = [A, B]
    github.expect_blocked()


@pytest.mark.parametrize("sha", ["", "abc", "0" * 40, "g" * 40, A + "\n"])
def test_invalid_sha(github, sha):
    github.expect_blocked(sha)


@pytest.mark.parametrize(
    "bad",
    [
        subprocess.TimeoutExpired("gh", 60),
        subprocess.CalledProcessError(1, "gh", stderr="HTTP 403"),
        subprocess.CalledProcessError(1, "gh", stderr="HTTP 500"),
        "invalid json",
        "{}",
        "null",
    ],
)
def test_failed_read(github, bad):
    github.bad_read = bad
    github.expect_blocked()


@pytest.mark.parametrize(
    "field,value",
    [
        ("head", {"ref": "foreign", "repo": {"full_name": REPO}}),
        ("head", {"ref": PR["head"]["ref"], "repo": {"full_name": "fork/rail"}}),
        ("base", {"ref": "other"}),
        ("user", {"login": "other"}),
        ("number", None),
        ("merge_commit_sha", "bad"),
        ("merged_at", ""),
        ("labels", None),
        ("title", "chore(main): release 0.4.0"),
    ],
)
def test_invalid_pending_pr(github, field, value):
    github.pr[field] = value
    github.expect_blocked()


@pytest.mark.parametrize(
    "log",
    ["", "## [0.4.0](foo)", NOTES + "\n" + NOTES, "## [0.4.0](foo)\n" + NOTES, "## [0.3.0](link)"],
)
def test_invalid_changelog(github, log):
    github.files["CHANGELOG.md"] = log
    github.expect_blocked()


def test_invalid_manifest(github):
    github.files[".github/.release-please-manifest.json"] = '{".":"0.3.0/other"}'
    github.expect_blocked()


def test_existing_tag_conflict(github):
    github.tags = [github.tag(B)]
    github.expect_blocked()


def test_wrong_tag_after_create(github):
    github.wrong_tag = True
    github.execute(blocked=True)
    assert github.writes == [("POST", "git/refs")]


@pytest.mark.parametrize(
    "change",
    [{"body": "different"}, {"draft": True}, {"prerelease": True}, {"target_commitish": B}],
)
def test_existing_release_conflict(github, change):
    github.tags = [github.tag(A)]
    github.releases = [{**RELEASE, **change}]
    github.expect_blocked()


def test_release_without_tag(github):
    github.releases = [RELEASE.copy()]
    github.expect_blocked()


@pytest.mark.parametrize(
    "failure", ["git/refs", "releases", "issues/2/labels", f"issues/2/labels/{PENDING}"]
)
def test_retry_resumes_at_failed_write(github, failure):
    github.fail = failure
    github.execute(blocked=True)
    assert github.writes[-1][1] == failure
    attempted = len(github.writes)
    github.fail = None
    github.execute()
    assert github.writes[attempted][1] == failure
    assert len(github.writes) == 5
    assert github.tags == [github.tag(A)] and github.releases == [RELEASE]
    assert github.pr["labels"] == [{"name": "keep"}, {"name": TAGGED}]


@pytest.mark.parametrize("misses", [0, 1, 2, 3, 4])
def test_visibility_after_creation(github, monkeypatch, misses):
    waits = []
    monkeypatch.setattr(time, "sleep", waits.append)
    visible = Mock(side_effect=[False] * (1 + misses) + [True])
    monkeypatch.setattr(release, "release_exists", visible)
    github.execute(blocked=misses == 4)
    assert waits == [1, 2, 4][:misses]
    assert visible.call_count == 2 + len(waits)
    assert github.writes.count(("POST", "releases")) == 1
    assert github.writes.count(("POST", "git/refs")) == 1
    assert ({"name": PENDING} in github.pr["labels"]) == (misses == 4)
    if misses == 4:
        assert len(github.writes) == 2


@pytest.mark.parametrize(
    "existing,error",
    [
        (True, False),
        (False, ValueError("conflict")),
        (False, subprocess.CalledProcessError(1, "gh")),
    ],
)
def test_no_retry_on_conflict_or_missing_existing_release(github, monkeypatch, existing, error):
    if existing:
        github.tags = [github.tag(A)]
        github.releases = [RELEASE.copy()]
    sleep = Mock()
    visible = Mock(side_effect=[existing, error])
    monkeypatch.setattr(time, "sleep", sleep)
    monkeypatch.setattr(release, "release_exists", visible)
    github.execute(blocked=True)
    sleep.assert_not_called()
    assert visible.call_count == 2
    assert github.writes == ([] if existing else [("POST", "git/refs"), ("POST", "releases")])


def test_checked_out_release_metadata():
    """Run on PR merges, main pushes and release-please candidate snapshots."""
    release.release_metadata(lambda name: (ROOT / name).read_text(encoding="utf-8"))
    for name in ("README.md", "README.en.md"):
        readme = (ROOT / name).read_text()
        assert '[ "$tag" = v0.1.0 ] && tag=v0.1' in readme
        assert 'git clone --branch "$tag" --depth 1' in readme


@pytest.mark.parametrize("path", VERSION_FILES)
def test_version_drift_stops_before_first_write(github, path):
    github.files[path] = github.files[path].replace("0.3.0", "0.4.0")
    github.expect_blocked()


@pytest.mark.parametrize("path", ["uv.lock", "README.md", "README.en.md"])
def test_ambiguous_versions_are_blocked(github, path):
    github.files[path] *= 2
    github.expect_blocked()


@pytest.mark.parametrize("path", ["README.md", "README.en.md"])
def test_stale_install_tag_alone_is_blocked(github, path):
    github.files[path] = github.files[path].replace("tag=v0.3.0", "tag=v0.2.0")
    github.expect_blocked()
