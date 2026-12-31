"""发布只允许通过门禁、来源正确、仍在 main 顶端的合并提交。"""

import pytest

from ci.env.release_api import REPO, WORKFLOW


def test_release_requires_the_gate_on_the_pushed_commit():
    trigger, jobs = WORKFLOW.split("jobs:\n")
    assert "on:\n  push:\n    branches: [main]" in trigger
    check, release = jobs.split("\n  release:\n")
    assert "  check:\n    uses: ./.github/workflows/ci.yml" in check
    assert "ref: ${{ github.sha }}" in check
    assert "base: ${{ github.event.before }}" in check
    assert "needs: check" in release and "group: release-main" in release
    assert "if: github.event.forced == false && github.event.deleted == false" in release
    assert "ref: ${{ github.sha }}" in release and "fetch-depth: 0" in release
    assert "continue-on-error" not in WORKFLOW
    assert "release-please" not in WORKFLOW


def test_checked_merge_publishes_only_to_github(github):
    result = github.execute()
    assert result.returncode == 0, result.stderr
    args = github.calls.read_text().splitlines()
    assert args[1].startswith("semantic-release@")
    assert args[args.index("--branches") + 1] == "main"
    assert args[args.index("--plugins") + 1 :] == [
        "@semantic-release/commit-analyzer",
        "@semantic-release/release-notes-generator",
        "@semantic-release/github",
    ]


@pytest.mark.parametrize(
    "change",
    [
        {"merged_at": None},
        {"merge_commit_sha": "a" * 40},
        {"base": {"ref": "develop"}},
        {"head": {"ref": "feature", "repo": {"full_name": REPO}}},
        {"head": {"ref": "develop", "repo": {"full_name": "fork/owl-rail"}}},
        {"head": {"ref": "develop", "repo": None}},
    ],
)
def test_unrelated_pr_never_authorizes_publication(github, change):
    github.pr.update(change)
    assert github.execute().returncode != 0
    assert not github.calls.exists()


def test_direct_push_is_blocked(github):
    assert github.execute(pulls=[]).returncode != 0
    assert not github.calls.exists()


def test_checkout_must_match_checked_sha_even_if_pr_and_main_agree(github):
    other = "b" * 40
    github.pr["merge_commit_sha"] = other
    assert github.execute(sha=other, main=other).returncode != 0
    assert not github.calls.exists()


def test_superseded_run_does_not_publish(github):
    result = github.execute(main="b" * 40)
    assert result.returncode == 0 and "main moved" in result.stdout
    assert not github.calls.exists()


@pytest.mark.parametrize("endpoint", ["commits/{sha}/pulls", "git/ref/heads/main"])
def test_api_error_fails_closed(github, endpoint):
    path = endpoint.format(sha=github.sha)
    assert github.execute(fail=f"repos/{REPO}/{path}").returncode != 0
    assert not github.calls.exists()


def test_publish_failure_is_not_silently_retried(github):
    assert github.execute(publish_status=23).returncode == 23
    assert github.calls.read_text().count("semantic-release@") == 1
