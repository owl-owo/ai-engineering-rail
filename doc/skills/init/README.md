# rail-init · 最小化业务项目接入

当需要将 C++、Python、TypeScript 或混合语言业务仓库接入 Rail，或为已部分接入的项目补齐规则与检查入口时，`rail-init` 约束 Agent 以最小侵入方式运行 `rail init` 与 `rail check`，保留项目既有的构建、测试与 CI 体系，不预填计划或用例，并在交接前核查本机软链与忽略规则来源。

## 怎样使用

在目标业务项目的根目录发起新会话并调用 `rail-init`。例如：

> 使用 `rail-init` 将这个 Python + TypeScript 混合项目接入 Rail，保留我们现有的 Makefile 和 CI 检查命令。

> 这个仓库之前接入过一半，用 `rail-init` 检查缺了哪些项目规则或看板文件并只补缺项。

> 在 monorepo 的 `services/billing` 子项目下接入 Rail，重点核实项目根目录和本地 `.git/info/exclude` 忽略情况。

把插件安装到宿主用户目录（`install.sh`）、开始新需求规划、代码评审、缺陷修复、原子提交或规则剪枝审计，不使用本 Skill。

## 阅读目录

| 中文译本 | 说明 |
| :--- | :--- |
| [主流程与红线（中文译本）](guide-zh.md) | 对应 `SKILL.md`：三档分流、核心红线、三步接入与忽略核查、交付模板与止损规则 |

维护时以英文运行时文件 [skills/init/SKILL.md](../../../skills/init/SKILL.md) 为唯一权威源，改动后同步更新本目录译本。插件安装只分发 `skills/init/`，本目录不进入运行期上下文。
