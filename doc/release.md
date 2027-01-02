# owl-rail 发布指南

日常在 `develop` 开发。准备发布时，从本仓库的 `develop` 向 `main` 提一个 PR，等 [CI](../.github/workflows/ci.yml) 通过后选 **Create a merge commit**，保留每条提交的类型和正文。合并就是发布授权，无需本地发版命令、手工打标签或第二个 PR。

## 版本和发布说明

[semantic-release](https://semantic-release.org/) 从上次正式标签开始分析所有新提交，选最大的升级幅度。假设上一版是 `v0.2.1`，以下各行独立计算。

| 提交 | 结果 |
| --- | --- |
| `fix:`、`perf:` | `v0.2.2` |
| `feat:`，可同时包含修复 | `v0.3.0` |
| 提交页脚单独一行 `BREAKING CHANGE: 移除旧接口` | `v1.0.0`，0.x 阶段也升级主版本 |
| 只有普通的 `docs:`、`test:`、`ci:`、`chore:` | 不创建版本 |

破坏性变更请写完整页脚，不依赖标题中的感叹号。合并前检查上次发布以来的全部变更，尤其是升级和安装步骤。压缩合并会丢失原提交类型，可能导致版本计算错误。

Git 标签是正式版本的唯一依据。新版本说明见 [GitHub Releases](https://github.com/owl-owo/owl-rail/releases)，[CHANGELOG](../CHANGELOG.md) 保留历史。Python 工具使用固定开发版本 `0.0.0.dev0`，本地插件清单省略版本字段。发布不会改写仓库文件，也不向 npm 发布。

## GitHub 设置与防误发

建议保护 `main`，要求 PR 和 `gate` 检查通过，禁止强推和直接写入。发布只需要默认的 GitHub Actions 令牌，无需授权机器人创建 PR。[工作流](../.github/workflows/release.yml) 在 `main` 推送后按以下顺序执行。

1. `check` 复用完整门禁，比较推送前的基准与实际合并提交。失败时不启动发布。
2. `release` 串行执行，排除强推和删除分支。检出同一个 SHA 和完整历史，向 GitHub 查询该提交关联的已合并 PR，核对目标、来源仓库、分支及合并 SHA。查询失败或来源不符时停止。
3. 如果远端 `main` 已前移，跳过旧任务。否则使用工作流指定的 Node 和 semantic-release 版本，生成发布说明、创建标签及 GitHub Release。只给发布任务授予内容写入和 PR 读取权限。

## 核对与恢复

在 [Actions](https://github.com/owl-owo/owl-rail/actions/workflows/release.yml) 中核对运行提交、版本分析结果和标签。用 `git ls-remote origin refs/tags/vX.Y.Z` 核对标签指向通过检查的合并提交。用 `gh release view vX.Y.Z` 查看说明和公开状态。将示例中的版本替换为实际标签。

- **没有标签**　若日志显示没有需要发布的提交，流程已正常结束。若接口或门禁失败，排除故障后只重跑仍对应当前 `main` 的任务。旧任务不会替新提交发布。
- **标签已存在，Release 缺失**　普通重跑可能判定无新提交。先核对标签目标、原门禁和发布说明，确认没有同标签的草稿或公开版本。维护者可在 GitHub Releases 选择已有标签，生成并审核说明后补发。
- **重复运行或冲突**　同一提交已有正确标签及 Release 时无需操作。若同名标签指向不同提交，暂停并核查历史，不移动标签。已发布的缺陷通过新版本修复。

<a id="migration"></a>
## 仅在迁移旧测试时授权

第五关检查整个 `tests/`，其中[迁移用例](../tests/ci/test_migration.py)、[发布用例](../tests/ci/test_release.py)和[离线发布环境](../tests/ci/env/release_api.py)单独受保护。普通 PR 无需设置变量。若确需批量替换旧断言，维护者先逐项核对删除内容、新旧覆盖关系和[测试大纲](../tests/AGENTS.md)，同时检查工作流和保护脚本本身。不能批准新增跳过标记。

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

当前迁移已在 PR 中核对，工作流带有一次性的默认授权，绑定 `main` 基准 `e24a8edf30255884569b9b665a508dda74492230` 和经核对的测试树。旧断言对照见[核对记录](../tests/ci/ASSERTION_AUDIT.md)。当基准或测试树改变时，该授权自动失效，需要重新核对并设置新的仓库变量。此默认值不影响其他目标分支，仓库变量优先生效。

审核通过后，将最后一行的完整值写入 [Actions 仓库变量](https://github.com/owl-owo/owl-rail/settings/variables/actions) `RAIL_TEST_MIGRATION`。重新运行开发 PR 检查，保留变量至合并后的 `Release / check` 通过，再删除。授权绑定基准提交和完整的 `tests/` 快照，包括整个维护测试目录。即使最终合并 SHA 不同，只要这两项相同就能复用。任一项变化都要重新评审。

[保护脚本](../scripts/checks/check_test_edits.py)通过 `PROTECTED_TESTS` 独立保护整个 `tests/ci/`。即使授权与快照完全匹配，CI 仍会拦截其中的断言删除。普通用例只允许经过评审的迁移。授权也不覆盖工作区或暂存区。CI 忽略本地 `.rail-unlock` 和 `ALLOW_TEST_MODIFY`。检测到新增跳过标记仍会拦截。此机制依赖对工作流和保护脚本的代码审查。
