# Skill 编写规范与中文译本总览

本目录集中存放 `owl-rail` 的 Skill 编写规则译本以及各运行时 Skill 的人类阅读中文入口与逐文件译本。

- **运行时权威源**：位于 [`skills/`](../../skills/)（新重构 Skill 采用纯英文运行时，插件安装仅分发 `skills/<name>/`）。
- **本目录定位**：仅供人类阅读与审阅，不进入插件运行期上下文；目录下严禁出现命名为 `SKILL.md` 的文件，且 `skills/` 运行时文件禁止反向链接本目录。

## 规范与设计指南

| 文档 | 说明 | 对应英文权威源 |
| :--- | :--- | :--- |
| [通用 Coding Skill 设计指南](../../skills/README.md) | 面向人类：什么是优秀 Skill、运行期架构、设计取舍与 `bug-fix` 标本 | —（中文直写，不喂给生成器） |
| [owl-rail Skill 编写规则（中文译本）](rules-zh.md) | `owl-rail` 仓库硬约束、5 条质量红线、需求单格式与 3 项验收门禁 | [skills/RULES.md](../../skills/RULES.md) |

## 各 Skill 中文阅读入口

| Skill | 状态 | 中文入口 | 英文运行时入口 |
| :--- | :--- | :--- | :--- |
| `rail-plan` | 已拆分为独立纯英文 + 译本 | [plan/README.md](plan/README.md) | [skills/plan/SKILL.md](../../skills/plan/SKILL.md) |
| `rail-run` | 已迁移纯英文 + 译本（精简为 4 文件） | [run/README.md](run/README.md) | [skills/run/SKILL.md](../../skills/run/SKILL.md) |
| `rail-fix-bug` | 已迁移纯英文 + 译本 | [fix-bug/README.md](fix-bug/README.md) | [skills/fix-bug/SKILL.md](../../skills/fix-bug/SKILL.md) |
| `rail-commit` | 已迁移纯英文 + 译本 | [commit/README.md](commit/README.md) | [skills/commit/SKILL.md](../../skills/commit/SKILL.md) |
| `rail-review` | 已迁移纯英文 + 译本 | [review/README.md](review/README.md) | [skills/review/SKILL.md](../../skills/review/SKILL.md) |
| `rail-init` | 已迁移纯英文 + 译本 | [init/README.md](init/README.md) | [skills/init/SKILL.md](../../skills/init/SKILL.md) |

*(剩余 Skill — `prune` — 将在下一轮按同样模式补齐纯英文运行时与本目录中文译本。)*
