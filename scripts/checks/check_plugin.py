"""核对 owl-rail 插件包的目录、入口和配置是否完整。

【流程位置】
check_all.sh 第四步，在静态类型检查之后、测试改动检查之前执行。
维护者也可单独调用，用于定位安装或打包时缺失的资源。

【输入与处理】
从本文件位置找到插件根目录，读取两份插件清单、hooks.json 和全局规则。
检查规则大小、Skill 名称与描述、相对资源链接和语言包必需文件。
向配置中的钩子命令发送模拟请求并检查进程退出码，因此要先确认配置可信。

【输出与边界】
汇总结构错误并返回非零，未发现问题时输出成功提示。
钩子命令能运行并不保证宿主已注册，也不能证明每条安全决策都正确。
本脚本不会安装插件或替代真实宿主验收。
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

SKILL_NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
REL_LINK_RE = re.compile(r"\[[^\]]+\]\((\./[^)#]+)\)")
ANY_REL_LINK_RE = re.compile(r"\[[^\]]+\]\((\.\.?/[^)#]+)\)")
MAX_RULES_LINES = 40
MAX_RULES_BYTES = 24_000


def _parse_frontmatter(text: str) -> dict[str, str]:
    """Minimal stdlib YAML frontmatter parser for SKILL.md (supports folded strings)."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    end_idx: int | None = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        return {}

    result: dict[str, str] = {}
    current_key: str | None = None
    buf: list[str] = []

    def _flush() -> None:
        if current_key is not None:
            result[current_key] = " ".join(part.strip() for part in buf if part.strip())

    for line in lines[1:end_idx]:
        if line and not line[0].isspace() and ":" in line:
            _flush()
            key, _, val = line.partition(":")
            current_key = key.strip()
            cleaned = val.strip()
            if cleaned in {">", ">-", "|", "|-"}:
                buf = []
            else:
                buf = [cleaned.strip("\"'")]
        elif current_key is not None:
            buf.append(line.strip())
    _flush()
    return result


def validate_plugin(plugin_dir: Path) -> list[str]:
    """Validate plugin structure, hooks, rules budget, and all bundled skills."""
    errors: list[str] = []

    manifest = plugin_dir / "plugin.json"
    if not manifest.exists():
        errors.append("缺少根目录 plugin.json")
    else:
        try:
            data = json.loads(manifest.read_text(encoding="utf-8"))
            if not isinstance(data, dict) or not str(data.get("name") or "").strip():
                errors.append("plugin.json 缺少有效的 name 字段")
        except json.JSONDecodeError as exc:
            errors.append(f"plugin.json 解析失败: {exc}")

    claude_manifest = plugin_dir / ".claude-plugin" / "plugin.json"
    if not claude_manifest.exists():
        errors.append("缺少 .claude-plugin/plugin.json")
    else:
        try:
            cdata = json.loads(claude_manifest.read_text(encoding="utf-8"))
            if not isinstance(cdata, dict) or not str(cdata.get("name") or "").strip():
                errors.append(".claude-plugin/plugin.json 缺少有效的 name 字段")
        except json.JSONDecodeError as exc:
            errors.append(f".claude-plugin/plugin.json 解析失败: {exc}")

    hooks_file = plugin_dir / "hooks.json"
    if not hooks_file.exists():
        errors.append("缺少根目录 hooks.json")
    else:
        try:
            hooks_data = json.loads(hooks_file.read_text(encoding="utf-8"))
            if not isinstance(hooks_data, dict) or not hooks_data:
                errors.append("hooks.json 必须为非空 JSON 对象")
            else:
                for hook_name, spec in hooks_data.items():
                    if not isinstance(spec, dict):
                        errors.append(f"hooks.json 条目 {hook_name} 必须为对象")
                        continue
                    for group in spec.get("PreToolUse", []):
                        for handler in group.get("hooks", []):
                            cmd = str(handler.get("command") or "")
                            if not cmd:
                                errors.append(f"hooks.json 条目 {hook_name} 缺少 command")
                                continue
                            sample = json.dumps(
                                {
                                    "toolCall": {
                                        "name": "run_command",
                                        "args": {"CommandLine": "echo ok"},
                                    }
                                }
                            )
                            proc = subprocess.run(
                                cmd,
                                shell=True,
                                cwd=plugin_dir,
                                input=sample,
                                capture_output=True,
                                text=True,
                                check=False,
                            )
                            if proc.returncode != 0:
                                detail = proc.stderr.strip()
                                errors.append(f"hooks.json 命令执行失败 ({cmd}): {detail}")
        except json.JSONDecodeError as exc:
            errors.append(f"hooks.json 解析失败: {exc}")

    rules_file = plugin_dir / "rules" / "AGENTS.md"
    if not rules_file.exists():
        errors.append("缺少 rules/AGENTS.md")
    else:
        raw_bytes = rules_file.read_bytes()
        line_count = len(rules_file.read_text(encoding="utf-8").splitlines())
        if len(raw_bytes) > MAX_RULES_BYTES:
            errors.append(f"rules/AGENTS.md 超过 24KB 上限 ({len(raw_bytes)} bytes)")
        if line_count > MAX_RULES_LINES:
            errors.append(
                f"rules/AGENTS.md 超过 {MAX_RULES_LINES} 行精简红线 (当前 {line_count} 行)"
            )

    skills_dir = plugin_dir / "skills"
    if not skills_dir.exists():
        errors.append("缺少 skills/ 目录")
    else:
        skill_files = sorted(skills_dir.glob("*/SKILL.md"))
        if not skill_files:
            errors.append("skills/ 下未发现任何 SKILL.md")
        seen_names: set[str] = set()
        for sf in skill_files:
            text = sf.read_text(encoding="utf-8")
            fm = _parse_frontmatter(text)
            rel = str(sf.relative_to(plugin_dir))
            sname = fm.get("name", "")
            sdesc = fm.get("description", "")
            if not sname or not SKILL_NAME_RE.match(sname):
                errors.append(f"{rel}: frontmatter 缺少合法小写连字符 name (got {sname!r})")
            elif sname in seen_names:
                errors.append(f"{rel}: 重复的 skill name '{sname}'")
            else:
                seen_names.add(sname)
            if not sdesc:
                errors.append(f"{rel}: frontmatter 缺少非空 description")
            for match in REL_LINK_RE.finditer(text):
                target = (sf.parent / match.group(1)).resolve()
                if not target.exists():
                    errors.append(f"{rel}: 相对路径链接不存在 -> {match.group(1)}")

        doc_skills_dir = plugin_dir / "doc" / "skills"
        doc_skills_resolved = doc_skills_dir.resolve()
        for sf in skill_files:
            for skill_md in sorted(sf.parent.rglob("*.md")):
                md_rel = str(skill_md.relative_to(plugin_dir))
                for match in ANY_REL_LINK_RE.finditer(skill_md.read_text(encoding="utf-8")):
                    target = (skill_md.parent / match.group(1)).resolve()
                    if target == doc_skills_resolved or doc_skills_resolved in target.parents:
                        errors.append(
                            f"{md_rel}: Skill 运行时禁止链接到中文译本 -> {match.group(1)}"
                        )

        if doc_skills_dir.is_dir():
            for doc_md in sorted(doc_skills_dir.rglob("*.md")):
                doc_rel = str(doc_md.relative_to(plugin_dir))
                if doc_md.name == "SKILL.md":
                    errors.append(f"{doc_rel}: 中文译本不能命名为 SKILL.md，避免被误识别为 Skill")
                for match in ANY_REL_LINK_RE.finditer(doc_md.read_text(encoding="utf-8")):
                    target = (doc_md.parent / match.group(1)).resolve()
                    if not target.exists():
                        errors.append(f"{doc_rel}: 相对路径链接不存在 -> {match.group(1)}")

        required_refs = (
            ("plan", "handoff-artifacts"),
            ("run", "delegate"),
            ("run", "red-green"),
            ("run", "milestone"),
        )
        for skill_dir, stage in required_refs:
            ref = skills_dir / skill_dir / "references" / f"{stage}.md"
            if not ref.is_file() or not ref.read_text(encoding="utf-8").strip():
                errors.append(f"Missing workflow reference: {skill_dir}/references/{ref.name}")
        expected = {
            "rail-plan",
            "rail-run",
            "rail-init",
            "rail-fix-bug",
            "rail-review",
            "rail-commit",
            "rail-prune",
        }
        if seen_names != expected:
            errors.append(f"Skill mismatch: {sorted(seen_names ^ expected)}")
    packs = plugin_dir / "language-packs"
    available = {
        p.name for p in packs.glob("*") if p.is_dir() and not p.name.startswith((".", "_"))
    }
    for lang in sorted({"cpp", "py", "ts"} | available):
        for name in ("runner.py", "checklist.md", "resources/Makefile.tpl"):
            item = packs / lang / name
            if not item.is_file() or not item.stat().st_size:
                errors.append(f"Missing language resource: {item}")
    return errors


def main() -> int:
    plugin_dir = Path(__file__).resolve().parents[2]
    errors = validate_plugin(plugin_dir)
    if errors:
        print("[PLUGIN-INVALID] 插件结构校验失败：", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print("[check_plugin] OK: 插件清单、hooks.json、rules 预算与全部 SKILL.md 校验通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
