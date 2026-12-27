# ai-engineering-rail v0.1 首发计划

## 目标与边界

用户应能从 GitHub Release 找到稳定的源码、安装方法和能力说明。以同一个通过验证的 Git 提交作为发布依据。Git 标签使用 `v0.1`，插件和包清单使用三段式版本 `0.1.0`。

首发只整理当前交付内容。保留提交历史、第三方依赖版本和无关的本地编辑。宿主行为评测按 [M5 方案](../docs/M5-evaluation.md) 后续实施。

## 验收与发布顺序

1. 在 [看板](BOARD.md) 逐卡核对清单和首发说明。运行 `uv lock --check --offline` 和 `git diff --cached --check`，均应返回 0。
2. 在独立副本中按 [仓库说明](../README.md) 准备依赖，运行 `bash scripts/gate_check.sh`，六项检查全部通过。核对暂存树与待发布提交一致。
3. 人工检查点为发布范围、标签名和已有测试的变更授权。发现标签冲突、非预期文件或验收失败时停止发布。
4. 推送 `main` 并确认 GitHub Actions 成功，再推送附注标签并发布正式 Release。用 `git ls-remote origin refs/heads/main 'refs/tags/v0.1*'` 核对标签解引用后的提交，用 `gh release view v0.1 --json tagName,isDraft,isPrerelease,url` 确认公开发布。

## 实施卡片

卡片的范围、依赖和验收条件统一记录在 [任务看板](BOARD.md)。发布状态以 [GitHub Release](https://github.com/owl-owo/ai-engineering-rail/releases/tag/v0.1) 为准。
