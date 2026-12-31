# Rail 测试

| 目录 | 验证什么 | 主要内容 |
| --- | --- | --- |
| [cases/](cases/) | 工程脚本的确定性行为 | 安装与入口、方案交接、执行与恢复、交付验证。[环境](cases/env/)提供临时 Git 仓库和看板 |
| [agent/](agent/) | 模型如何使用 Rail | [Codex 会话](agent/run.py)、[工作流场景](agent/scenarios.md)和可独立演练的项目 |
| [ci/](ci/) | 仓库的持续集成与发布保护 | [测试分组](ci/test_groups.py)、[迁移授权](ci/test_migration.py)、[防误发](ci/test_release.py)和[离线 GitHub 环境](ci/env/release_api.py) |

## 语言包示例

| 示例 | 适合观察的行为 |
| --- | --- |
| [Python 命令行](agent/projects/python/README.md) | 最小项目的语言识别、原生 Plan 触发、修复 WAIT 输出和回归 |
| [C++ 有界队列](agent/projects/cpp/README.md) | 编译成功后，CTest 能否发现队列容量的边界错误 |
| [TypeScript 任务状态机](agent/projects/typescript/README.md) | 类型检查能否拒绝非法状态，业务测试能否发现合法但错误的状态 |

[测试规范和运行命令](RULES.md)
