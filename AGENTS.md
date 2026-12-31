# owl-rail 仓库路由（AGENTS.md）

> 本仓库是跨工具（**Antigravity / Claude Code / Codex CLI**）的轻量全局 AI 研发插件包，所有运行时脚本严格使用 Python 3 标准库（零第三方依赖）。

| 路径 | 职责 | 特有 / 通用说明 |
| :--- | :--- | :--- |
| `plugin.json` & `hooks.json` | Antigravity 插件清单与根级钩子 | **Antigravity 特有**；`hooks.json` 须在根目录 |
| `.claude-plugin/plugin.json` | Claude Code 插件清单 | **Claude Code 特有** |
| `rules/AGENTS.md` | 全局常驻契约（rail-run 入口与安全红线） | **三端通用**；严控 ≤40 行 |
| `skills/*/SKILL.md` | `rail-run` 统一入口与五个独立工具 | **三端通用**；须含合法 YAML frontmatter |
| `language-packs/{cpp,py,ts}/` | 独立检查脚本、风险清单、语言模板 | 不注册顶层 Skill |
| `scripts/` | [脚本手册](scripts/README.md) · `tools/` 安装与交付 · `workflow/` 任务执行 · `checks/` 护栏与验收 | **三端通用**；仅用标准库且须过 `mypy --strict` |
| `.github/` | [发布规则](.github/release-please-config.json)、[版本清单](.github/.release-please-manifest.json)与工作流 | [发布指南](doc/release.md) |
| `tests/` | [M1～M4 工作流场景](tests/README.md)、[自动用例](tests/cases/)和[语言示例](tests/env/demo_project/) | 严禁未授权删改既有断言 |
| `kanban/BOARD.md` | 本轮分工和状态；方案见 PLAN.md，用例见 TEST.md | 动手前看当前卡片状态 |

## 验收命令
- 本轮 M1～M4 依 [测试方案](doc/tests.md) 使用 Codex 原生沙箱。自动门禁与真实会话分别记录，禁止用沙箱外的结果代替。
- 首次运行准备：`uv sync --frozen`、`npm ci --prefix tests/env/demo_project/typescript`，并提供 C++20 编译器、CMake、CTest 与 Clang 工具。
- 全量门禁：`bash scripts/checks/check_all.sh`
