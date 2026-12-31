# Rail 发布指南

**合并开发 PR 到 `main`，机器人汇总候选版本。准备发版时，维护者再合并发布 PR。** 两次合并都触发[发布工作流](../.github/workflows/release.yml)。只有发布 PR 的合并提交通过门禁，且仍是 `main` 最新提交，才可以创建正式标签和 GitHub Release。

```mermaid
flowchart TD
    A[开发 PR 通过检查] --> B[合并到 main]
    B --> C[复验 main 合并提交]
    C --> D[有可发布变更时创建或更新发布 PR]
    D --> E[验证最新候选，维护者评审]
    E --> F[合并发布 PR 到 main]
    F --> G[复验合并提交，核对版本与来源]
    G --> H[创建 Git 标签和 GitHub Release]
```

## 一次性设置

在 [Actions 设置](https://github.com/owl-owo/owl-rail/settings/actions) 保留默认只读权限，开启 **Allow GitHub Actions to create and approve pull requests**。只有 `prepare` 任务申请写权限。流程不自动批准或合并 PR。

建议保护 `main`，要求通过 PR 合并并检查 `Plugin Gate Check` 中的 `gate`。若机器人 PR 的检查在等待授权，先核对变更，再按 [GitHub 的工作流权限说明](https://docs.github.com/en/actions/concepts/security/github_token)批准运行。分支保护和仓库变量由维护者管理。

## 提交如何影响版本

| 假设上一版为 0.2.1 | 单独合并后的预期 |
| --- | --- |
| `feat(plan): 增加需求澄清` | 候选 0.3.0 |
| `fix(install): 修复路径解析` 或 `perf: 缩短检查时间` | 候选 0.2.2 |
| `feat!: 移除旧接口` | 1.0 前升级次版本，1.0 起升级主版本 |
| 只有 `docs`、`test`、`ci` 或普通 `chore` | 通常不单独创建发布 PR |

版本按上次发布后的累计变更计算。功能和修复一起发布时取较大的升级幅度。普通 PR 选择 squash 合并时，确认最终提交标题保留类型。[Release Please 配置](../.github/release-please-config.json)定义中文分类和随版本更新的文件。

两份发布文件都在 `.github/`。[发布工作流](../.github/workflows/release.yml) 用 `config-file` 指定规则，用 `manifest-file` 指定[版本清单](../.github/.release-please-manifest.json)。[发布脚本](../scripts/tools/release.py)从待发布的提交中读取同一份清单。清单中的 `.` 仍指仓库根包，配置中的文件路径也从仓库根目录计算。

## 合并前

1. **开发 PR**　从 `develop` 或开发分支向 `main` 提 PR。先通过[同一套门禁](../.github/workflows/ci.yml)，如有经人工评审的旧测试迁移，按下节处理。合并后在 [Actions → Release](https://github.com/owl-owo/owl-rail/actions/workflows/release.yml) 确认 `check` 对合并提交重新通过。
2. **候选版本**　`prepare` 调用 Release Please 新建或更新 [发布 PR](https://github.com/owl-owo/owl-rail/pulls)，标题为 `chore(main): release X.Y.Z`。继续开发时保持打开。没有候选更新时 `candidate` 可以跳过。
3. **发布 PR**　核对 `candidate` 检出的 SHA 与发布 PR 当前的 `headRefOid` 相同。此检查属于触发它的 `main` 工作流。若候选已变，旧结果不能证明新版本通过。核对八个文件的版本和变更范围，确认发布说明完整，再由维护者合并。保留机器人分支、PR 标题、正文结构和状态标签，无需手工推送标签。

| 版本依据 | 需要一致的内容 |
| --- | --- |
| [版本清单](../.github/.release-please-manifest.json) | 根包 `.` 的三段式版本号 |
| [插件清单](../plugin.json)、[Claude Code 清单](../.claude-plugin/plugin.json) | 两端 `version` 字段 |
| [Python 项目](../pyproject.toml)、[锁文件](../uv.lock) | 项目版本与唯一的 `owl-rail` 包版本 |
| [中文 README](../README.md)、[英文 README](../README.en.md) | 标题与安装标签，各保留 `x-release-please-version` 标记 |
| [更新日志](../CHANGELOG.md) | 最新章节对应本次版本，唯一且有正文 |

<a id="migration"></a>
## 仅在迁移旧测试时授权

第五关检查整个 `tests/`，其中[迁移用例](../tests/cases/test_migration.py)、[发布用例](../tests/cases/test_release.py)和[离线发布环境](../tests/env/release_api.py)单独受保护。普通 PR 无需设置变量。若确需批量替换旧断言，维护者先逐项核对删除内容、新旧覆盖关系和[场景大纲](../tests/README.md)，同时检查工作流和保护脚本本身。不能批准新增跳过标记。

在包含 PR 测试合并提交及完整历史的干净检出中，使用 PR 的目标分支 SHA 和 GitHub 生成的测试合并快照。以下示例将 `123` 换成开发 PR 编号。

```sh
pr=123
base=$(gh pr view "$pr" --json baseRefOid --jq .baseRefOid)
git fetch origin "refs/pull/$pr/merge"
candidate=$(git rev-parse FETCH_HEAD)
test "$(git rev-parse "$candidate^1")" = "$base" || exit 1
git diff --no-renames "$base" "$candidate" -- tests/
tree=$(git rev-parse "$candidate:tests")
printf '%s:%s\n' "$base" "$tree"
```

审核通过后，将最后一行的完整值写入 [Actions 仓库变量](https://github.com/owl-owo/owl-rail/settings/variables/actions) `RAIL_TEST_MIGRATION`。重新运行开发 PR 检查，保留变量至合并后的 `Release / check` 通过，再删除。授权绑定基准提交和完整的 `tests/` 快照，包括这三个受保护文件。即使 squash 改变合并 SHA，只要这两项相同就能复用。任一项变化都要重新评审。

[保护脚本](../scripts/checks/check_test_edits.py)按 `PROTECTED_TESTS` 逐个指定独立保护的文件。即使授权与快照完全匹配，CI 仍会拦截其中的断言删除。普通用例只允许经过评审的迁移。授权也不覆盖工作区、暂存区或发布候选检查。CI 忽略本地 `.rail-unlock` 和 `ALLOW_TEST_MODIFY`。检测到新增跳过标记仍会拦截。此机制依赖对工作流和保护脚本的代码审查。

## 合并后如何决定能否发布

`check` 先检查本次推送的 SHA，`prepare` 串行运行[发布保护脚本](../scripts/tools/release.py)。Release Please 设置了 `skip-github-release: true`，只有保护脚本负责正式发布。

| 实际状态 | 处理 |
| --- | --- |
| `main` 已前移 | `skip` 跳过过期任务 |
| 没有待发布的已合并 PR，也不是已完成发布的重跑 | `candidate` 检查是否需要更新候选 |
| 唯一待发布 PR 带 `autorelease: pending`，来自本仓库机器人的发布分支，合并 SHA 等于门禁 SHA | `publish` 再从该提交核对八个文件和 PR 标题，创建或复用标签、Release，最后补齐 PR 状态 |
| 同一提交的发布 PR 已标记 `autorelease: tagged` | `complete` 只核对已有标签与 Release |
| 多个待发布 PR、来源异常、版本不符、提交错位或发布对象冲突 | `[RELEASE BLOCKED]` 停止，保留现场供维护者核查 |

## 如何确认发布成功

在 [Releases](https://github.com/owl-owo/owl-rail/releases) 检查版本和说明。以下命令中的 PR 编号和标签应成对替换。首版实际标签为 `v0.1`，后续采用三段式版本。

```sh
gh run list --workflow release.yml --limit 5
gh pr list --base main
gh pr view 1 --json headRefOid,mergeCommit,labels
git ls-remote origin refs/tags/v0.2.0
gh release view v0.2.0 --json tagName,targetCommitish,isDraft,isPrerelease,url
```

正式发布时，`check` 检出 SHA、发布 PR 的 `mergeCommit.oid`、Git 标签目标和 Release 的 `targetCommitish` 应一致。确认 Release 已公开，PR 已有 `autorelease: tagged` 且不再有 `autorelease: pending`。

## 发布中断后如何恢复

- **原合并提交仍是 main 最新提交**　临时故障解除后重跑该次失败任务。已有标签正确就复用，已有 Release 也一致就只补 PR 状态。创建成功但列表暂不可见时，脚本最多再等 1、2、4 秒分别复查，不重复创建。
- **main 已前移，且没有标签和 Release**　新提交不能代替旧合并提交发布。维护者确认放弃旧候选后，准备修复 PR，撤回旧候选的版本和日志变更，保留业务修复。确认旧任务已停止且仍无发布对象，再由维护者移除旧 PR 的 pending 标签，合并修复 PR 并重新审核候选。
- **main 已前移且已有发布对象，或同名对象冲突**　暂停发布，核对原门禁、提交和发布说明。已正确发布的只修复状态。存在缺陷时保留历史标签，准备新版本。不要移动标签或冒充已发布。

## 出错时

| 现象 | 先检查 |
| --- | --- |
| `check` 失败 | 在 Codex 原生隔离副本（见[验收场景](../tests/README.md)） 运行 `uv lock --check`、`uv sync --frozen`、`npm ci --prefix tests/env/demo_project/typescript`、`bash scripts/checks/check_all.sh`，定位首个失败步骤 |
| `RAIL_GUARD_BASE` 错误 | 检查完整历史和基准 SHA。开发 PR 用目标分支提交，推送用推送前提交，候选用生成它的 main 提交 |
| `[GUARD-BLOCKED]` | 先检查误删断言和新增跳过标记，确需迁移才走[人工授权](#migration) |
| 未创建或更新发布 PR | 核实提交类型、已有发布 PR、机器人权限和 main 是否已前移 |
| `candidate` 失败 | 核对候选 SHA、八个文件和版本标记，在 main 修正生成逻辑后确认候选刷新 |
| 合并发布 PR 后未发布 | 查看对应 `check` 和 `prepare` 的决定、PR 状态及现有标签。逐项核对冲突，勿批量清除 pending 标签 |
