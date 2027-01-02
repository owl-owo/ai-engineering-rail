# owl-rail 仓库路由（AGENTS.md）

> 本仓库是跨工具（**Antigravity / Claude Code / Codex CLI**）的轻量全局 AI 研发插件包，所有运行时脚本严格使用 Python 3 标准库（零第三方依赖）。

| 路径 | 职责 | 特有 / 通用说明 |
| :--- | :--- | :--- |
| `plugin.json` & `hooks.json` | Antigravity 插件清单与根级钩子 | **Antigravity 特有**；`hooks.json` 须在根目录 |
| `.claude-plugin/plugin.json` | Claude Code 插件清单 | **Claude Code 特有** |
| `skills/*/SKILL.md` | `rail-plan` / `rail-run` 入口与四个独立工具（[规范](skills/RULES.md)） | **三端通用**；纯英文运行时，须含合法 YAML frontmatter |
| `doc/skills/` | Skill 编写规则与各 Skill 的人类阅读中文入口及译本 | 不进入插件运行时；禁命名为 `SKILL.md`、运行时禁引用 |
| `language-packs/{cpp,py,ts}/` | 独立检查脚本、风险清单、语言模板 | 不注册顶层 Skill |
| `scripts/` | [脚本手册](scripts/README.md) · `tools/` 安装与交付 · `workflow/` 任务执行 · `checks/` 护栏与验收 | **三端通用**；仅用标准库且须过 `mypy --strict` |
| `.github/` | [持续集成](.github/workflows/ci.yml)与[自动发布](.github/workflows/release.yml) | [发布指南](doc/release.md) |
| `tests/` | [测试规范](tests/AGENTS.md) · [人类可读测试大纲](tests/README.md) · `cases/` 与 `ci/` | 确定性单测（0 Token）；严禁未授权删改既有断言 |
| `evals/` | [Skill / Agent 沙盒评测](evals/README.md)与[设计文档](doc/eval-harness.md) | 按需隔离运行，不进默认单测与常规 CI |
| `kanban/BOARD.md` | 本轮分工和状态；方案见 PLAN.md，用例见 TEST.md | 动手前看当前卡片状态 |

## 测试与验收

- 修改测试前读取 [tests/AGENTS.md](tests/AGENTS.md)；Skill / Agent 沙盒评测使用 Promptfoo（`npx promptfoo@latest eval -c evals/cases/<group>/<case>/promptfooconfig.yaml`，详见 [evals/README.md](evals/README.md)）。
- 默认 `make test` 和工作流只执行 `tests/cases/`。本地按需指定 `TEST=ci`、`TEST=agent` 或 `TEST=all`。
- 仓库门禁运行 `bash scripts/checks/check_all.sh`。
