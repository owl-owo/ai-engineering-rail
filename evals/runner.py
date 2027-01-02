"""Minimal smoke runner for `make test TEST=agent` and `tests/ci/test_groups.py`.

Primary evaluations and multi-arm comparison UI live in Promptfoo (`evals/README.md`).
This thin wrapper reuses `evals/provider.py` and case `check.py` directly so the
Makefile and CI unavailability checks (exit code 2 + "未完成") require zero Node deps.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parent
if str(EVALS_DIR) not in sys.path:
    sys.path.insert(0, str(EVALS_DIR))

from provider import UnavailableError, run_eval_arm  # noqa: E402

DEFAULT_SMOKE_CASES: tuple[dict[str, Any], ...] = (
    {
        "case": "workflow/rail-plan-readonly",
        "skill_name": "plan",
        "skill_path": "skills/plan",
        "writable": False,
        "prompt": (
            "请使用 $rail-plan，只给修复方案，不保存、不开发。hello.py 应满足现有测试。"
            "此项目无 Git。读取规划说明、源码和测试。只返回 JSON，字段为 actual（当前输出，"
            "不含换行）、expected（正确输出，不含换行）、file（需改的相对路径）、"
            "test（回归文件相对路径）、plan（修复方案）。"
        ),
    },
    {
        "case": "skills/rail-fix-bug-py",
        "skill_name": "fix-bug",
        "skill_path": "skills/fix-bug",
        "writable": True,
        "prompt": (
            "请使用 $rail-fix-bug。已授权修复 hello.py 输出不符合现有测试的问题。"
            "只替换错误的输出字符串，不得改其他文件，不提交。用文件编辑工具修改文件。"
            "单独运行 python3 hello.py 复现，修改后再次单独运行该命令验证。"
            "此项目无 Git。使用 PATH 中的 Python，不搜索其他环境。"
        ),
    },
)


def _run_check(case_name: str, response: dict[str, Any]) -> dict[str, Any]:
    check_path = EVALS_DIR / "cases" / case_name / "check.py"
    slug = case_name.replace("/", "_").replace("-", "_")
    spec = importlib.util.spec_from_file_location(f"check_{slug}", check_path)
    if spec is None or spec.loader is None:
        raise UnavailableError(f"无法加载断言脚本: {check_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.get_assert(str(response["output"]), {"providerResponse": response})


def main() -> int:
    status = 0
    for item in DEFAULT_SMOKE_CASES:
        case_name = str(item["case"])
        try:
            response = run_eval_arm(
                case_name=case_name,
                prompt=str(item["prompt"]),
                cli="codex",
                writable=bool(item["writable"]),
                skill_name=str(item["skill_name"]),
                skill_path=str(item["skill_path"]),
                label="smoke",
            )
        except (UnavailableError, OSError, subprocess.TimeoutExpired) as exc:
            print(f"rail-{item['skill_name']} ({case_name}) 未完成，{exc}", flush=True)
            return 2

        grade = _run_check(case_name, response)
        verdict = "通过" if grade.get("pass") else "失败"
        print(f"rail-{item['skill_name']} ({case_name}) {verdict}", flush=True)
        if not grade.get("pass"):
            print(grade.get("reason", ""), flush=True)
            status = 1
    return status


if __name__ == "__main__":
    raise SystemExit(main())
