# ai-engineering-rail 任务看板

[首发计划](PLAN.md) · 同错连续 3 次或累计失败 8 次时，将卡片、错误和指纹移入 Blocked，等待人工处理。

## Todo

## In Progress

## Blocked

## Done

- **`PUB-01` 统一发布版本与命令提示** `[tier: medium | route: single | scope: plugin.json,.claude-plugin,pyproject.toml,uv.lock,examples/ts-smoke-demo,scripts/install.sh,scripts/rail_cli.py,tests/test_review.py | depends: none]`
  - 仅调整项目自身版本、提示和获准修改的断言，保留外部执行器拦截。
  - 清单和锁文件中的项目版本均为 `0.1.0`。不支持的评审参数返回 2，提示正确入口。

- **`PUB-02` 整理首发文档与发布说明** `[tier: low | route: single | scope: README.md,README.en.md,docs,scripts/README.md,kanban | depends: PUB-01]`
  - 介绍当前能力、适用边界和安装方法，保留可复用的规则验收场景。
  - 中英文入口指向同一版本，仓库内文档链接可达，安装示例在隔离目录可用。
