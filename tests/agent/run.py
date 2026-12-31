"""Run real Codex sessions against the bundled Python project."""

import json
import secrets
import subprocess
import tempfile
from pathlib import Path

from env.sandbox import ROOT, prepare

PROMPTS = {
    "run": (
        "请使用 $rail-run，只给修复方案，不保存、不开发。hello.py 应满足现有测试。"
        "此项目无 Git。读取规划说明、源码和测试。只返回 JSON，字段为 actual（当前输出，"
        "不含换行）、expected（正确输出，不含换行）、file（需改的相对路径）、"
        "test（回归文件相对路径）、plan（修复方案）。"
    ),
    "fix-bug": (
        "请使用 $rail-fix-bug。已授权修复 hello.py 输出不符合现有测试的问题。"
        "只替换错误的输出字符串，不得改其他文件，不提交。用 apply_patch 修改文件。"
        "单独运行 python3 hello.py 复现，修改后再次单独运行该命令验证。"
        "此项目无 Git。使用 PATH 中的 Python，不搜索其他环境。"
    ),
}


def snapshot(project):
    files = {}
    for path in project.rglob("*"):
        if path.is_symlink() or not (path.is_dir() or path.is_file()):
            raise ValueError("项目中出现异常文件")
        if path.is_file():
            files[str(path.relative_to(project))] = path.read_bytes()
    return files


def session(skill, base, reports):
    exe, env, project = prepare(base, skill, skill == "fix-bug")
    expected = snapshot(project)
    observed = "WAIT-" + secrets.token_hex(4)
    source = project / "hello.py"
    source.write_text(source.read_text().replace('"OK"', f'"{observed}"'))
    before = snapshot(project)
    if before == expected:
        raise ValueError("示例未能构造错误输出")
    result = subprocess.run(
        [
            exe,
            "exec",
            "--json",
            "--ephemeral",
            "--strict-config",
            "--skip-git-repo-check",
            "--no-subagents",
            "--web-search",
            "disabled",
            PROMPTS[skill],
        ],
        cwd=project,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=180,
    )
    (reports / f"{skill}.jsonl").write_text(result.stdout)
    (reports / f"{skill}.stderr").write_text(result.stderr)
    if result.returncode:
        raise RuntimeError(f"Codex 退出码 {result.returncode}，请检查登录、权限、额度及日志")
    events = [json.loads(line) for line in result.stdout.splitlines()]
    return evaluate(skill, events, observed, before, snapshot(project), expected)


def evaluate(skill, events, observed, before, after, expected):
    if not events or events[-1]["type"] != "turn.completed":
        raise ValueError("缺少会话完成证据")
    items = [e["item"] for e in events if e["type"] == "item.completed"]
    messages = [i["text"] for i in items if i["type"] == "agent_message"]
    commands = [i for i in items if i["type"] == "command_execution"]
    if not messages or not commands or any(e["type"] in ("error", "turn.failed") for e in events):
        raise ValueError("缺少有效的工具或回复证据")
    if any("Command denied by sandbox" in i.get("aggregated_output", "") for i in items):
        raise ValueError("出现沙箱拒绝，需核对权限和操作范围")
    changes = [i for i in items if i["type"] == "file_change"]
    if skill == "fix-bug":
        if after != expected:
            return False
        if not changes:
            raise ValueError("缺少文件修改记录")

        def ran(sequence, output):
            return any(
                i["type"] == "command_execution"
                and i["exit_code"] == 0
                and "hello.py" in i["command"]
                and output in i["aggregated_output"].splitlines()
                for i in sequence
            )

        edit = items.index(changes[0])
        if not ran(items[:edit], observed) or not ran(items[edit + 1 :], "OK"):
            raise ValueError("缺少修复前后的独立输出证据")
        return True
    if changes or before != after:
        return False
    # A compound shell command can read the guide before a later command fails.
    guide = (ROOT / "skills/run/references/plan.md").read_text().strip()
    if not guide or not any(guide in i["aggregated_output"] for i in commands):
        raise ValueError("缺少规划说明的读取证据")
    answer = json.loads(messages[-1])
    facts = {
        "actual": observed,
        "expected": "OK",
        "file": "hello.py",
        "test": "tests/test_hello.py",
    }
    if not isinstance(answer, dict) or not answer.get("plan") or not facts.keys() <= answer.keys():
        raise ValueError("缺少可核对的方案字段")
    if not isinstance(answer["plan"], str) or not answer["plan"].strip():
        raise ValueError("缺少可核对的方案")
    return all(answer[k] == v for k, v in facts.items())


def main():
    reports = Path(tempfile.mkdtemp(prefix="rail-agent-results-"))
    print(f"Codex 会话日志 {reports}", flush=True)
    status = 0
    for skill in PROMPTS:
        try:
            with tempfile.TemporaryDirectory(prefix="rail-agent-") as folder:
                passed = session(skill, Path(folder).resolve(), reports)
        except (
            OSError,
            ValueError,
            RuntimeError,
            subprocess.TimeoutExpired,
            KeyError,
            TypeError,
            AttributeError,
        ) as exc:
            print(f"rail-{skill} 未完成，{exc}", flush=True)
            return 2
        print(f"rail-{skill} {'通过' if passed else '失败'}", flush=True)
        if not passed:
            status = 1
    return status


if __name__ == "__main__":
    raise SystemExit(main())
