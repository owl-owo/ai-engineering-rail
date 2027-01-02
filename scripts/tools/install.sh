#!/usr/bin/env bash
# 为选定宿主安装、升级或卸载 owl-rail。
#
# 【流程位置】
# 用户首次接入、更新源码或移除插件时手动调用。日常执行任务无需重复安装。
# 先定位插件仓库，检查入口与链接，再更新宿主配置和共享的 rail 命令。
#
# 【输入与处理】
# --target 选择 antigravity、claude-code、codex 或 all，--uninstall 执行卸载。
# 优先使用本地检出目录，找不到时按 RAIL_HOME 和 RAIL_REPO_URL 定位源码。
# Antigravity 链接插件根目录，Claude Code 同步规则、Skill 和工具前钩子，
# Codex 同步 Skill 和全局契约。升级时迁移同一源码目录注册的旧钩子。
#
# 【写入与边界】
# 会修改用户目录中的配置和软链接。共享命令位于 ~/.local/bin/rail，
# 单端卸载也会尝试移除该链接。脚本不初始化业务项目，项目接入由 rail init 处理。

set -euo pipefail

PLUGIN_NAME="owl-rail"
DEFAULT_REPO_URL="https://github.com/owl-owo/owl-rail.git"
TARGET="all"
UNINSTALL=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --target)
      TARGET="${2:-}"
      shift 2
      ;;
    --uninstall)
      UNINSTALL=1
      shift
      ;;
    -h|--help)
      echo "Usage: bash scripts/tools/install.sh [--target all|antigravity|claude-code|codex] [--uninstall]"
      exit 0
      ;;
    *)
      echo "Unknown option: $1" >&2
      exit 1
      ;;
  esac
done

case "$TARGET" in
  antigravity|claude-code|codex|all) ;;
  *)
    echo "Unsupported --target: ${TARGET} (expected all|antigravity|claude-code|codex)" >&2
    exit 1
    ;;
esac

resolve_repo_dir() {
  local script_src="${BASH_SOURCE[0]:-}"
  if [[ -n "$script_src" && -f "$script_src" ]]; then
    local candidate
    candidate="$(cd "$(dirname "$script_src")/../.." && pwd)"
    if [[ -f "${candidate}/plugin.json" ]]; then
      echo "$candidate"
      return 0
    fi
  fi

  local rail_home="${RAIL_HOME:-${HOME}/.${PLUGIN_NAME}}"
  local repo_url="${RAIL_REPO_URL:-${DEFAULT_REPO_URL}}"
  if [[ "$UNINSTALL" -eq 0 ]]; then
    if [[ -d "${rail_home}/.git" ]]; then
      git -C "$rail_home" pull --ff-only >/dev/null
    elif [[ ! -e "$rail_home" ]]; then
      git clone --depth 1 "$repo_url" "$rail_home" >/dev/null
    fi
  fi
  echo "$rail_home"
}

REPO_DIR="$(resolve_repo_dir)"

check_link() {
  local src="$1" dst="$2"
  if [[ -L "$dst" ]]; then
    if [[ "$(readlink "$dst")" != "$src" ]]; then
      echo "[error] 保留其他来源的链接: $dst" >&2
      exit 1
    fi
  elif [[ -e "$dst" ]]; then
    echo "[error] 目标已存在且非软链，为安全起见未覆盖: ${dst}" >&2
    exit 1
  fi
}

link_dir() {
  local src="$1" dst="$2"
  check_link "$src" "$dst"
  if [[ ! -L "$dst" ]]; then
    mkdir -p "$(dirname "$dst")"
    ln -s "$src" "$dst"
  fi
}

unlink_dir() {
  local dst="$1"
  if [[ -L "$dst" && "$(readlink "$dst")" == "$2" ]]; then
    rm "$dst"
  fi
}

SKILLS=(plan run init fix-bug review commit prune)

skill_entry() {
  echo "rail-$1"
}

sync_skills() {
  local root="$1" name src dst
  unlink_dir "$root/owl-rail" "$REPO_DIR/skills/owl-rail"
  for name in cpp-review py-review ts-review explore; do
    unlink_dir "$root/rail-$name" "$REPO_DIR/skills/$name"
  done
  for name in "${SKILLS[@]}"; do
    src="$REPO_DIR/skills/$name"
    dst="$root/$(skill_entry "$name")"
    if [[ "$UNINSTALL" -eq 1 ]]; then
      unlink_dir "$dst" "$src"
    else
      link_dir "$src" "$dst"
    fi
  done
}

install_antigravity() {
  local dst="${HOME}/.gemini/config/plugins/${PLUGIN_NAME}"
  if [[ "$UNINSTALL" -eq 1 ]]; then
    unlink_dir "$dst" "$REPO_DIR"
    echo "[antigravity] 已卸载插件软链: ${dst}"
  else
    link_dir "$REPO_DIR" "$dst"
    echo "[antigravity] 已安装全局插件: ${dst} -> ${REPO_DIR}"
  fi
}

install_claude_code() {
  local skills_root="${HOME}/.claude/skills"
  local settings_file="${HOME}/.claude/settings.json"
  local rules_src="${REPO_DIR}/rules/AGENTS.md"
  local rules_link="${HOME}/.claude/rules/${PLUGIN_NAME}.md"

  if [[ "$UNINSTALL" -eq 1 ]]; then
    unlink_dir "$rules_link" "$rules_src"
  else
    [[ -s "$rules_src" && -f "$rules_src" ]] || { echo "[error] 规则文件缺失或为空: $rules_src" >&2; exit 1; }
    link_dir "$rules_src" "$rules_link"
  fi
  sync_skills "$skills_root"

  python3 - "$settings_file" "$REPO_DIR" "$UNINSTALL" <<'PY'
import json
import shlex
import shutil
import sys
from pathlib import Path

settings_path = Path(sys.argv[1])
repo = Path(sys.argv[2])
uninstall = sys.argv[3] == "1"
guard = repo / "scripts/checks/check_tool.py"
guard_cmd = "python3 " + shlex.quote(str(guard))
# 仅迁移当前检出目录注册的单命令钩子，兼容旧安装器未转义的路径。
managed_commands = {
    "python3 " + arg
    for script in (guard, repo / "scripts/pre_tool_guard.py")
    for arg in (str(script), shlex.quote(str(script)))
}


def is_rail_hook(item: object) -> bool:
    if not isinstance(item, dict):
        return False
    hooks = item.get("hooks")
    if not isinstance(hooks, list) or len(hooks) != 1 or not isinstance(hooks[0], dict):
        return False
    command = hooks[0].get("command")
    return isinstance(command, str) and command in managed_commands


if uninstall:
    if not settings_path.exists():
        raise SystemExit(0)
    raw = settings_path.read_text(encoding="utf-8").strip()
    if not raw:
        raise SystemExit(0)
    data = json.loads(raw)
    hooks = data.get("hooks")
    if isinstance(hooks, dict) and isinstance(hooks.get("PreToolUse"), list):
        before = len(hooks["PreToolUse"])
        hooks["PreToolUse"] = [h for h in hooks["PreToolUse"] if not is_rail_hook(h)]
        if len(hooks["PreToolUse"]) != before:
            shutil.copy2(settings_path, settings_path.with_suffix(".json.bak"))
            settings_path.write_text(
                json.dumps(data, indent=2, ensure_ascii=False) + "\n",
                encoding="utf-8",
            )
else:
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    if settings_path.exists():
        raw = settings_path.read_text(encoding="utf-8").strip()
        if raw:
            data = json.loads(raw)
    hooks = data.setdefault("hooks", {})
    pre_list = hooks.setdefault("PreToolUse", [])
    expected = {
        "matcher": "Bash|Edit|MultiEdit|Write",
        "hooks": [{"type": "command", "command": guard_cmd}],
    }
    if [h for h in pre_list if is_rail_hook(h)] == [expected]:
        raise SystemExit(0)
    pre_list[:] = [h for h in pre_list if not is_rail_hook(h)]
    pre_list.append(expected)
    if settings_path.exists():
        shutil.copy2(settings_path, settings_path.with_suffix(".json.bak"))
    settings_path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
PY

  if [[ "$UNINSTALL" -eq 1 ]]; then
    echo "[claude-code] 已清理本安装路径的规则链接、Skill 链接和 PreToolUse 钩子。"
  else
    echo "[claude-code] 已连接全局规则: ${rules_link} -> ${rules_src}"
    echo "[claude-code] 已配置 Skill 链接和 PreToolUse 钩子 -> ${settings_file}"
  fi
}

install_codex() {
  local skills_root="${HOME}/.codex/skills"
  local agents_file="${HOME}/.codex/AGENTS.md"
  local rules_src="${REPO_DIR}/rules/AGENTS.md"

  sync_skills "$skills_root"

  python3 - "$agents_file" "$rules_src" "$UNINSTALL" <<'PY'
import re
import sys
from pathlib import Path

agents_path = Path(sys.argv[1])
rules_src = Path(sys.argv[2])
uninstall = sys.argv[3] == "1"

START = "<!-- owl-rail:start -->"
END = "<!-- owl-rail:end -->"
# 只维护 owl-rail 自己的规则块，不迁移其他品牌的安装。
block_re = re.compile(re.escape(START) + r".*?" + re.escape(END) + r"\n?", re.DOTALL)

existing = agents_path.read_text(encoding="utf-8") if agents_path.exists() else ""
cleaned = block_re.sub("", existing).rstrip()

if uninstall:
    if agents_path.exists():
        agents_path.write_text((cleaned + "\n") if cleaned else "", encoding="utf-8")
else:
    agents_path.parent.mkdir(parents=True, exist_ok=True)
    snippet = rules_src.read_text(encoding="utf-8").strip()
    block = f"{START}\n{snippet}\n{END}\n"
    merged = f"{cleaned}\n\n{block}" if cleaned else block
    agents_path.write_text(merged, encoding="utf-8")
PY

  if [[ "$UNINSTALL" -eq 1 ]]; then
    echo "[codex] 已卸载 skills 软链并清理 ~/.codex/AGENTS.md 注入块。"
  else
    echo "[codex] 已安装 skills 软链并安全注入契约块 -> ${agents_file}"
  fi
}

install_rail_cli() {
  local src="${REPO_DIR}/bin/rail"
  local dst="${HOME}/.local/bin/rail"
  if [[ "$UNINSTALL" -eq 1 ]]; then
    unlink_dir "$dst" "$src"
    echo "[cli] 已卸载全局命令软链: ${dst}"
  elif [[ -f "$src" ]]; then
    chmod +x "$src"
    link_dir "$src" "$dst"
    echo "[cli] 已安装全局命令: ${dst} -> ${src}"
  fi
}

# Check the whole upgrade before exposing rules that require the new entries.
if [[ "$UNINSTALL" -eq 0 ]]; then
  for rel in \
    plan/references/handoff-artifacts.md \
    run/references/delegate.md \
    run/references/red-green.md \
    run/references/milestone.md; do
    ref="$REPO_DIR/skills/$rel"
    [[ -s "$ref" ]] || { echo "Missing $ref" >&2; exit 1; }
  done
  for name in "${SKILLS[@]}"; do
    src="$REPO_DIR/skills/$name"
    [[ -s "$src/SKILL.md" ]] || { echo "Missing $src/SKILL.md" >&2; exit 1; }
    if [[ "$TARGET" == "claude-code" || "$TARGET" == "all" ]]; then
      check_link "$src" "$HOME/.claude/skills/$(skill_entry "$name")"
    fi
    if [[ "$TARGET" == "codex" || "$TARGET" == "all" ]]; then
      check_link "$src" "$HOME/.codex/skills/$(skill_entry "$name")"
    fi
  done
fi

if [[ "$TARGET" == "antigravity" || "$TARGET" == "all" ]]; then
  install_antigravity
fi
if [[ "$TARGET" == "claude-code" || "$TARGET" == "all" ]]; then
  install_claude_code
fi
if [[ "$TARGET" == "codex" || "$TARGET" == "all" ]]; then
  install_codex
fi
install_rail_cli
if [[ "$UNINSTALL" -eq 0 && -f "$HOME/.config/$PLUGIN_NAME/routing.yml" ]]; then
  echo "[rail] routing.yml 不参与模型选择，原文件保留。请在宿主中设置模型和成本偏好。"
fi
