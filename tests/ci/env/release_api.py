"""在临时 Git 仓库执行工作流的发布步骤，用本地命令代替 GitHub 和 npx。"""

import json
import os
import subprocess
from textwrap import dedent

from cases.env.helpers import ROOT

WORKFLOW = (ROOT / ".github/workflows/release.yml").read_text()
REPO = "example/owl-rail"


class GitHub:
    def __init__(self, repo):
        self.repo = repo
        self.sha = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=repo, text=True
        ).strip()
        self.pr = {
            "merged_at": "2026-12-30T12:00:00Z",
            "merge_commit_sha": self.sha,
            "base": {"ref": "main"},
            "head": {"ref": "develop", "repo": {"full_name": REPO}},
        }
        self.calls = repo / "publish-args"

    def execute(self, *, sha=None, main=None, pulls=None, fail="", publish_status=0):
        # 保留实际的 git 和 jq，模拟外部命令的返回值和退出状态。
        script = """
        gh() {
          [[ "$1" == api && "$2" != "$FAIL" ]] || return 1
          case "$2" in
            "repos/$GITHUB_REPOSITORY/commits/$GITHUB_SHA/pulls") echo "$PULLS" ;;
            "repos/$GITHUB_REPOSITORY/git/ref/heads/main")
              [[ "$3" == --jq && "$4" == .object.sha ]] || return 1
              echo "$MAIN_SHA" ;;
            *) return 1 ;;
          esac
        }
        npx() {
          printf '%s\\n' "$@" >> publish-args
          return "$PUBLISH_STATUS"
        }
        """
        step = dedent(WORKFLOW.split("        run: |\n", 1)[1])
        return subprocess.run(
            ["bash", "-c", script + step],
            cwd=self.repo,
            env={
                "PATH": os.environ["PATH"],
                "GITHUB_REPOSITORY": REPO,
                "GITHUB_SHA": self.sha if sha is None else sha,
                "MAIN_SHA": self.sha if main is None else main,
                "PULLS": json.dumps([self.pr] if pulls is None else pulls),
                "FAIL": fail,
                "PUBLISH_STATUS": str(publish_status),
            },
            text=True,
            capture_output=True,
        )
