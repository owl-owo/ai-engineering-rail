"""在宿主调用工具之前，根据本次请求返回允许、询问或拒绝建议。

【流程位置】
宿主准备调用工具 → 匹配 PreToolUse 钩子 → 本脚本判断 → 宿主处理决定。
Antigravity 通过 hooks.json 注册，Claude Code 由安装器注册。
当前 Codex 安装路径不注册此钩子。触发与否取决于宿主配置和事件类型。

【输入与处理】
从标准输入读取一次 JSON 请求，兼容 toolCall 和 tool_name 两类事件。
Shell 请求按命令模式识别危险操作。文件请求检查人工解锁标记、
已知工作区边界、受保护的工程文件和已有测试的编辑片段。

【输出与边界】
向标准输出写入 JSON，decision 为 allow、ask 或 deny，必要时附带原因。
脚本本身不执行请求。退出码为零不代表允许操作，宿主需要读取 decision。
缺失或无法解析的请求可能返回 allow。模式匹配无法覆盖所有命令语义，
也无法检查宿主没有发送的事件。
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

DANGEROUS_CMD_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bgit\s+reset\s+--hard\b"), "禁止 git reset --hard"),
    (
        re.compile(r"\bgit\s+push\b[^\n;&|]*(?:--force(?:-with-lease)?|(?<!\S)-[a-zA-Z]*f\b)"),
        "禁止强推分支 (git push --force / -f)",
    ),
    (
        re.compile(r"\bgit\s+commit\b[^\n;&|]*(?:--no-verify|(?<!\S)-n\b)"),
        "禁止使用 --no-verify 绕过 pre-commit 门禁",
    ),
    (
        re.compile(
            r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*\s+(?:/(?:\s|$)|~(?:/|\s|$)|\$HOME(?:/|\s|$))"
        ),
        "禁止高危递归删除根目录或家目录",
    ),
    (
        re.compile(
            r"\brm\s+-[a-zA-Z]*f[a-zA-Z]*r[a-zA-Z]*\s+(?:/(?:\s|$)|~(?:/|\s|$)|\$HOME(?:/|\s|$))"
        ),
        "禁止高危递归删除根目录或家目录",
    ),
    (
        re.compile(r"\brm\b[^\n;&|]*(?:\.db\b|ledger\.db\b|(?<!\S)(?:\./)?tests(?:/|\s|$))"),
        "禁止删除数据库文件或 tests/ 目录",
    ),
    (
        re.compile(r"\bALLOW_TEST_MODIFY\s*=\s*1\b"),
        "禁止在命令中自行注入 ALLOW_TEST_MODIFY=1 绕过测试护栏",
    ),
    (
        re.compile(r"\.rail-unlock\b"),
        "禁止由 Agent 自动创建或修改 .rail-unlock（须由人工在终端操作）",
    ),
)

SHELL_TOOL_NAMES = frozenset({"run_command", "Bash"})
WRITE_TOOL_NAMES = frozenset({"write_file", "write_to_file", "Write"})

TEST_FILE_NAME_RE = re.compile(
    r"(?:^test_[^/]+\.[^/]+$|[^/]+(?:_test|\.(?:test|spec))\.[^/]+$)",
    re.IGNORECASE,
)

UNLOCK_MARKER = ".rail-unlock"
GUARDRAIL_FILES = frozenset(
    {
        "hooks.json",
        ".agents/hooks.json",
        ".pre-commit-config.yaml",
    }
)


def _extract_tool_and_args(payload: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Normalize Antigravity and Claude Code PreToolUse payloads."""
    tool_call = payload.get("toolCall")
    if isinstance(tool_call, dict):
        name = str(tool_call.get("name") or "")
        args = tool_call.get("args")
        if isinstance(args, dict):
            return name, args

    tool_name = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if isinstance(tool_name, str) and isinstance(tool_input, dict):
        return tool_name, tool_input

    return "", {}


def _extract_workspace_roots(payload: dict[str, Any]) -> list[Path]:
    """Collect active workspace root paths from hook payload (`cwd` / `workspacePaths`)."""
    roots: list[Path] = []
    raw_cwd = payload.get("cwd")
    if isinstance(raw_cwd, str) and raw_cwd.strip():
        roots.append(Path(raw_cwd).expanduser().resolve())
    raw_ws = payload.get("workspacePaths")
    if isinstance(raw_ws, list):
        for item in raw_ws:
            if isinstance(item, str) and item.strip():
                resolved = Path(item).expanduser().resolve()
                if resolved not in roots:
                    roots.append(resolved)
    return roots


def _resolve_target_path(raw_path: str, roots: list[Path]) -> Path:
    path_obj = Path(raw_path).expanduser()
    if path_obj.is_absolute():
        return path_obj.resolve()
    base = roots[0] if roots else Path.cwd()
    return (base / path_obj).resolve()


def _containing_workspace(resolved_target: Path, roots: list[Path]) -> Path | None:
    for root in roots:
        if resolved_target == root or resolved_target.is_relative_to(root):
            return root
    return None


def _normalize_rel_path(raw_path: str) -> str:
    cleaned = raw_path.replace("\\", "/").strip()
    if cleaned.startswith("./"):
        cleaned = cleaned[2:]
    return cleaned


def _is_test_path(raw_path: str) -> bool:
    norm = _normalize_rel_path(raw_path)
    if "/tests/" in norm or norm.startswith("tests/"):
        return True
    return bool(TEST_FILE_NAME_RE.search(Path(norm).name))


def _is_guardrail_path(raw_path: str) -> bool:
    norm = _normalize_rel_path(raw_path)
    if norm in GUARDRAIL_FILES or any(norm.endswith(f"/{g}") for g in GUARDRAIL_FILES):
        return True
    if "language-packs" in Path(norm).parts and Path(norm).name == "runner.py":
        return True
    return "/scripts/" in norm or norm.startswith("scripts/")


def _is_unlock_file(raw_path: str) -> bool:
    return Path(raw_path).name == UNLOCK_MARKER


def _extract_edit_pairs(args: dict[str, Any]) -> list[tuple[str, str]]:
    """Collect all (target, replacement) pairs across single and batch edit tools."""
    pairs: list[tuple[str, str]] = []

    single_target = args.get("Target") or args.get("TargetContent") or args.get("old_string")
    single_repl = (
        args.get("Replacement") or args.get("ReplacementContent") or args.get("new_string")
    )
    if single_target is not None or single_repl is not None:
        pairs.append((str(single_target or ""), str(single_repl or "")))

    for list_key, t_keys, r_keys in (
        ("Edits", ("Target", "TargetContent"), ("Replacement", "ReplacementContent")),
        ("ReplacementChunks", ("TargetContent", "Target"), ("ReplacementContent", "Replacement")),
        ("edits", ("old_string", "Target"), ("new_string", "Replacement")),
    ):
        items = args.get(list_key)
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict):
                continue
            t_val = next((item[k] for k in t_keys if k in item and item[k] is not None), "")
            r_val = next((item[k] for k in r_keys if k in item and item[k] is not None), "")
            pairs.append((str(t_val), str(r_val)))

    return pairs


def _check_test_edit_pairs(pairs: list[tuple[str, str]]) -> str | None:
    """Language-agnostic structural guard: allow pure append, deny mutating existing tests."""
    for target_text, replacement in pairs:
        norm_target = target_text.strip()
        if not norm_target:
            continue
        if not replacement.lstrip().startswith(norm_target):
            return (
                "严格模式下禁止未授权删改既有测试代码（仅允许末尾追加新测试）；"
                "如需修改旧测试请由人工开启 .rail-unlock 或设置 ALLOW_TEST_MODIFY=1"
            )
    return None


def evaluate_tool_call(payload: dict[str, Any]) -> tuple[str, str]:
    """Return ('allow'|'deny'|'ask', reason) for a PreToolUse hook payload."""
    name, args = _extract_tool_and_args(payload)
    if not name:
        return "allow", ""

    if name in SHELL_TOOL_NAMES:
        cmd = str(args.get("CommandLine") or args.get("command") or "")
        for pat, desc in DANGEROUS_CMD_PATTERNS:
            if pat.search(cmd):
                return "deny", f"安全红线拦截高危命令（{desc}）: {cmd}"
        return "allow", ""

    target_path = str(
        args.get("Path")
        or args.get("TargetFile")
        or args.get("file_path")
        or args.get("path")
        or ""
    )
    if not target_path:
        return "allow", ""

    if _is_unlock_file(target_path):
        return "deny", "禁止由 Agent 直接创建或修改 .rail-unlock（须由人工在终端开关）"

    roots = _extract_workspace_roots(payload)
    if roots:
        resolved_target = _resolve_target_path(target_path, roots)
        active_ws = _containing_workspace(resolved_target, roots)
        if active_ws is None:
            return "ask", f"目标路径超出当前工作目录范围，需要人工确认: {target_path}"
        if (active_ws / UNLOCK_MARKER).exists():
            return "allow", ""

    if _is_guardrail_path(target_path):
        return "ask", f"修改工程护栏文件需要人工确认: {target_path}"

    if os.environ.get("ALLOW_TEST_MODIFY") == "1":
        return "allow", ""

    if _is_test_path(target_path):
        if name in WRITE_TOOL_NAMES:
            overwrite = bool(args.get("Overwrite")) or name == "Write"
            resolved = Path(target_path)
            if overwrite and (resolved.exists() or bool(args.get("Overwrite"))):
                return "deny", f"禁止整文件覆写既有测试文件以防清空断言: {target_path}"

        pairs = _extract_edit_pairs(args)
        reason = _check_test_edit_pairs(pairs)
        if reason is not None:
            return "deny", reason

    return "allow", ""


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        payload = json.loads(raw) if raw else {}
        if not isinstance(payload, dict):
            payload = {}
    except Exception:
        print(json.dumps({"decision": "allow"}))
        return 0

    decision, reason = evaluate_tool_call(payload)
    out: dict[str, str] = {"decision": decision}
    if reason:
        out["reason"] = reason
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
