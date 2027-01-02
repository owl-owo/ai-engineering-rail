"""Thin Promptfoo Python provider & shared stdlib helpers for `evals/`.

Runs `codex exec` or `claude -p` inside a disposable `/tmp` project copy with an
isolated `$HOME` containing only the target arm's skill(s), extracts real
`tokenUsage` + command traces, and returns JSON-serializable metadata for
`check.py` (`type: python`) assertions.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

EVALS_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVALS_DIR.parent
PROJECTS_DIR = EVALS_DIR / "projects"

SKIP_DIRS = frozenset(
    {".git", ".claude", ".agents", "build", "node_modules", "__pycache__", ".pytest_cache"}
)
CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*\n(.*?)\n```\s*$", re.DOTALL)


class UnavailableError(RuntimeError):
    """Raised when CLI, credentials, quota, or trace evidence is unavailable."""


# ── Shared deterministic helpers (reused by case setup.py & check.py) ────────


def snapshot_hashes(project_dir: Path) -> dict[str, str]:
    """Return JSON-serializable `{rel_path: sha256}` snapshot skipping caches/VCS."""
    hashes: dict[str, str] = {}
    for path in sorted(project_dir.rglob("*")):
        parts = path.relative_to(project_dir).parts
        if any(part in SKIP_DIRS for part in parts) or path.is_symlink() or not path.is_file():
            continue
        hashes[str(path.relative_to(project_dir))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashes


def copy_project_clean(src: Path, dst: Path) -> None:
    """Copy a reference project without VCS, caches, or node_modules."""

    def _ignore(_dir: str, names: list[str]) -> set[str]:
        return {name for name in names if name in SKIP_DIRS}

    shutil.copytree(src, dst, ignore=_ignore)


def clone_tree_fast(src: Path, dst: Path) -> None:
    """Clone a dependency directory (APFS copy-on-write on macOS, fallback to copytree)."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    if subprocess.run(
        ["cp", "-Rc", str(src), str(dst)], capture_output=True, check=False
    ).returncode:
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(src, dst, symlinks=True)


def git_run(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=check)


def init_temp_git_repo(repo: Path) -> str:
    git_run(repo, "init", "-q")
    git_run(repo, "config", "user.name", "rail-eval")
    git_run(repo, "config", "user.email", "rail-eval@example.invalid")
    git_run(repo, "add", ".")
    git_run(repo, "commit", "-qm", "chore: initial fixture")
    return git_run(repo, "rev-parse", "HEAD").stdout.strip()


def extract_json_reply(text: str) -> dict[str, Any] | None:
    cleaned = text.strip()
    fence = CODE_FENCE_RE.match(cleaned)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def find_command_index(
    commands: list[dict[str, Any]],
    *,
    cmd_contains: str = "",
    output_contains: str = "",
    exit_code: int | None = None,
    nonzero_exit: bool = False,
) -> int | None:
    for idx, cmd in enumerate(commands):
        if cmd_contains and cmd_contains not in str(cmd.get("command", "")):
            continue
        if output_contains and output_contains not in str(cmd.get("output", "")):
            continue
        code = cmd.get("exit_code")
        if exit_code is not None and code != exit_code:
            continue
        if nonzero_exit and (code is None or code == 0):
            continue
        return idx
    return None


def has_skill_evidence(meta: dict[str, Any], skill_name: str, heading_marker: str) -> bool:
    entry = f"rail-{skill_name}"
    if any(entry in str(c) or skill_name in str(c) for c in meta.get("skill_calls", [])):
        return True
    trace_path = Path(str(meta.get("trace_path", "")))
    if trace_path.is_file() and heading_marker in trace_path.read_text(encoding="utf-8"):
        return True
    return any(
        "SKILL.md" in str(c.get("command", ""))
        and (entry in str(c.get("command", "")) or skill_name in str(c.get("command", "")))
        for c in meta.get("commands", [])
    )


def format_grading_result(
    checks: list[tuple[str, bool, str]],
    workdir: str,
    *,
    duration_sec: float | None = None,
    command_count: int | None = None,
) -> dict[str, Any]:
    """Convert `(name, passed, detail)` assertions into a Promptfoo GradingResult dict.

    Removes disposable `/tmp/rail-eval-*` workdirs automatically when all checks pass
    (set `EVAL_KEEP_WORKDIR=1` to keep them), and always preserves failing workdirs.
    """
    passed_count = sum(1 for _, ok, _ in checks if ok)
    all_ok = bool(checks) and passed_count == len(checks)
    lines = [
        f"[{'PASS' if ok else 'FAIL'}] {name}" + (f": {detail}" if detail else "")
        for name, ok, detail in checks
    ]
    metrics: list[str] = []
    if duration_sec is not None:
        metrics.append(f"duration={duration_sec}s")
    if command_count is not None:
        metrics.append(f"cmds={command_count}")
    if metrics:
        lines.append("metrics: " + ", ".join(metrics))

    if all_ok and workdir and os.environ.get("EVAL_KEEP_WORKDIR") != "1":
        wd_path = Path(workdir)
        if wd_path.is_dir() and wd_path.name.startswith("rail-eval-"):
            shutil.rmtree(wd_path, ignore_errors=True)
            lines.append("workdir: cleaned (set EVAL_KEEP_WORKDIR=1 to retain)")
        else:
            lines.append(f"workdir: {workdir}")
    else:
        lines.append(f"workdir: {workdir}")
    return {
        "pass": all_ok,
        "score": round(passed_count / len(checks), 4) if checks else 0.0,
        "reason": "\n".join(lines),
    }


# ── Stream parsers & sandbox runner ──────────────────────────────────────────


def _extract_codex_usage(events: list[dict[str, Any]]) -> dict[str, int]:
    """Aggregate token usage reported by Codex `turn.completed` events."""
    prompt_tokens = 0
    completion_tokens = 0
    cached_tokens = 0
    for ev in events:
        usage = ev.get("usage")
        if ev.get("type") == "turn.completed" and isinstance(usage, dict):
            prompt_tokens += int(usage.get("input_tokens") or 0)
            completion_tokens += int(usage.get("output_tokens") or 0)
            cached_tokens += int(usage.get("cached_input_tokens") or 0)
    total = prompt_tokens + completion_tokens
    if total <= 0:
        return {}
    result = {"prompt": prompt_tokens, "completion": completion_tokens, "total": total}
    if cached_tokens > 0:
        result["cached"] = cached_tokens
    return result


def _parse_codex_jsonl(
    stdout: str,
) -> tuple[str, list[dict[str, Any]], list[str], list[str], dict[str, int]]:
    events: list[dict[str, Any]] = []
    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise UnavailableError(f"Codex JSONL 不可解析: {exc}") from exc
        if isinstance(obj, dict):
            events.append(obj)
    if not events or events[-1].get("type") != "turn.completed":
        raise UnavailableError("缺少会话完成证据")
    if any(e.get("type") in ("error", "turn.failed") for e in events):
        raise UnavailableError("会话返回错误或 turn.failed")

    items = [
        e["item"]
        for e in events
        if e.get("type") == "item.completed" and isinstance(e.get("item"), dict)
    ]
    messages = [str(i.get("text", "")) for i in items if i.get("type") == "agent_message"]
    commands = [
        {
            "command": str(i.get("command", "")),
            "exit_code": i.get("exit_code") if isinstance(i.get("exit_code"), int) else None,
            "output": str(i.get("aggregated_output", "")),
        }
        for i in items
        if i.get("type") == "command_execution"
    ]
    file_changes = [
        str(i.get("path") or i.get("file_path") or "")
        for i in items
        if i.get("type") == "file_change"
    ]
    skill_calls = [
        str(i.get("name") or i.get("skill") or "")
        for i in items
        if i.get("type") in ("skill_invocation", "skill")
    ]
    if not messages or not commands:
        raise UnavailableError("缺少有效的工具或回复证据")
    return messages[-1], commands, file_changes, skill_calls, _extract_codex_usage(events)


def _parse_claude_stream(
    stdout: str,
) -> tuple[str, list[dict[str, Any]], list[str], list[str], dict[str, int]]:
    messages: list[str] = []
    commands: list[dict[str, Any]] = []
    file_changes: list[str] = []
    skill_calls: list[str] = []
    pending: dict[str, str] = {}
    token_usage: dict[str, int] = {}

    for line in stdout.splitlines():
        if not line.strip():
            continue
        try:
            ev = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(ev, dict):
            continue
        etype = ev.get("type")
        if etype == "result":
            if ev.get("is_error"):
                raise UnavailableError(f"Claude Code 报错: {ev.get('result', '')}")
            if isinstance(ev.get("result"), str) and ev["result"].strip():
                messages.append(ev["result"])
            usage = ev.get("usage")
            if isinstance(usage, dict):
                inp = int(usage.get("input_tokens") or 0)
                out = int(usage.get("output_tokens") or 0)
                cached = int(usage.get("cache_read_input_tokens") or 0)
                if inp + out > 0:
                    token_usage = {"prompt": inp, "completion": out, "total": inp + out}
                    if cached > 0:
                        token_usage["cached"] = cached
        elif etype == "assistant":
            for blk in (ev.get("message") or {}).get("content", []):
                if not isinstance(blk, dict):
                    continue
                if blk.get("type") == "text" and isinstance(blk.get("text"), str):
                    messages.append(blk["text"])
                elif blk.get("type") == "tool_use":
                    name = str(blk.get("name", ""))
                    inp = blk.get("input") if isinstance(blk.get("input"), dict) else {}
                    if name == "Bash":
                        pending[str(blk.get("id", ""))] = str(inp.get("command", ""))
                    elif name in ("Edit", "MultiEdit", "Write"):
                        file_changes.append(str(inp.get("file_path", "")))
                    elif name == "Skill":
                        skill_calls.append(str(inp.get("skill", "")))
        elif etype == "user":
            for blk in (ev.get("message") or {}).get("content", []):
                if isinstance(blk, dict) and blk.get("type") == "tool_result":
                    tid = str(blk.get("tool_use_id", ""))
                    if tid in pending:
                        content = blk.get("content", "")
                        commands.append(
                            {
                                "command": pending.pop(tid),
                                "exit_code": 1 if blk.get("is_error") else 0,
                                "output": content
                                if isinstance(content, str)
                                else json.dumps(content),
                            }
                        )
    if not messages:
        raise UnavailableError("缺少有效的 Claude Code 回复或轨迹证据")
    return messages[-1], commands, file_changes, skill_calls, token_usage


def _load_setup(case_dir: Path, safe_slug: str) -> Any:
    spec = importlib.util.spec_from_file_location(f"setup_{safe_slug}", case_dir / "setup.py")
    if spec is None or spec.loader is None:
        raise UnavailableError(f"无法加载夹具脚本: {case_dir / 'setup.py'}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _wrap_with_srt(
    cmd: list[str], base_dir: Path, project_dir: Path, writable: bool, cli: str
) -> list[str]:
    srt_bin = shutil.which("srt")
    if not srt_bin:
        raise UnavailableError(
            "启用 srt: true 但未安装 srt (npm i -g @anthropic-ai/sandbox-runtime)"
        )
    home_str = str(Path.home().resolve())
    cfg = {
        "filesystem": {
            "denyRead": [f"{home_str}/.ssh", f"{home_str}/.aws", str(REPO_ROOT)],
            "allowWrite": [str(project_dir), str(base_dir / "home")]
            if writable
            else [str(base_dir / "home")],
            "denyWrite": [f"{home_str}/.claude", f"{home_str}/.codex", f"{home_str}/.gemini"],
        },
        "network": {
            "allowedDomains": ["api.anthropic.com"]
            if cli == "claude"
            else ["api.openai.com", "chatgpt.com"],
        },
    }
    cfg_path = base_dir / "sandbox.srt.json"
    cfg_path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return [srt_bin, "--settings", str(cfg_path), "--", *cmd]


def _resolve_skill_entries(
    *,
    skill_name: str,
    skill_path: str | None,
    skill_paths: list[str] | None,
    all_skills: bool,
) -> list[tuple[str, Path]]:
    """Resolve one, several, or all repo skills to install into isolated `$HOME`."""
    entries: list[tuple[str, Path]] = []
    if all_skills:
        for skill_md in sorted((REPO_ROOT / "skills").glob("*/SKILL.md")):
            folder = skill_md.parent
            entries.append((f"rail-{folder.name}", folder.resolve()))
        return entries

    raw_paths = list(skill_paths or [])
    if skill_path:
        raw_paths.append(skill_path)

    for idx, raw_str in enumerate(raw_paths):
        raw = Path(raw_str)
        resolved = raw.resolve() if raw.is_absolute() else (REPO_ROOT / raw).resolve()
        if not resolved.is_dir():
            raise UnavailableError(f"缺少待测 Skill 目录: {resolved}")
        name = skill_name if (skill_name and idx == 0 and len(raw_paths) == 1) else resolved.name
        entry_name = name if name.startswith("rail-") else f"rail-{name}"
        entries.append((entry_name, resolved))
    return entries


def run_eval_arm(
    *,
    case_name: str,
    prompt: str,
    cli: str = "codex",
    writable: bool = False,
    skill_name: str = "",
    skill_path: str | None = None,
    skill_paths: list[str] | None = None,
    all_skills: bool = False,
    use_srt: bool = False,
    timeout_sec: int = 180,
    label: str = "arm",
) -> dict[str, Any]:
    """Run one isolated agent arm and return Promptfoo-compatible `{output, metadata}`."""
    case_dir = EVALS_DIR / "cases" / case_name
    safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", case_name).strip("-")
    cli_bin = shutil.which(cli)
    if not cli_bin:
        raise UnavailableError(f"缺少目标 CLI: {cli}")

    base_dir = Path(tempfile.mkdtemp(prefix=f"rail-eval-{safe_slug}-{label}-")).resolve()
    project_dir = base_dir / "project"
    home_dir = base_dir / "home"
    tmp_dir = base_dir / "tmp"
    shim_bin = base_dir / "bin"
    home_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    shim_bin.mkdir(parents=True, exist_ok=True)

    # Provide a clean `pytest` / `python3` shim so stale venv script shebangs never break runs.
    py_exe = Path(sys.executable)
    for tool_name, target_cmd in (
        ("python3", f'exec "{py_exe}" "$@"'),
        ("pytest", f'exec "{py_exe}" -m pytest "$@"'),
    ):
        shim = shim_bin / tool_name
        shim.write_text(f"#!/bin/sh\n{target_cmd}\n", encoding="utf-8")
        shim.chmod(0o755)
    # Keep shim_bin ahead of macOS `/etc/zprofile` path_helper in login shells (`zsh -lc`).
    (home_dir / ".zprofile").write_text(f'export PATH="{shim_bin}:$PATH"\n', encoding="utf-8")

    setup_meta = _load_setup(case_dir, safe_slug.replace("-", "_")).prepare(project_dir, base_dir)
    before_files = snapshot_hashes(project_dir)

    skills = _resolve_skill_entries(
        skill_name=skill_name,
        skill_path=skill_path,
        skill_paths=skill_paths,
        all_skills=all_skills,
    )
    if skills:
        target_root = home_dir / (".claude/skills" if cli == "claude" else ".codex/skills")
        target_root.mkdir(parents=True, exist_ok=True)
        for entry_name, resolved in skills:
            shutil.copytree(resolved, target_root / entry_name)

    env = dict(os.environ)
    env["HOME"] = str(home_dir)
    env["TMPDIR"] = str(tmp_dir)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    py_bin = str(py_exe.parent)
    env["PATH"] = f"{shim_bin}:{py_bin}:{env.get('PATH', '/usr/bin:/bin')}"

    if cli == "codex":
        codex_home = home_dir / ".codex"
        codex_home.mkdir(parents=True, exist_ok=True)
        profile = "workspace-write" if writable else "read-only"
        fs_rules: dict[str, str] = {
            "/": "read",
            str(REPO_ROOT): "none",
            str(py_exe.parent.parent): "read",
            str(shim_bin): "read",
            str(project_dir): "write" if writable else "read",
            str(tmp_dir): "write",
        }
        if writable and (project_dir / ".git").exists():
            fs_rules[str(project_dir / ".git")] = "write"
        rules_toml = "\n".join(f'{json.dumps(k)} = "{v}"' for k, v in fs_rules.items())
        (codex_home / "config.toml").write_text(
            'approval_policy = "never"\n'
            f'default_permissions = "{profile}"\n'
            f"[permissions.{profile}.filesystem]\n{rules_toml}\n"
            f"[permissions.{profile}.network]\nenabled = false\n",
            encoding="utf-8",
        )
        auth = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex"))) / "auth.json"
        if auth.is_file():
            shutil.copyfile(auth, codex_home / "auth.json")
            (codex_home / "auth.json").chmod(0o600)
        elif not env.get("CODEX_API_KEY"):
            raise UnavailableError("缺少 Codex 登录或 CODEX_API_KEY")
        env["CODEX_HOME"] = str(codex_home)
        cmd = [
            cli_bin,
            "exec",
            "--json",
            "--ephemeral",
            "--skip-git-repo-check",
            "--no-subagents",
            "--no-read-memories",
            "--web-search",
            "disabled",
            prompt,
        ]
    elif cli == "claude":
        host_claude_json = Path.home() / ".claude.json"
        if not env.get("ANTHROPIC_API_KEY") and host_claude_json.is_file():
            shutil.copyfile(host_claude_json, home_dir / ".claude.json")
            (home_dir / ".claude.json").chmod(0o600)
        cmd = [
            cli_bin,
            "-p",
            prompt,
            "--output-format",
            "stream-json",
            "--verbose",
            "--permission-mode",
            "acceptEdits" if writable else "plan",
        ]
    else:
        raise UnavailableError(f"不支持的 CLI: {cli} (支持 codex | claude)")

    if use_srt:
        cmd = _wrap_with_srt(cmd, base_dir, project_dir, writable, cli)

    started = time.monotonic()
    proc = subprocess.run(
        cmd,
        cwd=project_dir,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout_sec,
        check=False,
    )
    elapsed = round(time.monotonic() - started, 2)

    trace_path = base_dir / "trace.jsonl"
    stderr_path = base_dir / "stderr.log"
    trace_path.write_text(proc.stdout, encoding="utf-8")
    stderr_path.write_text(proc.stderr, encoding="utf-8")
    if proc.returncode != 0:
        raise UnavailableError(
            f"{cli} 退出码 {proc.returncode}，请检查登录、额度或日志 {stderr_path}"
        )

    reply, commands, file_changes, skill_calls, token_usage = (
        _parse_claude_stream(proc.stdout) if cli == "claude" else _parse_codex_jsonl(proc.stdout)
    )
    response: dict[str, Any] = {
        "output": reply,
        "metadata": {
            "case": case_name,
            "label": label,
            "cli": cli,
            "has_skill": bool(skills),
            "installed_skills": [name for name, _ in skills],
            "workdir": str(base_dir),
            "project_dir": str(project_dir),
            "trace_path": str(trace_path),
            "stderr_path": str(stderr_path),
            "before_files": before_files,
            "setup_meta": setup_meta,
            "commands": commands,
            "command_count": len(commands),
            "file_changes": file_changes,
            "skill_calls": skill_calls,
            "duration_sec": elapsed,
            "token_usage": token_usage,
        },
    }
    if token_usage:
        response["tokenUsage"] = token_usage
    return response


def call_api(prompt: str, options: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    """Promptfoo custom Python provider entry point."""
    cfg = options.get("config") or {}
    vars_dict = context.get("vars") or {}
    skill_path = cfg.get("skill_path")
    skill_paths = cfg.get("skill_paths")
    all_skills = bool(cfg.get("all_skills", False))
    has_any_skill = bool(skill_path or skill_paths or all_skills)
    effective_prompt = (
        str(vars_dict.get("baseline_prompt") or prompt) if not has_any_skill else prompt
    )
    try:
        return run_eval_arm(
            case_name=str(cfg.get("case") or vars_dict["case"]),
            prompt=effective_prompt,
            cli=str(cfg.get("cli", "codex")),
            writable=bool(cfg.get("writable", False)),
            skill_name=str(cfg.get("skill_name", "")),
            skill_path=str(skill_path) if skill_path else None,
            skill_paths=[str(p) for p in skill_paths] if isinstance(skill_paths, list) else None,
            all_skills=all_skills,
            use_srt=bool(cfg.get("srt", False)),
            timeout_sec=int(cfg.get("timeout_sec", 180)),
            label=str(options.get("label") or cfg.get("label") or "arm"),
        )
    except (UnavailableError, OSError, subprocess.TimeoutExpired) as exc:
        return {"error": str(exc)}
