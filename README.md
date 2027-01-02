<p align="center">
  <img src="./assets/readme/hero-zh.svg" width="100%" alt="owl-rail — 面向 Antigravity、Claude Code 和 Codex CLI 的工程工作流，通过 PLAN.md、TEST.md 与 BOARD.md 连接需求规划、反例验收、按卡执行与熔断保护">
</p>

<p align="center">
  <a href="https://github.com/owl-owo/owl-rail/releases/latest"><img src="https://img.shields.io/github/v/release/owl-owo/owl-rail?style=flat-square&color=34C77B&labelColor=171C24&label=%E6%9C%80%E6%96%B0%E5%8F%91%E5%B8%83" alt="最新发布"></a>
  &nbsp;·&nbsp;
  <a href="README.en.md">English</a>
  &nbsp;·&nbsp;
  <a href="#工作流">工作流</a>
  &nbsp;·&nbsp;
  <a href="#安装">安装</a>
  &nbsp;·&nbsp;
  <a href="#快速开始">快速开始</a>
  &nbsp;·&nbsp;
  <a href="#六个入口">六个入口</a>
  &nbsp;·&nbsp;
  <a href="doc/README.md">设计文档</a>
</p>

**owl-rail** 为 Antigravity、Claude Code 和 Codex CLI 提供一套可验收的工程工作流：从需求出发制定方案和反例用例，按获批任务卡执行、复验并跨会话续做，最后以证据驱动评审和提交。

三份文件贯穿整次交付：**`kanban/PLAN.md`** 记录方案、边界与人工授权，**`kanban/TEST.md`** 记录验收用例与通过判据，**`kanban/BOARD.md`** 跟踪任务卡范围、依赖和状态。方案确认后落盘，实际开发严格按用户授权推进。详见[工作流与交接](doc/workflow.md)。

## 工作流

<p align="center">
  <img src="./assets/readme/workflow-zh.svg" width="100%" alt="owl-rail 双轨闭环：上轨由 rail-plan、rail-run、rail-review、rail-commit 负责 AI 决策，下轨由交接与批次校验、3/8 失败熔断与定点修复、语言包检查与工具护栏提供零依赖脚本兜底">
</p>

- **先对齐，再动手**：`rail-plan` 在一次评审中同时确认方案、反例用例与任务分工，避免做到一半才发现预期偏差。
- **限范围、可续做、会熔断**：三份交接文件让新会话可以直接核对现场并安全续做；同一错误连续 3 次或单卡累计失败 8 次自动切入 `Blocked`，防止盲目重试。
- **主 Agent 统一验收**：任务卡默认由主 Agent（或宿主原生子 Agent）执行并逐项对照用例验收；可选的 [owl-delegate](https://github.com/owl-owo/owl-delegate) 仅用于高风险评审时的跨模型二审。

## 安装

从当前源码安装本分支的工作流：

```sh
git clone https://github.com/owl-owo/owl-rail.git
cd owl-rail
bash scripts/tools/install.sh
export PATH="$HOME/.local/bin:$PATH"
```

如需安装[最新正式版](https://github.com/owl-owo/owl-rail/releases/latest)，先按发布标签克隆仓库（安装[历史版本](https://github.com/owl-owo/owl-rail/releases)时将 `tag` 改为完整标签名，并按该版本的 README 安装）：

```sh
url=$(curl -fsSL -o /dev/null -w '%{url_effective}' https://github.com/owl-owo/owl-rail/releases/latest)
tag=${url##*/}
git clone --branch "$tag" --depth 1 https://github.com/owl-owo/owl-rail.git
```

<details>
<summary>单宿主安装、升级与卸载选项</summary>

- **只接入单个宿主**：在安装命令后加 `--target antigravity`、`--target claude-code` 或 `--target codex`（默认接入全部三个宿主）。
- **保留源码目录与升级**：命令与 Skill 通过软链接指向源码目录，请勿删除该目录；更新源码后重新运行 `bash scripts/tools/install.sh` 并开启新会话。
- **卸载**：在源码目录运行 `bash scripts/tools/install.sh --uninstall`。若仍有旧品牌安装，请先用对应旧版本卸载。更多细节见[安装手册](scripts/README.md)。

</details>

## 快速开始

在业务项目根目录初始化一次（保留已有规则与配置，优先按项目配置自动识别语言）：

```sh
rail init
```

然后在宿主中直接用自然语言描述任务：

- **规划需求**：「为这个功能制定计划和验收用例。」— 经 `rail-plan`（支持独立调用或原生 Plan 模式）澄清与评审，获准后保存三份交接文件；获准开发后再由 `rail-run` 按卡执行或跨会话安全恢复。
- **定点修 Bug**：「修复报表日期，只允许改报表模块。」— 复现问题、在限定范围内定位根因并验证回归。
- **代码评审**：「评审当前改动，核对需求和测试覆盖。」— 只读收集本地检查、差异与风险清单，先出证据再给结论。

如项目语言未被自动识别，可按 [rail-init 接入说明](skills/init/SKILL.md) 手动补齐。

## 六个入口

| 入口 | 可以做什么 |
| :--- | :--- |
| [rail-plan](skills/plan/SKILL.md) | 澄清需求、挑刺现有草案、设计反例用例，并在获准后保存交接文件。 |
| [rail-run](skills/run/SKILL.md) | 按获批计划执行任务卡、跨会话安全恢复并交付里程碑。 |
| [rail-init](skills/init/SKILL.md) | 为业务项目接入 Rail，保留已有规则和检查入口。 |
| [rail-fix-bug](skills/fix-bug/SKILL.md) | 复现缺陷、定位根因并在授权范围内验证修复。 |
| [rail-review](skills/review/SKILL.md) | 只读收集本地检查与差异材料，对照需求和风险清单做证据评审。 |
| [rail-commit](skills/commit/SKILL.md) | 按授权逐笔核对暂存区与验证记录，创建原子 Git 提交。 |

运行时脚本仅依赖 Python 3 标准库（零第三方依赖），构建与测试工具由业务项目自行提供；内置 C++、Python 和 TypeScript [语言包](language-packs/README.md)。

## 了解更多

[设计与理念](doc/README.md) · [工作流与交接](doc/workflow.md) · [计划与交付文件](doc/plan.md) · [脚本手册](scripts/README.md) · [测试规范](tests/AGENTS.md) · [沙盒评测](evals/README.md)
