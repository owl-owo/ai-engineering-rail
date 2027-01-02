# owl-rail 仓库路由（AGENTS.md）

> 本仓库是跨工具（**Antigravity / Claude Code / Codex CLI**）的轻量全局 AI 研发插件包，所有运行时脚本严格使用 Python 3 标准库（零第三方依赖）。

| 路径 | 职责 | 特有 / 通用说明 |
| :--- | :--- | :--- |
| `plugin.json` & `hooks.json` | Antigravity 插件清单与根级钩子 | **Antigravity 特有**；`hooks.json` 须在根目录 |
| `.claude-plugin/plugin.json` | Claude Code 插件清单 | **Claude Code 特有** |
| `rules/AGENTS.md` | 全局常驻契约（rail-plan / rail-run 入口与安全红线） | **三端通用**；严控 ≤40 行 |
| `skills/*/SKILL.md` | `rail-plan` / `rail-run` 入口与五个独立工具（[规范](skills/RULES.md)） | **三端通用**；运行时优先纯英文，须含合法 YAML frontmatter |
| `doc/skills/` | Skill 编写规则与各 Skill 的人类阅读中文入口及译本 | 不进入插件运行时；禁命名为 `SKILL.md`、运行时禁引用 |
| `language-packs/{cpp,py,ts}/` | 独立检查脚本、风险清单、语言模板 | 不注册顶层 Skill |
| `scripts/` | [脚本手册](scripts/README.md) · `tools/` 安装与交付 · `workflow/` 任务执行 · `checks/` 护栏与验收 | **三端通用**；仅用标准库且须过 `mypy --strict` |
| `.github/` | [持续集成](.github/workflows/ci.yml)与[自动发布](.github/workflows/release.yml) | [发布指南](doc/release.md) |
| `tests/` | [测试目录](tests/README.md)和[测试规范](tests/RULES.md) | 严禁未授权删改既有断言 |
| `kanban/BOARD.md` | 本轮分工和状态；方案见 PLAN.md，用例见 TEST.md | 动手前看当前卡片状态 |

## 测试与验收

- 测试前读取 [tests/RULES.md](tests/RULES.md)，按组使用 Codex 原生沙箱。自动门禁与真实会话分别取证，禁止用沙箱外结果替代。
- 默认 `make test` 和工作流只执行 `tests/cases/`。本地按需指定 `TEST=ci`、`TEST=agent` 或 `TEST=all`。
- 仓库门禁运行 `bash scripts/checks/check_all.sh`。
