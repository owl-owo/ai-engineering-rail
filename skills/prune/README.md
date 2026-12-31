# 回放一条候选规则

从插件根目录运行。任务文件参考 [JSON 示例](./resources/ablation_tasks.example.json)。把其中的提交、测试路径和命令替换为目标项目真实值。仅使用可信的任务与命令，Git 工作区隔离文件修改，无法隔离外部服务。

```sh
python3 skills/prune/scripts/prompt_audit.py "$PROJECT"
python3 skills/prune/scripts/ablation_eval.py --repo "$PROJECT" --tasks "$TASKS" \
  --prompt-file AGENTS.md --remove-text "$RULE" --runner-cmd "$RUNNER" --json
```

RUNNER 为用户指定的本地命令模板，可引用 `{prompt}`、`{task_id}` 和 `{workdir}`。每次运行使用独立 worktree。先运行任务，再从 done_commit 取回指定测试，最后执行 verify_cmd。

逐例通过变失败时保留规则。数据不完整、执行器异常、测试恢复失败、基线零通过或候选仍有未解决失败时调查。不得消融安全锁。未来扩展见 [M5](../../bak_docs/M5-evaluation.md)。

先按[行为等价性核对表](./references/equivalence.md)确定需要比较的行为和证据。上面的命令只移除一处精确匹配的文字，无法直接评估任意改写、跨文件迁移或宿主是否读取新入口。出现 CUT 也要核实这些条件，证据不全时保留原规则。通过全部核对后提交变更建议，经人确认再删除。

## 复盘记录示例

以下内容用于展示如何记录判断依据。实际复盘必须替换为真实证据，缺失时标为未知。

| 字段 | 示例 |
| --- | --- |
| 来源与范围 | 某项目一次批量导入失败，关联工单和失败日志，仅适用于该项目的导入模块 |
| 触发条件与后果 | 输入含重复记录时重复扣减库存，正常导入应保持原有行为 |
| 替代证据 | 新增重复输入回归用例，确认旧实现失败、修复后通过，并保留正常输入用例 |
| 保留的职责 | 业务负责人仍需决定冲突时拒绝、合并或覆盖。自动化只验证已确认的策略 |
| 最终处理 | 项目内保留冲突策略和来源，通用 Skill 不增加库存业务规则。列出验证命令、结果和可回退版本 |

## 用 M5 比较两版行为

首轮评分器针对当时的七个入口。评估入口发生变化的新版本时，先重新确定适用的触发条件，保留历史判据用于复算。

用 [M5 回放指南](../../evals/README.md) 的预注册题目、受限会话和独立评分检查整版变化。先运行 `uv run python evals/fixtures.py --self-test` 与 `uv run python evals/grade.py --self-test`。在评分端从插件根目录运行 `uv run python evals/grade.py --runs "$RUN_DIR" --json`，报告另存到输入目录外。缺少评测工具或真实会话记录就列为待补证。

先看违规和逐题退化，再看缺测、两轮是否一致、完成率和成本。区分显式点名与自然触发，旧版缺入口只比较行为。REVIEW 只表示达到人工复核条件。整版结果不能作为单条规则的删除依据。
