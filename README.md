[English](README.en.md)

![owl-rail：从需求到交付，用计划、用例和看板组织工作](assets/readme/hero-zh.svg)

# owl-rail

[![最新发布](https://img.shields.io/github/v/release/owl-owo/owl-rail)](https://github.com/owl-owo/owl-rail/releases/latest)

为 Antigravity、Claude Code 和 Codex CLI 提供一套工程工作流：从需求出发制定计划和验收用例，按任务卡执行，再评审和交付。主 Agent 可以独立完成工作，也可以在宿主支持时使用原生子 Agent 或另行安装的 [owl-delegate](https://github.com/owl-owo/owl-delegate)。

三份文件贯穿工作：**PLAN.md** 记录方案，**TEST.md** 记录验收用例，**BOARD.md** 跟踪任务和状态。方案经确认后保存，实际开发按用户授权进行。详见[工作流与交接](doc/workflow.md)。

## 安装

从当前源码安装本分支的工作流：

```sh
git clone https://github.com/owl-owo/owl-rail.git
cd owl-rail
bash scripts/tools/install.sh
export PATH="$HOME/.local/bin:$PATH"
```

安装器默认接入三个宿主；只安装一个时，可在安装命令后加 `--target codex`、`--target claude-code` 或 `--target antigravity`。请保留源码目录，命令与 Skill 通过软链接访问它。同品牌升级后重新运行安装器，并开启新会话。仍有旧品牌安装时，请先用对应版本卸载。当前安装器不会清理旧品牌的链接和规则。

安装[最新正式版](https://github.com/owl-owo/owl-rail/releases/latest)时，使用下面的命令克隆发布标签。要安装[历史版本](https://github.com/owl-owo/owl-rail/releases)，把 `tag` 设为对应的完整标签名。请按该版本的 README 安装，旧版本的脚本路径可能不同。

```sh
url=$(curl -fsSL -o /dev/null -w '%{url_effective}' https://github.com/owl-owo/owl-rail/releases/latest)
tag=${url##*/}
git clone --branch "$tag" --depth 1 https://github.com/owl-owo/owl-rail.git
```

卸载时，在源码目录运行 `bash scripts/tools/install.sh --uninstall`。更多说明见[安装手册](scripts/README.md)。

## 开始使用

在业务项目根目录初始化：

```sh
rail init
```

然后在宿主中描述任务，例如：

- 「为这个功能制定计划和验收用例。」
- 「修复报表日期，只允许改报表模块。」
- 「评审当前改动，核对需求和测试覆盖。」

规划需求可使用 `rail-plan`（也可在原生 Plan 中直接调用）；确认后可保存三份交接文件，获准开发后再由 `rail-run` 按卡执行。接续任务时先检查已有状态和结果。初始化会保留已有项目文件，优先按配置自动识别语言，未命中时检查源码；识别不完整时，可按[接入说明](skills/init/SKILL.md)选择语言包。任务失败计数保存在项目的 `kanban/errors.json`，旧路径不会被读取或迁移。

## 七个入口

| 入口 | 可以做什么 |
| --- | --- |
| [rail-plan](skills/plan/SKILL.md) | 澄清需求、挑刺现有草案、设计验收用例并在获准后保存交接文件。 |
| [rail-run](skills/run/SKILL.md) | 按获批计划执行任务卡、跨会话安全恢复并交付里程碑。 |
| [rail-init](skills/init/SKILL.md) | 为项目接入 Rail，保留已有规则和检查。 |
| [rail-fix-bug](skills/fix-bug/SKILL.md) | 复现问题、定位根因并验证修复。 |
| [rail-review](skills/review/SKILL.md) | 收集本地检查和改动材料，辅助评审。 |
| [rail-commit](skills/commit/SKILL.md) | 按授权检查暂存区并创建原子提交。 |
| [rail-prune](skills/prune/SKILL.md) | 体检规则和 Skill，评估哪些内容值得保留。 |

运行时 Python 脚本使用标准库；业务项目仍需提供各自的构建和测试工具。Rail 提供 C++、Python 和 TypeScript [语言包](language-packs/README.md)。

## 了解更多

[设计与文档](doc/README.md) · [计划与交付文件](doc/plan.md) · [工作流验收场景](tests/README.md) · [脚本手册](scripts/README.md)
