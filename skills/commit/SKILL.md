---
name: rail-commit
description: Stage and create atomic Git commits when the user requests a commit or split. Push only on explicit request. Do not trigger for explaining a past commit.
---

# 每笔提交独立验收

每笔提交都要有一个明确目的。从其父版本应用这笔改动后，应能独立检出、构建和验证，并能按依赖顺序回滚。拆分以能独立交付的行为为界，不能只按目录或文件类型拆。

## 确认范围和分组

1. 查看 `git status --short`、`git diff` 和 `git diff --cached`，区分用户已有工作与本次授权内容。遇到未完成的 merge、rebase、cherry-pick 或 revert，先确认操作意图。
2. 列出每组目的、依赖、必要测试和验收命令。若先改公共接口会让旧调用方无法编译，将接口、调用方及必要回归用例合并，或先提交可独立验证的兼容步骤。不能靠后续提交修好中间版本。
3. 只显式暂存授权路径。混合文件按已确认的差异块处理。保留用户暂存状态，禁止整库暂存、重置用户暂存区或带入凭据、临时文件和无关内容。若已有暂存内容不属于本次提交，先隔离候选快照，无法可靠分离时停止并说明冲突。

## 对每一笔候选提交重复以下步骤

1. 用 `git diff --cached --stat`、`git diff --cached` 和 `git diff --cached --check` 核对实际内容、删除项及范围。记录待提交的父版本和文件树，可用 `git write-tree` 标识当前索引。若使用独立索引，以实际用于提交的索引为准。
2. 先确认工作树和候选版本一致，检查未暂存改动、未跟踪依赖和旧构建产物。存在差异或无法排除干扰时，将该笔完整快照放入干净的临时副本，按锁文件准备依赖。验收依赖 Git 历史时保留正确父版本与暂存差异。禁止靠覆盖、清理或藏起用户工作来获得干净环境。
3. 运行项目规定的门禁。存在 `scripts/checks/check_all.sh` 时优先运行 `bash scripts/checks/check_all.sh`，补齐必要构建、静态检查、单测和本组 AC。记录快照、命令、退出码、测试数及未运行项。只有同一候选快照、相同验证条件和完整证据才可复用。最终工作树通过不能证明中间提交通过。
4. 任何必需项失败或缺失时停止这笔提交，查明原因、修复或重新分组，再从该笔重新验收。提交前复核父版本和内容未变化。禁止使用 `--no-verify`、`-n` 或关闭钩子绕过门禁。
5. 参考 `git log --oneline -n 5` 确认历史语言，使用 Conventional Commits。提交后用 `git show --stat HEAD`、`git status --short` 核实范围和剩余修改。比对实际提交的父版本和 `git rev-parse 'HEAD^{tree}'` 与验收记录。若钩子等改变内容，先复核并补验，再继续下一笔或推送。

## 交付

逐笔给出提交号、目的和验证依据，说明仍在工作区的内容。用户明确要求推送时，核对目标远端、分支及待推送的完整提交范围，常规推送后核对远端提交号。禁止强推。
