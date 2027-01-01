# rail-commit · 每笔独立验收的原子 Git 提交

当开发或修复完成、需要把改动整理成干净的原子提交时，`rail-commit` 约束 Agent 按可独立交付与回滚的行为拆分改动，在不破坏用户已有暂存区和未提交工作的前提下，对每一笔候选提交的精确文件树（`git write-tree`）独立执行门禁验收，再按仓库历史语言与 Conventional Commits 风格提交，并仅在明确要求时执行安全的常规推送。

## 怎样使用

在新会话中明确授权提交（或拆笔提交、提交并推送）时调用 `rail-commit`。例如：

> 把刚才改完的两个独立功能按职责拆成两笔原子提交，每笔单独跑完门禁再 commit，不要 push。

> 提交本次所有授权修改，commit 风格参考历史记录，最后推送到 `origin/develop`。

> 工作区里既有我自己之前暂存的草稿，又有这次授权修的 3 个文件，只把授权修的 3 个文件做一笔提交，不要动我原来的暂存区。

仅解释历史提交、做代码审查、排查缺陷、创建 PR 或做发版合并时，不使用本 Skill。

## 阅读目录

| 中文译本 | 说明 |
| :--- | :--- |
| [主流程与红线（中文译本）](guide-zh.md) | 对应 `SKILL.md`：四档分流、核心红线、四步流程、交付模板与止损规则 |
| [隔离暂存与中间提交验收（中文译本）](isolated-verification-zh.md) | 对应 `references/isolated-verification.md`：混合差异块与 `GIT_INDEX_FILE`、游离 worktree 独立验收、钩子改写复验 |

维护时以英文运行时文件 [skills/commit/SKILL.md](../../../skills/commit/SKILL.md) 及 [isolated-verification.md](../../../skills/commit/references/isolated-verification.md) 为唯一权威源，改动后同步更新本目录译本。插件安装只分发 `skills/commit/`，本目录不进入运行期上下文。
