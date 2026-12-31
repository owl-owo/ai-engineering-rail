# Rail 发布指南

平时照常提交代码。推送到 `main` 会触发[发布工作流](../.github/workflows/release.yml)。有可发布的变更时，Release Please 会开一张发布 PR，之后把新变更汇总到这张 PR。继续开发时让它保持打开。**准备发版时，再由维护者合并这张 PR。** 合并后的主分支还要通过门禁，随后机器人创建 Git 标签和 GitHub Release。

## 一次性设置

在[仓库 Actions 设置](https://github.com/owl-owo/ai-engineering-rail/settings/actions)的 Workflow permissions 下，开启 **Allow GitHub Actions to create and approve pull requests**。保留默认只读权限。只有 `prepare` 任务使用内置令牌写入仓库内容、PR 和标签。工作流没有审批或自动合并步骤。若选项不可用，检查组织策略。

## 提交如何影响版本

| 从 0.1.0 开始，分别提交 | 预期结果 |
| --- | --- |
| `feat(dispatch): 支持执行者分工` | 候选 0.2.0 |
| `fix(install): 修复路径解析` 或 `perf: 缩短检查时间` | 候选 0.1.1 |
| `feat!: 移除旧接口` | 1.0 前升级次版本，1.0 起升级主版本 |
| 只有 `docs`、`test`、`ci` 或普通 `chore` | 通常不单独生成发布 PR |

版本按上次发布后的累计变更计算。功能和修复一起发布时取较大的升级幅度。[配置](../release-please-config.json)定义中文分类，条目保留提交原文。使用 squash 合并普通 PR 时，确认最终提交标题保留类型。

## 合并前

1. 在 [Actions → Release](https://github.com/owl-owo/ai-engineering-rail/actions/workflows/release.yml) 找到本次推送。`check` 验证主分支，`prepare` 检查主分支是否已前移，再处理发布。机器人新建或更新 PR 时，`candidate` 检出 PR 的具体提交并复用[同一门禁](../.github/workflows/ci.yml)。没有候选更新时跳过此任务。
2. 打开 [Pull requests](https://github.com/owl-owo/ai-engineering-rail/pulls) 中的 `chore(main): release …`。核对最新候选提交与通过检查的提交相同。候选检查属于 main 的工作流，未配置分支保护时，按钮可点击不代表验证成功。检查失败或提交不一致时先暂缓合并。
3. 在 Files changed 中核对 `CHANGELOG.md`、[版本清单](../.release-please-manifest.json)、`pyproject.toml`、`uv.lock` 中的 Rail 条目、两份插件清单和双语 README。第三方依赖、TS 示例和历史文档不随版本更新。机器人可能重写候选分支，持久修复应先进入 main。
4. 确认无误后点击 **Merge pull request**，再点击 **Confirm merge**。保留机器人生成的发布 PR 标题、正文结构及状态标签。无需手工推送 Git 标签。

首发的 Git 标签是 [v0.1](releases/v0.1.md)，清单版本为 `0.1.0`。首次生成 0.2.0 候选时，`prepare` 将 PR 正文和 CHANGELOG 的比较范围改为 `v0.1...候选提交SHA`。这样在正式标签创建前也能查看差异。链接指向补写链接前的快照，门禁验证补写后的提交。若机器人重建候选，会重新校正链接。后续三段式版本沿用 Release Please 默认链接。

## 合并后如何决定能否发布

**哪次提交通过门禁，就只允许给那次提交打标签。** Release Please 只负责维护候选，工作流设置了 `skip-github-release: true`。正式发布由 `prepare` 在串行任务中运行[发布保护脚本](../scripts/release_guard.py)。

| 检查结果 | 工作流行为 |
| --- | --- |
| 开始检查时 `main` 已前移 | `skip`，跳过过期任务 |
| 没有已合并且带 `autorelease: pending` 的 PR | `candidate`，交给 Release Please 维护候选 |
| 唯一待发布 PR 由本仓库机器人从发布分支合并，合并 SHA 等于本次门禁 SHA | `publish`，校验版本并发布 |
| 重跑已标记 `autorelease: tagged` 的同一合并提交 | `complete`，核验已有结果 |
| 查询失败、多个待发布 PR、身份异常、SHA 不符或版本冲突 | 任务报 `[RELEASE BLOCKED]` 并停止 |

脚本从通过门禁的提交读取版本清单和 CHANGELOG，核对 PR 标题及第一条版本记录。创建 Git 标签时指定完整提交 SHA，读取标签确认指向后再创建正式 Release。核对 Release 内容和标签后，先添加 `autorelease: tagged`，再移除 `autorelease: pending`。这些操作分步完成，中途失败时可能已创建部分对象。

## 发布后核对

打开 [Releases](https://github.com/owl-owo/ai-engineering-rail/releases)，确认新版本标为 Latest，标签指向发布 PR 的合并提交，ZIP 和 tar.gz 源码包可下载。也可以在仓库目录用 GitHub CLI 只读核对。

```sh
gh run list --workflow release.yml --limit 5
gh pr list --base main
gh release view --json tagName,url

# 以已发布的 PR #1 为例，核对其他版本时同时替换编号和标签
gh pr view 1 --json mergeCommit,labels
git ls-remote origin refs/tags/v0.2.0
gh release view v0.2.0 --json tagName,targetCommitish,isDraft,isPrerelease
```

核对 `check` 日志中的检出 SHA、PR 的 `mergeCommit.oid` 和远端 Git 标签指向。三者必须一致。单看 Release 页面上的版本号或工作流绿灯无法确认这一点。

## 发布中断后如何恢复

假设发布 PR 合并为 A，门禁失败。即使随后修复的提交 B 通过门禁，B 的工作流也会报告旧 PR 号、A 和 B 两个 SHA，并停止发布。先核对 PR、标签和 Release 的实际状态，再选择恢复方式。

1. **临时故障且 main 仍为 A**。在 Actions 中重跑 A 的失败任务。标签已存在且正确时复用它。Release 内容也一致时只补齐 PR 标签。重跑不会覆盖已有发布。
2. **A 有缺陷或 main 已前移，尚无标签和 Release**。维护者确认放弃旧候选后，在修复 PR 中撤销旧发布 PR 引入的版本和日志变化，保留业务修复，核对版本清单、锁文件、插件和双语 README。确认原发布任务已停止、远端仍无发布对象后，由维护者移除旧 PR 的 `autorelease: pending`，再合并修复 PR。重新审核机器人生成的候选及完整日志，确认包含修复后再决定是否合并。
3. **标签或 Release 已存在且 main 已前移**。旧任务会跳过。暂停自动发布，由维护者核对原门禁、实际提交和发布说明。若已正确发布，仅修复 PR 状态。若有冲突或已发版本包含缺陷，保留历史标签，人工处理冲突并准备新版本。不要移动同名标签或把旧 PR 标成已发布来绕过检查。

## 出错时

| 现象 | 处理 |
| --- | --- |
| `check` 失败 | 打开失败步骤。在干净副本运行 `uv lock --check`、`uv sync --frozen`、`npm ci --prefix examples/ts-smoke-demo` 和 `bash scripts/gate_check.sh`。涉及发布 PR 时按上节恢复。 |
| 看到 `RAIL_GUARD_BASE` 错误 | 核对完整历史和基准 SHA。PR 比较目标分支提交与测试合并结果，Push 比较推送前后，候选比较 main 与 PR 提交。基准缺失、全零或对象不可读时检查失败。 |
| 第五关拦截测试变更 | 检查 `git diff <基准SHA> HEAD -- tests/`。恢复误删断言或移除跳过标记。CI 不采纳工作区解锁标记。确需修改旧测试时先人工评审处理。 |
| 未创建 PR | 检查是否有可发布提交、是否已存在发布 PR、主分支是否前移、Actions 权限是否允许创建 PR。机器人触发的独立 PR 工作流若等待审批，可在 PR 页面核实后批准运行。 |
| `candidate` 报版本不一致 | 检查版本配置和 README 的 `x-release-please-version` 标记。修复后核对重新生成的候选。若内容未刷新，先确认机器人实际更新了候选提交。 |
| 合并后未发布 | 查看合并提交对应的 `check` 和 `prepare`，检查 PR 状态标签、写权限和现有 Release。多个待发布 PR 需逐一核对，禁止批量清除状态。 |
