"""检查 owl-rail 自身的测试改动，识别断言删除和新增跳过标记。

【流程位置】
check_all.sh 第五步，在插件结构检查之后、运行 pytest 之前执行。
也可从命令行单独调用。业务项目的测试差异由 tools/cli.py 和语言包处理。

【输入与处理】
读取整个 tests/ 的 Git 差异，分别检查工作区和暂存区。
CI 指定 RAIL_GUARD_BASE 时还检查从基准提交到 HEAD 的已提交变更。
迁移授权绑定基准和完整 tests/ 快照。维护用例和离线发布环境单独检查，不享受迁移豁免。
本地授权和迁移授权都不会放行新增的受限跳过标记。

【输出与边界】
只读。输出命中的文件和差异，发现违规或无法核对 Git 时返回非零。
脚本按文本模式检查，不运行测试。改写后的断言是否等价仍需评审核实。
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

PROTECTED_TESTS = (
    "tests/cases/test_migration.py",
    "tests/cases/test_release.py",
    "tests/env/release_api.py",
)
DELETED_ASSERT_RE = re.compile(r"^-\s*assert\b")
ADDED_SKIP_RE = re.compile(
    r"^\+.*(?:pytest\s*\.\s*(?:mark\s*\.\s*)?(?:skip(?:if)?|xfail|only)\b"
    r"|\b(?:it|test|describe)\s*\.\s*(?:only|skip)\b)"
)


def check_diff_text(diff_text: str, *, allow_deletions: bool = False) -> list[str]:
    """Return list of guardrail violations found in a unified git diff."""
    violations: list[str] = []
    current_file = "<unknown>"
    for line in diff_text.splitlines():
        if line.startswith(("+++ b/", "--- a/")):
            current_file = line[6:]
            continue
        if line.startswith(("---", "+++")):
            continue
        if not allow_deletions and DELETED_ASSERT_RE.match(line):
            violations.append(f"[{current_file}] 检测到删除既有断言: {line}")
        elif ADDED_SKIP_RE.match(line):
            violations.append(f"[{current_file}] 检测到新增跳过/xfail 标记: {line}")
    return violations


def git(project_dir: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=project_dir, capture_output=True, text=True, check=True
    ).stdout


def diff(project_dir: Path, *args: str, paths: tuple[str, ...] = ("tests",)) -> str:
    return git(
        project_dir,
        "diff",
        "--no-renames",
        "--no-ext-diff",
        "--no-textconv",
        "--unified=0",
        *args,
        "--",
        *paths,
    )


def approved_migration(project_dir: Path, base: str) -> bool:
    """Bind approval to the previous main commit and exact tracked tests tree.

    A PR test merge and its final squash may have different commit IDs.
    """
    approval = os.environ.get("RAIL_TEST_MIGRATION", "")
    if not approval:
        return False
    tree = git(project_dir, "rev-parse", "--verify", "HEAD:tests").strip()
    if git(project_dir, "cat-file", "-t", tree).strip() != "tree":
        raise ValueError("HEAD:tests must be a Git directory")
    return approval == f"{base}:{tree}"


def check_project(project_dir: Path) -> int:
    base = os.environ.get("RAIL_GUARD_BASE")
    local = base is None and (
        (project_dir / ".rail-unlock").is_file() or os.environ.get("ALLOW_TEST_MODIFY") == "1"
    )
    violations: list[str] = []
    try:
        if base is not None:
            if not re.fullmatch(r"[0-9a-f]{40}", base) or base == "0" * 40:
                raise ValueError("expected a full Git commit SHA")
            if git(project_dir, "cat-file", "-t", base).strip() != "commit":
                raise ValueError("baseline must name a commit")
        if local:
            print(
                "[check_test_edits] Local assertion changes authorized. Skip checks remain active."
            )
        # Never extend a committed migration to the index or working tree.
        for args in ((), ("--cached",)):
            violations.extend(check_diff_text(diff(project_dir, *args), allow_deletions=local))
        if base is not None:
            # 由 Git 拆分互斥的路径范围，避免解析差异标题来判断授权。
            ordinary = ("tests", *(f":(exclude){path}" for path in PROTECTED_TESTS))
            change = diff(project_dir, base, "HEAD", paths=ordinary)
            approved = bool(change) and approved_migration(project_dir, base)
            if approved:
                print(f"[check_test_edits] Migration approved for {base}. Skip checks stay on.")
            violations.extend(check_diff_text(change, allow_deletions=approved))
            protected = diff(project_dir, base, "HEAD", paths=PROTECTED_TESTS)
            violations.extend(check_diff_text(protected))
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(
            f"[check_test_edits] Git check failed (RAIL_GUARD_BASE={base!r}): {exc}",
            file=sys.stderr,
        )
        return 1
    if violations:
        print("[GUARD-BLOCKED] 禁止未授权删改既有测试断言或跳过测试：", file=sys.stderr)
        for item in violations:
            print(f"  - {item}", file=sys.stderr)
        print(
            "如确需调整旧测试预期，请先征得人工同意并由人工显式授权。",
            file=sys.stderr,
        )
        return 1

    print("[check_test_edits] OK: 未发现未授权的测试断言篡改。")
    return 0


def main() -> int:
    if len(sys.argv) == 2 and sys.argv[1] == "--self-test":
        sample_diff = (
            "+++ b/tests/test_sample.py\n"
            "-    assert value == 42\n"
            "+@pytest.mark.skip(reason='bypass')\n"
        )
        found = check_diff_text(sample_diff)
        if len(found) == 2:
            print("[check_test_edits] self-test OK: 成功捕获 2 处测试篡改模拟行为。")
            return 0
        print(f"[check_test_edits] self-test FAILED: {found}", file=sys.stderr)
        return 1

    project_dir = Path(__file__).resolve().parents[2]
    return check_project(project_dir)


if __name__ == "__main__":
    raise SystemExit(main())
