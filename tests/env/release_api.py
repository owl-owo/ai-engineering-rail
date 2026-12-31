"""离线模拟 GitHub 和指定提交的版本文件，记录所有发布写入。"""

import json
import subprocess
from copy import deepcopy
from urllib.parse import unquote

from scripts.tools import release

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

_LOG = "# Changelog\n\n" + NOTES + "\n\n## [0.2.0](old)\n\n* old"
_README = (
    "# owl-rail 0.3.0 <!-- x-release-please-version -->\n"
    "tag=v0.3.0  # x-release-please-version\n"
)
_PACKAGE = 'name = "owl-rail"\nversion = "0.3.0"\n'
VERSION_FILES = {
    ".github/.release-please-manifest.json": '{".":"0.3.0"}',
    "CHANGELOG.md": _LOG,
    "plugin.json": '{"version":"0.3.0"}',
    ".claude-plugin/plugin.json": '{"version":"0.3.0"}',
    "pyproject.toml": "[project]\n" + _PACKAGE,
    "uv.lock": "[[package]]\n" + _PACKAGE,
    "README.md": _README,
    "README.en.md": _README,
}


class GitHub:
    def __init__(self, monkeypatch, tmp_path):
        self.patch = monkeypatch
        self.output = tmp_path / "output"
        monkeypatch.setattr(subprocess, "run", self.run)
        monkeypatch.setenv("GITHUB_REPOSITORY", REPO)
        monkeypatch.setenv("GITHUB_OUTPUT", str(self.output))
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
        self.files = VERSION_FILES.copy()

    def expect_blocked(self, sha=A):
        self.execute(sha, blocked=True)
        assert not self.writes

    def tag(self, sha):
        return {"ref": "refs/tags/" + TAG, "object": {"type": "commit", "sha": sha}}

    def run(self, args, **kwargs):
        assert kwargs.get("timeout") and not kwargs.get("shell")
        if args[0] == "git":
            assert args[:2] == ["git", "show"]
            assert args[2].startswith(A + ":")
            path = args[2].split(":", 1)[1]
            return subprocess.CompletedProcess(args, 0, self.files[path])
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

    def execute(self, sha=A, *, blocked=False):
        self.patch.setenv("GITHUB_SHA", sha)
        self.output.write_text("")
        code = release.main()
        assert code == (1 if blocked else 0)
        result = self.output.read_text().strip()
        if blocked:
            assert not result
        return result
