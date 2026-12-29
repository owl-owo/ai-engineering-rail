"""Offline release workflow contract. Every GitHub write goes into a local journal."""

import json
import subprocess
from copy import deepcopy
from urllib.parse import unquote

import pytest

from conftest import ROOT

A, B = "a" * 40, "b" * 40
REPO = "example/rail"
TAG = "v0.3.0"
PENDING, TAGGED = "autorelease: pending", "autorelease: tagged"
NOTES = "## [0.3.0](https://example.org/compare/v0.2.0...v0.3.0) (2026-12-29)\n\n### 新增\n\n* 功能"
PR = {
    "number": 2,
    "title": "chore(main): release 0.3.0",
    "merged_at": "2026-12-29T12:00:00Z",
    "merge_commit_sha": A,
    "base": {"ref": "main"},
    "head": {"ref": "release-please--branches--main", "repo": {"full_name": REPO}},
    "user": {"login": "github-actions[bot]"},
    "labels": [{"name": PENDING}, {"name": "keep"}],
}
RELEASE = {
    "tag_name": TAG,
    "target_commitish": A,
    "name": TAG,
    "body": NOTES,
    "draft": False,
    "prerelease": False,
}


def test_workflow_only_allows_guarded_publication():
    workflow = (ROOT / ".github/workflows/release.yml").read_text()
    assert workflow.count("googleapis/release-please-action@") == 1
    assert "skip-github-release: true" in workflow
    assert "needs: check" in workflow and "group: release-main" in workflow
    assert "ref: ${{ github.sha }}" in workflow
    assert "python3 scripts/release_guard.py" in workflow
    assert "if: steps.decision.outputs.mode == 'candidate'" in workflow
    assert "ref: ${{ needs.prepare.outputs.candidate_sha }}" in workflow


class GitHub:
    def __init__(self):
        self.pages = [[deepcopy(PR)]]
        self.pr = self.pages[0][0]
        self.main = A
        self.moves = []
        self.tags = []
        self.releases = []
        self.writes = []
        self.fail = None
        self.bad_read = None
        self.wrong_tag = False
        self.log = "# Changelog\n\n" + NOTES + "\n\n## [0.2.0](old)\n\n* old"
        self.manifest = '{".":"0.3.0"}'

    def tag(self, sha):
        return {"ref": "refs/tags/" + TAG, "object": {"type": "commit", "sha": sha}}

    def run(self, args, **kwargs):
        assert kwargs.get("timeout") and not kwargs.get("shell")
        if args[0] == "git":
            assert args[:2] == ["git", "show"]
            text = {
                A + ":CHANGELOG.md": self.log,
                A + ":.release-please-manifest.json": self.manifest,
            }
            return subprocess.CompletedProcess(args, 0, text[args[2]])
        assert args[:2] == ["gh", "api"]
        path = unquote(next(x for x in args if x.startswith("repos/")))
        assert path.startswith(f"repos/{REPO}/")
        path = path.removeprefix(f"repos/{REPO}/")
        method = args[args.index("-X") + 1] if "-X" in args else "GET"
        if method != "GET":
            self.writes.append((method, path))
            if self.fail == path:
                raise subprocess.CalledProcessError(1, args)
            data = json.loads(kwargs["input"]) if "--input" in args else {}
            result = self.write(method, path, data)
        elif self.bad_read is not None:
            if isinstance(self.bad_read, Exception):
                raise self.bad_read
            return subprocess.CompletedProcess(args, 0, self.bad_read)
        elif path == "git/ref/heads/main":
            result = {
                "object": {"type": "commit", "sha": self.moves.pop(0) if self.moves else self.main}
            }
        elif path == "pulls/2":
            result = self.pr
        else:
            assert "--paginate" in args and "--slurp" in args
            if path.startswith("pulls?"):
                assert "base=main" in path and "state=closed" in path
                result = self.pages
            elif path.startswith("git/matching-refs/tags/" + TAG):
                result = [self.tags]
            else:
                assert path.split("?")[0] == "releases"
                result = [self.releases]
        return subprocess.CompletedProcess(args, 0, json.dumps(result))

    def write(self, method, path, data):
        if method == "DELETE":
            assert path == f"issues/2/labels/{PENDING}"
            self.pr["labels"].remove({"name": PENDING})
            return self.pr["labels"]
        assert method == "POST"
        if path == "git/refs":
            assert not self.tags and data == {"ref": "refs/tags/" + TAG, "sha": A}
            self.tags.append(self.tag(B if self.wrong_tag else A))
            return self.tag(A)
        if path == "releases":
            assert self.tags == [self.tag(A)] and not self.releases
            assert data == {**RELEASE, "make_latest": "true"}
            self.releases.append(RELEASE.copy())
            return self.releases[0]
        assert path == "issues/2/labels" and data == {"labels": [TAGGED]}
        assert self.releases and {"name": TAGGED} not in self.pr["labels"]
        self.pr["labels"].append({"name": TAGGED})
        return self.pr["labels"]


@pytest.fixture
def github(monkeypatch, tmp_path):
    from scripts import release_guard

    api = GitHub()
    monkeypatch.setattr(subprocess, "run", api.run)
    monkeypatch.setenv("GITHUB_REPOSITORY", REPO)
    output = tmp_path / "output"
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))

    def execute(sha=A, *, blocked=False):
        monkeypatch.setenv("GITHUB_SHA", sha)
        output.write_text("")
        code = release_guard.main()
        assert code == (1 if blocked else 0)
        result = output.read_text().strip()
        if blocked:
            assert not result
        return result

    api.execute = execute
    return api


@pytest.mark.parametrize("labels", [[], [{"name": "bug"}]])
def test_ordinary_push_only_maintains_candidate(github, labels):
    github.pr["labels"] = labels
    github.pr["head"]["ref"] = "feature"
    assert github.execute() == "mode=candidate"
    assert not github.writes


def test_closed_unmerged_pr_and_old_tagged_pr_are_ignored(github):
    github.pr["merged_at"] = None
    github.pages.append([dict(PR, number=1, merge_commit_sha=B, labels=[{"name": TAGGED}])])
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
    # T07–T09: B's message and A's failure cause are irrelevant to authorization.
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
    github.execute(blocked=True)
    assert not github.writes


def test_main_moves_before_writing(github):
    github.moves = [A, B]
    github.execute(blocked=True)
    assert not github.writes


@pytest.mark.parametrize("sha", ["", "abc", "0" * 40, "g" * 40, A + "\n"])
def test_invalid_sha(github, sha):
    github.execute(sha, blocked=True)
    assert not github.writes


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
    github.execute(blocked=True)
    assert not github.writes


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
    github.execute(blocked=True)
    assert not github.writes


@pytest.mark.parametrize(
    "log",
    ["", "## [0.4.0](foo)", NOTES + "\n" + NOTES, "## [0.4.0](foo)\n" + NOTES, "## [0.3.0](link)"],
)
def test_invalid_changelog(github, log):
    github.log = log
    github.execute(blocked=True)
    assert not github.writes


def test_invalid_manifest(github):
    github.manifest = '{".":"0.3.0/other"}'
    github.execute(blocked=True)
    assert not github.writes


def test_existing_tag_conflict(github):
    github.tags = [github.tag(B)]
    github.execute(blocked=True)
    assert not github.writes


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
    github.execute(blocked=True)
    assert not github.writes


def test_release_without_tag(github):
    github.releases = [RELEASE.copy()]
    github.execute(blocked=True)
    assert not github.writes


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
