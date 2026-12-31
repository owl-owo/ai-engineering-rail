[English](README.en.md)

![ai-engineering-rail](assets/readme/hero-zh.svg)

# ai-engineering-rail 0.2.1 <!-- x-release-please-version -->

为 Antigravity、Claude Code 与 Codex CLI 提供六个工程 Skill。按计划由主 Agent、宿主原生子 Agent 或可选的 owl-delegate 执行任务。Rail 在本地检查代码与任务边界。运行时 Python 脚本只依赖标准库，项目仍需相应的编译器、检查工具和测试框架。

## 深入了解 Rail

- [新版设计总览](doc/README.md) 介绍目标工作流、Plan 阶段和 Skill 评测方法。
- [规则验收场景](bak_docs/rule-scenarios.md) 用反例检查单卡交接、独立出题、六维评审、逐笔提交和规则删改。
- [系统设计与流程图](bak_docs/README.md) 解释六个 Skill 如何交接、宿主和脚本各自负责什么、失败时谁来决定停止。
- [脚本手册](scripts/README.md) 按脚本名或错误信息查调用链、读写路径、退出码和测试。
- [跟着一张卡做实验](bak_docs/walkthrough.md) 在临时项目里复现失败、修复和评审，亲自验证工作树与暂存区的区别。

## 安装与卸载

[最新发布](https://github.com/owl-owo/ai-engineering-rail/releases/latest) · [首发说明](bak_docs/releases/v0.1.md) · [维护者发布指南](bak_docs/release.md)

安装器默认接入三个宿主。只用其中一个时，在安装命令末尾加上 `--target antigravity`、`--target claude-code` 或 `--target codex`。安装后请保留源码目录，命令和 Skill 会通过软链接访问它。

首版 0.1.0 的 Git 标签是 `v0.1`，该版本还不含三种执行方式。要使用执行者分工，请安装包含此功能的版本或从相应源码目录运行安装器。已有 Codex 安装需重新同步全局规则，并在新会话中使用。

```sh
tag=v0.2.1  # x-release-please-version
[ "$tag" = v0.1.0 ] && tag=v0.1
git clone --branch "$tag" --depth 1 https://github.com/owl-owo/ai-engineering-rail.git
cd ai-engineering-rail
export RAIL_ROOT="$PWD"
bash scripts/install.sh
export PATH="$HOME/.local/bin:$PATH"
rail --help
# 卸载时执行 bash scripts/install.sh --uninstall
```

三个宿主共用 [全局工程契约](rules/AGENTS.md)。Antigravity 从启用的插件目录加载规则。Codex 通过安装器更新全局 AGENTS.md 的标记区块。Claude Code 通过 `~/.claude/rules/ai-engineering-rail.md` 软链接加载规则，同时接入六个 Skill 和 PreToolUse 钩子。

**核对 Claude Code 规则**　启动新会话，用 `/context all` 查看 Memory files。安装器保留个人 `CLAUDE.md` 和其他规则，同名文件或其他来源的链接会阻止安装。详见[安装、核验与卸载](scripts/README.md#claude-rules)。

## 使用

原生 `/plan` 从用户场景出发，按需核对项目事实并澄清影响方案和验收的分歧。要实施修复，可以说「修复报表日期，只允许改报表模块」。升级时重新运行安装器并打开新会话，同步规则与 Skill。

![从计划到复盘](assets/readme/workflow-zh.svg)

| 入口 | 行为 |
| --- | --- |
| rail-init | 在业务仓库运行 `rail init`，保留已有文件。自动识别失败时可用 `--lang cpp,py,ts` 的子集。 |
| rail-run | 审批原生 /plan 后，从项目 PLAN.md 与 BOARD.md 读取目标、验收条件和状态，按卡工作。 |
| [rail-fix-bug](skills/fix-bug/SKILL.md) | 核实缺陷证据，在授权内复现、修复和回归。原卡失败时沿用卡号和计数。 |
| rail-review | `rail review` 执行本地检查，按改动生成含风险清单的评审包。宿主核对需求、差异和覆盖范围。 |
| rail-commit | 核验实际暂存区，按授权原子提交，保留无关修改。 |
| rail-prune | [体检与消融](skills/prune/README.md)。后续评测实施见 [M5 评测流程](bak_docs/M5-evaluation.md)。 |

```sh
# 在业务仓库根目录执行，RAIL_ROOT 指向本插件源码根目录
rail init
rail format                     # 仅检查，显式 --write 才格式化
rail check
rail review --staged            # 评审材料限暂存区，门禁检查当前工作树
python3 "$RAIL_ROOT/scripts/route_check.py" --cards TASK-01
```

不传 `--cards` 只扫描结构。实际派发须显式给出卡号。默认 single，并行需 2～3 卡且无未完成依赖、重叠路径或共享可变状态。宿主记录真实失败日志，连续同错 3 次或累计失败 8 次停机，人工处理 Blocked。具体命令见 [rail-run](skills/run/SKILL.md)。

默认评审分别收集项目内暂存与未暂存改动。未跟踪文件仅列名。二进制、未跟踪或超过 24,000 字符的差异会标记 INCOMPLETE 并返回 2。Git 读取错误或必查项失败时停止，检查工具的非零退出码可原样返回。退出 0 只说明命令完成，不能代替语义评审。若要评审待提交快照，须确认当前工作树与暂存区一致或在隔离副本复验。

## 谁来执行任务

先拆分需求，再按当前会话的能力选择执行者。旧卡无需修改。下面三张卡分别由主 Agent、宿主原生子 Agent 和独立安装的 [owl-delegate](https://github.com/owl-owo/owl-delegate) 执行。

```markdown
- **`CSV-01` 确定导出接口** `[tier: medium | route: single | scope: api.md | depends: none]`
- **`CSV-02` 检查调用方** `[tier: low | route: single | executor: native | scope: export.py | depends: CSV-01]`
- **`CSV-03` 实现字段转义** `[tier: medium | route: single | executor: owl-delegate | scope: escape.py | depends: CSV-02]`
```

省略 `executor` 等同于 `main`。只有第三张卡会调用 owl-delegate。没有插件也能用原生子 Agent，两者都没有时可由主 Agent 依次完成。随计划一次确认分工、接收方、共享文件及读写权限，范围内无需逐卡再问。

普通委派明确未派出且无写入时，主 Agent 在原卡记明原因并接手。执行异常、超时或部分写入时暂停告知用户。主 Agent 验收后才记 Done。详见[交接规则](skills/run/SKILL.md)和 [CSV 演练](bak_docs/rule-scenarios.md)。

## 语言包与验证

每个 [语言包](language-packs/) 提供 `runner.py`、`checklist.md` 和 `resources/`。共同配置变更加载所有已检测语言的清单。新增语言参考 [包接口](language-packs/README.md)。

- C++20 使用 CMake、CTest 和 Clang 工具。无 CMake 时可用 clang++ 或 g++ 回退编译。未执行的格式与静态分析须单列。[队列示例](examples/cpp-smoke-demo/README.md)
- Python 使用 Ruff，按项目配置运行 mypy 和 pytest。缺必需工具会阻止交付。
- TypeScript 使用 Biome、tsc 或项目 typecheck、Vitest 或 npm test。[状态机示例](examples/ts-smoke-demo/README.md)

在插件根目录准备 Python 3.12、uv、Node 24、npm 和上述 C++ 工具，执行以下命令。CI 使用同一入口。

```sh
uv sync --frozen
npm ci --prefix examples/ts-smoke-demo
bash scripts/gate_check.sh
```

测试会在临时目录演练故障。用户手工设置的 `.rail-unlock` 或 `ALLOW_TEST_MODIFY=1` 会跳过对应测试保护。正式验收还应在未解锁的干净副本中运行，不能把跳过计作通过。
