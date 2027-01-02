# 隔离暂存、中间提交验收与钩子改写恢复（中文译本）

> 本文为 [skills/commit/references/isolated-verification.md](../../../skills/commit/references/isolated-verification.md) 的人类阅读中文译本，运行时以英文原文为准。

仅在步骤 2–3 中工作树或暂存区与单笔候选提交不完全一致时按需阅读。严禁使用 `git stash`、`git restore`、`git clean` 或 `git reset --hard` 来简化工作区。

---

## 1. 混合文件差异块与保护用户原有暂存区

当同一文件混合了授权改动与无关改动，或用户暂存区已有不属于本笔提交的内容时：

1. **按差异块暂存（无冲突已有暂存时）**：
   - 构造只含已确认差异块的补丁文件，用 `git apply --cached <hunk.patch>` 仅应用到暂存区，并用 `git diff --cached` 核对。
2. **用独立临时索引隔离已有无关暂存（`GIT_INDEX_FILE`）**：
   - 将当前 `HEAD` 树读入临时索引文件，保持用户真实 `.git/index` 原封不动：
     ```bash
     TMP_IDX=$(mktemp /tmp/rail-commit-idx.XXXXXX)
     rm -f "$TMP_IDX"
     GIT_INDEX_FILE="$TMP_IDX" git read-tree HEAD
     GIT_INDEX_FILE="$TMP_IDX" git add <authorized-paths>
     TREE=$(GIT_INDEX_FILE="$TMP_IDX" git write-tree)
     ```
   - 用 `GIT_INDEX_FILE="$TMP_IDX" git diff --cached` 核对内容，并基于该精确 `TREE` 完成隔离验收与提交；结束后清理 `$TMP_IDX`，不改动用户原有暂存项。
3. **冲突止损**：若授权改动与用户已有暂存改动在同一行段重叠、无法可靠分离，立即停止并向用户报告具体文件与冲突差异块。

---

## 2. 在隔离 worktree 中独立验收中间提交

只要工作区存在未暂存改动、未跟踪文件或尚未提交的其余拆分组，直接在主工作树跑门禁就**不能**证明当前候选提交本身能通过。必须在游离临时 worktree 中验收精确快照：

```bash
PARENT=$(git rev-parse HEAD)
TREE=$(git write-tree)
TMPWT=$(mktemp -d /tmp/rail-verify.XXXXXX)
PATCH=$(mktemp /tmp/rail-patch.XXXXXX)

git diff --cached --binary > "$PATCH"
git worktree add --detach "$TMPWT" "$PARENT"
(
  cd "$TMPWT"
  git apply --index "$PATCH"
  test "$(git write-tree)" = "$TREE"
  # 按锁文件准备依赖（如需），再运行项目门禁：
  # bash scripts/checks/check_all.sh
)
git worktree remove --force "$TMPWT"
rm -f "$PATCH"
```

- **为何必须校验 `test "$(git write-tree)" = "$TREE"`**：确保隔离副本里测试的是与待提交内容逐字节一致的文件树，且保留了准确的父提交历史。
- **依赖与构建产物**：按锁文件准备依赖（或只读复用共享虚拟环境/缓存，不污染跟踪文件），严禁依赖主工作树里的旧构建产物。
- **清理边界**：只删除本次新建的临时 worktree 与补丁文件，严禁对用户主工作树执行任何清理命令。

---

## 3. Pre-commit 钩子改写内容后的复核补验

每次 `git commit` 后，务必比对 `git rev-parse 'HEAD^{tree}'` 与提交前已验收的 `TREE`：

1. 若两者一致，说明实际提交快照与验收快照完全相同。
2. 若不一致（例如格式化或自动修复钩子改写了文件）：
   - 用 `git show HEAD` 与 `git status --short` 逐项审阅钩子引入的全部改动；
   - 基于实际提交后的 `HEAD` 快照重新运行全部必需门禁（若主工作区仍有未暂存改动，同样在隔离 worktree 中补验）；
   - 若钩子破坏了检查或带入意外改动，先修复并重验，再继续下一笔提交或推送。
