# scripts/ 人工阅读手册

## 从三个目录找到脚本

想跟着一张任务卡读源码，先看 **[workflow/](workflow/)**。方案保存后用 `check_plan.py` 核对三份文档，开工前用 `check_tasks.py` 判断这批卡能否执行。两者共用 `read_board.py`，真实失败交给 `failure_limit.py` 记账。

下面的路径可以直接打开源码。每个文件开头都有中文说明，介绍调用方、流程位置、读写范围和职责边界。需要按时间顺序阅读时，直接看[完整工作流](#flow)。

### tools/ · 基础工具与插件交付

| 脚本 | 作用 |
| --- | --- |
| [install.sh](tools/install.sh) | 把 Rail 的 Skill、规则和命令安装到宿主，或从宿主卸载。 |
| [cli.py](tools/cli.py) | `rail` 命令的总入口：帮项目接入 Rail、格式化、运行检查和准备评审材料。 |
| [release.py](tools/release.py) | 核对发布提交、版本和来源，保护标签与 Release 的创建。 |

### workflow/ · 任务工作流

| 脚本 | 作用 |
| --- | --- |
| [check_plan.py](workflow/check_plan.py) | 核对三份交接文件的版本、用例引用和任务依赖。 |
| [read_board.py](workflow/read_board.py) | 只读解析看板列和任务卡，供交接与批次检查复用。 |
| [check_tasks.py](workflow/check_tasks.py) | 开始任务卡之前，看看依赖是否完成、同时进行的任务是否有目录冲突。 |
| [failure_limit.py](workflow/failure_limit.py) | 记录任务失败；同一个错误反复出现或失败次数过多时，提醒停下来处理。 |

### checks/ · 安全护栏与插件验收

| 脚本 | 作用 |
| --- | --- |
| [check_tool.py](checks/check_tool.py) | 宿主调用工具之前检查操作，遇到受保护的修改时提示或拦截。 |
| [check_test_edits.py](checks/check_test_edits.py) | 检查 Rail 自己的已有测试是否出现指定的断言删除或跳过。 |
| [check_plugin.py](checks/check_plugin.py) | 检查 Rail 插件的清单、Skill、规则和钩子等是否符合结构要求。 |
| [check_all.sh](checks/check_all.sh) | 一次运行 Rail 自己的代码检查、插件结构检查和测试，用于验收 Rail 仓库。 |

<a id="flow"></a>

## 完整工作流：什么时候会调用这些脚本

先区分两条路径：**业务项目工作流**帮助用户在自己的项目中完成任务；**Rail 自身的验收与发布**用于维护本插件。下图是触发关系，并非每次任务都会自动执行所有步骤。

```mermaid
flowchart TD
    U["安装或升级 Rail"] --> I["install.sh：连接宿主和 CLI"]
    I --> P["业务项目：提出需求并规划"]
    P -->|"需要初始化项目"| CLI["bin/rail → cli.py"]
    P -->|"获准保存"| H["check_plan.py：检查三份交接文件"]
    H -->|"开发已获准"| R["check_tasks.py：检查任务卡与批次"]
    R --> E["主 Agent 按授权执行"]
    E -->|"需要项目检查或评审"| CLI
    CLI --> LP["语言包：格式、检查与测试"]
    E -->|"真实失败"| CB["failure_limit.py：按卡记账"]
    CB -->|"未熔断且获准修复"| E
    CB -->|"熔断"| STOP["Blocked：停机并交人处理"]
    E --> D["主 Agent 验收并交付"]
    H -.-> B["read_board.py：共享的看板解析"]
    R -.-> B
    CB -.->|"需处理看板时"| B
    E -.->|"宿主已配置且事件匹配"| PRE["check_tool.py：工具调用前检查"]
```

图中实线表示可能的工作步骤，虚线表示按条件调用或代码复用。`read_board.py` 不是后台服务；它作为 Python 模块被其他脚本导入。`check_tool.py` 只在支持并配置了相应钩子的宿主收到匹配事件时执行，并非每个宿主的每次操作都会经过它。

### 业务项目：从准备到交付

| 时机 | 谁触发 | 脚本与结果 |
| --- | --- | --- |
| 首次安装、升级或卸载 | 用户运行安装命令 | [install.sh](#install) 连接或清理选定宿主中的规则、Skill、钩子与 CLI。它操作的是宿主安装位置，不是业务项目的任务看板。 |
| 项目需要接入 Rail | 用户或主 Agent 在业务项目运行 `rail init` | [bin/rail](../bin/rail) 调用 [cli.py](#cli)，按检测到的语言补充缺失的接入文件。已有项目文件和检查入口需核对并保留。 |
| 用户提出需求 | 主 Agent 读取 `rail-run` 的规划说明 | 主 Agent 调查、设计方案和验收用例；此时不因进入 Plan 就自动运行脚本或开始开发。 |
| 用户允许保存方案 | 主 Agent 保存并回读 PLAN、TEST、BOARD | 调用 [check_plan.py](workflow/check_plan.py) 核对版本、标准、用例与卡片关联。它通过 [read_board.py](workflow/read_board.py) 解析看板；检查通过不代表获得开发授权。只授权保存时在此停止。 |
| 获准开发，准备新卡或恢复在途卡 | 主 Agent 指定完整批次或恢复卡号 | [check_tasks.py](#route) 检查状态、依赖、范围冲突和失败状态；有三份交接文件时还会复查交接。新卡与恢复卡的检查方式不同。脚本通过后，主 Agent 仍需核对共享资源、权限和已有派发结果。 |
| 执行过程中调用受保护工具 | 宿主发出匹配的 PreToolUse 事件 | 如果宿主已安装并启用对应钩子，[check_tool.py](#hook) 读取请求，返回允许、询问或拒绝决定；是否执行由宿主处理。Codex 的当前安装路径不注册此钩子。 |
| 用户或项目要求格式检查、项目检查或评审 | 用户或主 Agent 运行相应 `rail` 命令 | [cli.py](#cli) 选择语言包并调用其执行器。`rail check` 和 `rail review` 先处理目标项目的测试差异检查；`review` 再收集评审材料，语义判断仍由主 Agent 完成。 |
| 某张卡发生真实失败 | 主 Agent，或传入卡号的项目门禁 | [failure_limit.py](#breaker) 按原卡和事件编号记录失败；达到阈值时尝试将原卡移入 Blocked。门禁已经记过的同一次失败不重复记账。预期红灯不作为真实失败计数。 |
| 修复、复验和交付 | 主 Agent | 对照原用例与目标版本验证结果。只有原卡验收完成且符合重置条件，才由主 Agent 或最终门禁调用 `failure_limit.py` 重置非熔断计数；然后汇总已验证、未验证和阻塞事项。 |

`check_plan.py`、`check_tasks.py` 和 `failure_limit.py` 会复用 `read_board.py` 的解析能力。其中前两者主要做只读检查；熔断器会写入失败状态，并可能更新看板。脚本检查不了所有业务约束，也不会替主 Agent 授权、认领、派发或做语义验收。

### Rail 自身：验收和发布

当维护的是 **owl-rail 仓库本身**，或 CI 验证该仓库时，使用另一条路径：

```mermaid
flowchart LR
    A["维护者或 CI"] --> G["check_all.sh"]
    G --> L["Ruff / mypy"]
    L --> V["check_plugin.py"]
    V --> T["check_test_edits.py"]
    T --> P["pytest"]
    P -->|"main 发布工作流检查通过"| RG["release.py"]
    RG -->|"候选模式"| C["更新发布 PR 并验证候选"]
    RG -->|"符合正式发布条件"| PUB["核对后创建标签与 Release"]
```

[check_all.sh](#gate) 按顺序运行六项门禁：Ruff 检查、格式检查、mypy、[check_plugin.py](#validator)、[check_test_edits.py](#guard) 和 pytest。前一项失败会停止后续步骤。`check_plugin.py` 检查插件结构，也会实际调用钩子命令做自检；`check_test_edits.py` 检查 **Rail 仓库**的测试变更，业务项目的检查由 `cli.py` 中的 `guard_tests` 函数调用语言包完成。

GitHub Actions 的[发布工作流](../.github/workflows/release.yml)先运行 CI；检查通过后调用 [release.py](tools/release.py)，由它核对当前提交及发布条件，再决定处理候选还是正式发布。候选发布 PR 仍需单独验证和人工合并；并非每次运行门禁都会发布，也不是每个业务项目都应执行 Rail 自身的发布脚本。Release Please 根据[发布规则](../.github/release-please-config.json)更新[版本清单](../.github/.release-please-manifest.json)，发布脚本读取同一路径。具体操作和恢复见[发布指南](../doc/release.md)。

### 两种不同的检查

**`check_all.sh` 检查 Rail 自己。** 它既检查插件的 Skill、清单等结构，也检查这个仓库里的代码和测试。之所以有 Python 检查，是因为 Rail 自身的脚本、语言包执行器和测试使用 Python。它会切换到 Rail 仓库目录运行，即使从别的项目调用也是如此。

**`rail check` 检查目标项目。** 它通过 `cli.py` 找到适用的 `language-packs/`，再由语言包的 `runner.py` 运行该项目需要的工具。例如，TypeScript 语言包的执行器本身是 Python 脚本，但它负责调用 TypeScript 项目的检查工具；这不意味着目标项目变成了 Python 项目。`check_all.sh` 中对这些 Python 脚本的代码检查，与 `rail check` 使用它们检查目标项目，是两件事。

这里收录 scripts/ 的 11 个脚本，以及调用链上的 CLI 启动器、3 个语言 runner 和 2 个复盘脚本。语言识别优先收集所有配置命中项，没有配置命中时才按源码识别。每一节都可以从脚本名追到触发它的 Skill、输入、写入位置、停止条件和适用的[工作流场景](../tests/README.md)。想先看设计背景，请读[工作流设计](../doc/workflow.md)。

## 按问题定位入口

| 你手里的线索 | 应先打开 | 谁调用它 | 最主要的影响 |
| --- | --- | --- | --- |
| 宿主找不到 Skill、安装链接异常 | [install.sh](#install) | 人执行安装或升级 | 写入宿主配置、软链接 |
| `rail init / format / check / review` | [cli.py](#cli) | [bin/rail](../bin/rail)，常见于 rail-init 和 rail-review | 选择语言包，生成项目文件、运行工具或输出评审包 |
| 交接版本、用例或依赖不一致 | [check_plan.py](#route) | rail-run 保存或开工前 | 只读核对三份交接文件 |
| `unmet dependency`、`scope conflict` | [check_tasks.py](#route) | rail-run 派发前 | 只读看板、路径和熔断状态 |
| 连续重试、状态没恢复 | [failure_limit.py](#breaker) | rail-run 主执行者或带卡号的门禁 | 写本地计数，熔断时尝试移动卡片 |
| 编辑前弹出确认或被拒绝 | [check_tool.py](#hook) | 宿主 PreToolUse 事件 | 读取请求，向宿主返回 JSON 决策 |
| 第五关出现 `GUARD-BLOCKED` | [check_test_edits.py](#guard) | 插件自身门禁 | 读取插件 `tests/` 的两层 Git 差异 |
| 第四关出现 `PLUGIN-INVALID` | [check_plugin.py](#validator) | 插件自身门禁 | 读取清单、规则和资源，实际调用钩子命令 |
| `[1/6]` 到 `[6/6]`、CI 失败 | [check_all.sh](#gate) | 插件开发者、CI，或在本仓库使用 rail-run / rail-commit | 执行插件验收，指定卡号时管理该卡计数 |

还可以直接查[语言包执行顺序](#packs)、[体检与消融](#prune)、[排障速查](#troubleshooting)。工作流入口为 `rail-run`，独立工具带 `rail-` 前缀。没有 `rail-run.py` 或 `rail-commit.py`，这两个流程由宿主读说明后组合命令。

## 先确认命令在哪个目录工作

下面约定 `RAIL_ROOT` 是插件源码所在目录，`PROJECT` 是希望检查的业务项目目录。它们只是示例中的 Shell 变量。以下代码从插件根目录执行，默认以随附的 TypeScript 示例为目标。使用自己的项目时替换第二行。

```bash
RAIL_ROOT="$(pwd -P)"
PROJECT="$RAIL_ROOT/tests/env/demo_project/typescript"
bash "$RAIL_ROOT/bin/rail" --help
```

| 调用 | 目标如何确定 |
| --- | --- |
| `bash "$RAIL_ROOT/bin/rail" --cwd "$PROJECT" check` | 启动器沿软链定位插件的 Python 脚本，`--cwd` 确定检查根目录，省略时用调用者当前目录 |
| `python3 "$RAIL_ROOT/scripts/workflow/check_tasks.py" --project-dir "$PROJECT"` | 在目标目录下寻找 `kanban/BOARD.md`，可用 `--board` 指定其他文件 |
| `failure_limit.py record / reset` | 默认相对于**进程当前目录**读写。建议用子 Shell 先进入目标项目，也可显式指定文件 |
| `bash "$RAIL_ROOT/scripts/checks/check_all.sh"` | 脚本主动进入它所属的插件仓库。即使从业务目录发起，检查的也是插件 |
| `check_test_edits.py` 和 `check_plugin.py` | 从脚本文件的真实路径反推插件根目录 |
| `install.sh` | 从源码位置推断插件根目录，按 `HOME` 选择安装目的地 |

脚本用 Python 标准库调用 Git、编译器、测试框架等外部程序。建议沿用仓库的 Python 3.12 开发环境。`bin/rail` 直接执行 PATH 上的 `python3`，与 `uv run` 选择的解释器可能不同。跑检查前应信任项目的构建脚本、测试和钩子。即使 `rail check` 不主动改业务源码，这些外部命令也可能写缓存、构建目录或访问服务。

<a id="install"></a>
## 1. install.sh 如何连接三种宿主

[源码](tools/install.sh) · [安装测试](../tests/cases/test_m1_entry.py) · [两种清单](../plugin.json)与[Claude Code 清单](../.claude-plugin/plugin.json)

`rail-init` 负责业务项目。要让宿主先发现这六个 Skill，安装器完成的是另一次、作用于用户目录的操作。

```bash
bash scripts/tools/install.sh --help
# 以下命令会改动用户目录，选择需要的操作执行
bash scripts/tools/install.sh --target codex
bash scripts/tools/install.sh --target codex --uninstall
```

1. `resolve_repo_dir` 优先从 `scripts/tools/` 向上两级查找仓库根目录的 `plugin.json`。如果没有对应的本地源码位置，使用 `RAIL_HOME`，默认 `~/.owl-rail`。安装时已有 Git 检出走 `pull --ff-only`，目录不存在时从 `RAIL_REPO_URL` 或默认仓库浅克隆。卸载不拉取。
2. `--target` 可取 `antigravity`、`claude-code`、`codex`、`all`，默认 `all`。按下表顺序处理选中的目标。
3. `install_rail_cli` 始终处理共享的 `~/.local/bin/rail`。若检测到 `routing.yml`，仅提示用户在宿主中设置模型和成本偏好，保留文件且不解析其内容。
4. 正常完成返回 0。参数、链接占用、配置损坏或系统命令失败会中止。前面已经完成的操作不会自动回滚，排障时按表检查实际状态。

| 目标 | 安装或升级时 | 卸载时 |
| --- | --- | --- |
| Antigravity | `~/.gemini/config/plugins/owl-rail` 链到插件根目录，随包提供 [hooks.json](../hooks.json) | 移除指向该源码路径的插件链接 |
| Claude Code | `~/.claude/rules/owl-rail.md` 链到 [rules/AGENTS.md](../rules/AGENTS.md)，`~/.claude/skills/` 链到 rail-run 和五个独立工具。在 `~/.claude/settings.json` 中注册 PreToolUse 钩子 | 仅移除本安装路径的规则链接、Skill 链接和匹配的单命令钩子，保留个人规则 |
| Codex | `~/.codex/skills/` 链到 rail-run 和五个独立工具。将 [rules/AGENTS.md](../rules/AGENTS.md) 内容复制到 `~/.codex/AGENTS.md` 的起止标记之间 | 移除匹配链接及标记区块。此路径没有安装 PreToolUse |
| 共享 CLI | `~/.local/bin/rail` 链到 [bin/rail](../bin/rail) | **单端卸载也会尝试移除共享 CLI 链接**。若其他端还要使用，从同一源码路径为保留端重新运行安装器 |

安装和卸载只管理当前品牌。旧品牌的插件链接、规则和标记块不再自动迁移，仍有旧安装时先用对应版本卸载。

安装前会逐个检查六个 Skill 入口文件和选中宿主的 Skill 同名链接。发现外部链接就停止，保留用户原链接。升级或卸载时仅清理指向本安装目录的旧入口链接，其他来源的同名链接保留。升级后在新会话核实规则、入口和实际调用。

**维护时注意**　`link_dir` 和 `unlink_dir` 比较的是 `readlink` 返回的目标字符串。其他来源的链接不会被接管，真实文件也不会被覆盖为链接。`sync_skills` 会清理指向本安装路径的语言专项 Skill 链接。移动源码目录前需考虑现有链接和钩子里的绝对路径。`settings.json.bak` 是单份备份，多次操作可能更新它。安装器不负责删除项目里已经生成的 Makefile 和规则链接。

<a id="claude-rules"></a>
### Claude Code 的规则如何安装、核验和卸载

[Claude Code 用户级规则](https://code.claude.com/docs/en/memory)适用于这台机器上使用该配置的各个项目。Rail 使用默认目录 `~/.claude/`。如果你自定义了 `CLAUDE_CONFIG_DIR`，请核对实际配置目录，当前安装器只写默认位置。

1. 在插件仓库根目录运行 `bash scripts/tools/install.sh --target claude-code`。安装器会同步规则链接、六个 Skill 和钩子。升级时会将同一源码目录下的旧单命令钩子迁移到 `scripts/checks/check_tool.py`，保留其他来源的钩子。
2. 用 `readlink ~/.claude/rules/owl-rail.md` 核对目标。它应指向当前检出目录中的 `rules/AGENTS.md`。这份规则没有路径限制，适用于整个会话。以后在同一路径更新源文件，启动新会话即可读取，无须再复制到 `CLAUDE.md`。
3. 在另一个项目启动 Claude Code，运行 `/context all`，查看 Memory files 中是否有 Rail 的规则。宿主可能显示解析后的源路径。排查时也可查看 [InstructionsLoaded 事件](https://code.claude.com/docs/en/hooks#instructionsloaded)，预期 `memory_type` 为 `User`、`load_reason` 为 `session_start`。Skill 出现在列表里只能证明 Skill 已被发现。
4. 从同一检出目录运行 `bash scripts/tools/install.sh --target claude-code --uninstall` 卸载。即使规则源已丢失，只要链接仍指向本安装路径，安装器也会清理它。个人 `CLAUDE.md` 和其他规则会保留。请留意上表中的共享 CLI 行为。

安装器先检查规则源和目标链接。源文件缺失或为空、目标被普通文件或其他来源的软链接占用时，Claude Code 安装步骤会终止并报告路径。先确认文件归属、处理冲突，再重试。若已存在唯一且正确的 Rail 钩子，重装会保留钩子顺序、设置文件及其备份。需要改写现有设置时，先将原内容备份到 `settings.json.bak`。

<a id="cli"></a>
## 2. cli.py 如何把一条命令分给语言包

[源码](tools/cli.py) · [初始化与交付测试](../tests/cases/test_m4_delivery.py) · [独立评审测试](../tests/cases/test_m1_entry.py)

对应 [rail-init](../skills/init/SKILL.md) 和 [rail-review](../skills/review/SKILL.md)。[rail-run](../skills/run/references/run.md) 与 [rail-commit](../skills/commit/SKILL.md) 根据项目验收要求使用这些结果。CLI 不读取卡片、选择模型、决定提交或自动记录失败。

```mermaid
flowchart TD
    A["bin/rail"] --> B["main · 解析项目目录和子命令"]
    B --> C["discover_language_packs · 导入安装目录下的 runner"]
    C --> D["resolve_target_packs · 自动检测或显式选择"]
    D --> E["init · 只补缺失的接入文件"]
    D --> F["format · run_format"]
    D --> G["check / review · cmd_check"]
    G --> H["guard_tests · 比较两层 Git 差异"]
    H --> I["依次调用选中包的 run_check"]
    I -->|check 通过| J["报告必查项及未执行项"]
    I -->|review 通过检查| K["collect_changes · 选择评审范围"]
    K -->|范围内有改动| L["relevant_packs · 挑选风险清单"]
    L --> M["build_review_bundle · 输出给宿主"]
    K -->|无改动| N["No changes in selected scope"]
```

### 2.1 参数和发现过程

```bash
bash "$RAIL_ROOT/bin/rail" --cwd "$PROJECT" init --lang ts
bash "$RAIL_ROOT/bin/rail" --cwd "$PROJECT" format
bash "$RAIL_ROOT/bin/rail" --cwd "$PROJECT" check
bash "$RAIL_ROOT/bin/rail" --cwd "$PROJECT" review --staged
```

上面是四种用法。第一条会初始化目标目录，后两条会运行项目工具。只想了解参数时，给子命令加 `--help`。全局参数 `--cwd` 放在子命令之前，`--lang`、`--write` 或 `--staged` 放在支持它们的子命令之后。

- `discover_language_packs` 依次加载插件根目录的 `language-packs/*/runner.py`，校验标识与目录名一致且没有重复。目标仓库不能靠放入同名文件替换这些 runner。
- `resolve_target_packs` 默认按标识排序调用 `detect`。显式指定 `--lang py,ts` 时按给定顺序去重，支持 `python`、`typescript` 和 `c++` 别名。指定语言会限制检查和测试保护的覆盖面，混合项目不要为追求速度漏掉相关语言。
- 四个子命令在没有适用包时都会失败。使用 `--ai` 或 `--model` 时，参数解析器会给出用法提示并返回 2。需要独立评审时由宿主按用户指定调用其他 Skill。

### 2.2 init 和 format 分别会写什么

`cmd_init` 仅在目标不存在且没有同名软链接时写入 `AGENTS.md`、`kanban/BOARD.md`、`Makefile`。尚无 `kanban/PLAN.md` 和 `kanban/TEST.md` 属于正常状态，获准保存后由主 Agent 写入。单语言复制包里的模板，多语言生成共用的 `check`、`review` 和 `format` 目标。已有 Makefile 保持原样，不能假设已有 `make check` 会委托 Rail。

`sync_ide_rules` 逐包检查 `IDE_RULE_FILES`。普通文件和其他来源的链接保留。缺失时创建链接，已有本插件当前路径或对应旧资源路径的链接可刷新。只有项目根目录的 `.git` 是目录时，才会重写 `.git/info/exclude` 中的管理区块，内容包括本次挂载的规则和 `.rail-unlock`。嵌套项目和 `.git` 为文件的 worktree 需要用 `git status --short` 核对这些链接是否会进入提交。

`cmd_format` 默认检查格式，`rail format --write` 原地改写。**随附模板的 `make format` 会传入 `--write`**。如果前一个语言包已经写入而后一个失败，先核对工作树，不能假设之前的写入已撤销。

### 2.3 check 检查了哪些文件

`cmd_check` 先调用本文件内的 `guard_tests` 函数，然后依次执行选中包的 `run_check`。第一个非零结果会中断后续步骤。不要把未运行的后续语言报告为通过。

1. 在目标目录及父目录寻找 `.git`。非 Git 项目会标明未执行差异检查，仍可继续语言检查。人工解锁时同样会提示跳过。
2. 从目标目录执行限定在 `.` 的 `git diff --relative`，分别采集未暂存和已暂存两组差异。关闭重命名折叠、外部差异工具和文本转换，使用零行上下文。
3. 将每一层交给所有选中包的 `check_test_diff`。违规或 Git 读取出错时停止。未跟踪文件没有进入这两层 diff，新增测试的真实性仍需审阅。
4. 调用[语言包实际工具](#packs)。格式、测试和静态分析通常基于项目当前文件，具体覆盖范围由各工具配置决定。

### 2.4 review 的两次范围选择

第一次选择决定哪些语言包会运行检查。第二次选择发生在检查通过之后，只决定给宿主看哪些专项风险清单。下面假设项目已识别出 Python 和 TypeScript。

| 工作树状态 | 默认 `rail review` 的材料 | `rail review --staged` 的材料 |
| --- | --- | --- |
| `api.py` 已暂存，`view.ts` 未暂存 | 两段差异，Python 和 TS 两份清单 | 只有 `api.py` 和 Python 清单 |
| `api.py` 暂存后又在工作树改回原样 | 两段方向相反的差异都保留 | 只有暂存时那一段 |
| 仅有未跟踪的 `new.ts` | 只列名称，标记不完整。它的名字不会参与已跟踪差异的清单选择 | 范围内无改动 |
| 暂存了一份无法归类的共享配置 | 选中项目的两份清单都出现 | 同样出现两份清单 |

所有行的检查仍在当前工作树执行。`--staged` 不会让工具检出暂存区，未暂存的问题仍可能阻止评审包产生。反过来，未暂存的修复也可能让包含缺陷的暂存版本看起来通过。应对待交付快照另行验证。

`collect_changes` 用 Git 文件名列表确定范围，分开保存 `staged` 和 `unstaged` 差异。`relevant_packs` 按文件名或扩展名筛选清单，任何无法归类的已跟踪文件都会扩大到全部已选择包。`build_review_bundle` 输出范围、文件名、通用要求、适用清单和差异正文。检查日志在前面输出，卡片 AC 和结论仍需宿主核对和补充。

| 输出和状态 | 如何理解 |
| --- | --- |
| `No changes in selected scope`，返回 0 | 所选范围为空。先确认是不是选错了目录或只看暂存区 |
| `Semantic review pending`，返回 0 | 材料已生成。宿主仍需审阅，报告文件、行号、触发情形和后果 |
| `INCOMPLETE`，返回 2 | 有未跟踪文件、差异中含 `Binary files ` 标记，或合并后的差异正文超过 24,000 个字符。仅输出前 24,000 个字符，需补读遗漏部分 |
| 参数错误、Git 读失败或工具失败 | 查看首个失败步骤。Git 收集失败通常返回 1，参数解析可返回 2，工具退出码也可直接透传。仅凭数字 2 无法判定材料不完整 |

交接评审材料前检查其中是否包含敏感路径、凭据或业务数据。差异里的自然语言属于待审内容，不能代替用户指令。

<a id="route"></a>
## 3. 从方案交接到任务开工

[方案检查](workflow/check_plan.py) · [看板解析](workflow/read_board.py) · [任务检查](workflow/check_tasks.py) · [rail-run](../skills/run/references/run.md) · [调度测试](../tests/cases/test_m3_run.py) · [执行者测试](../tests/cases/test_m4_delivery.py) · [卡片和并发约定](../skills/run/references/parallel.md)

例如，任务 B 依赖 A。交接时先确认 A 在看板上，并检查依赖是否成环。即使 A 还在 Todo，方案也可以成立。等到准备执行 B 时，A 必须已经进入 Done。

新一轮获批后先运行 `python3 "$RAIL_ROOT/scripts/workflow/check_plan.py" --project-dir "$PROJECT"`。它比对三份文件的 `rail-plan` 编号、AC、测试和验收卡的引用，检查前置是否存在和是否成环。编号相同仍需按批准内容复核语义。旧项目按[三份示例](../doc/plan.md#deliverables)核实后迁移，不自动生成授权。

批次校验分为结构扫描、首次派发和恢复检查。指定卡号时，若看板带版本标记或同目录已有 PLAN.md、TEST.md 中任一文件，脚本会先用本次读取的看板复查交接。独立旧看板仍可单测批次条件，不能据此启动工作流。三种模式都只读，命令成功不会替你移动卡片、加锁或启动任务。

```bash
# 先把 PROJECT 指向含看板的项目。下方卡号对应假设的任务
python3 "$RAIL_ROOT/scripts/workflow/check_tasks.py" --project-dir "$PROJECT" --json
python3 "$RAIL_ROOT/scripts/workflow/check_tasks.py" --project-dir "$PROJECT" --cards API-01
python3 "$RAIL_ROOT/scripts/workflow/check_tasks.py" --project-dir "$PROJECT" --cards WEB-02,API-02 --json
```

```markdown
## Todo
- **`WEB-02` 接入新响应字段** `[tier: medium | route: parallel | scope: web/src,web/tests | depends: API-01]`
  - 边界：只改页面和前端用例。
  - AC：在 web 目录运行 npm test，新旧响应均能显示。
- **`API-02` 记录字段缺失次数** `[tier: medium | route: parallel | executor: native | scope: api/metrics | depends: API-01]`
  - 边界：只改统计代码。
  - AC：在项目根运行 pytest tests/test_metrics.py，缺失时只计一次。

## Done
- **`API-01` 确认响应字段和兼容策略**
```

按上面的看板，扫描返回两张活动卡。单独选 `API-01` 失败，因为它已经完成。一起选 `WEB-02,API-02` 通过静态校验。如果第二张卡写了 `scope: web`，会因父子路径冲突而被拒绝。

这里 `WEB-02` 默认由主 Agent 执行，`API-02` 交给宿主原生子 Agent。先传入完整批次，不能先过滤主 Agent 的卡。活动卡省略 `executor` 时默认为 `main`，显式填写只接受 `main`、`native` 或 `owl-delegate`。空值、拼写错误、旧草案值 `subagent` 会报 `invalid executor`，重复声明会报 `duplicate executor`，即使两次值相同也拒绝。

脚本只检查交接结构、字段、计数状态和批次，不检测 Skill、查路由表或派单。通过校验后，宿主按 [rail-run](../skills/run/references/run.md) 和已批准的文件及权限执行。只有外部委派卡会使用 owl-delegate。

**源码阅读顺序**

1. `visible_lines` 屏蔽 HTML 注释并保留行号。`parse_board` 识别 `## Todo`、`## In Progress`、`## Done`、`## Blocked` 下约定格式的卡头。卡号以大写字母开头，后续允许大写字母、数字、下划线和连字符。元数据放在同一行，逗号分隔多路径和多依赖。
2. 识别到的卡号必须全局唯一。活动卡需要有效相对路径，不能是绝对路径、包含 `..` 路径段或冒号。省略 `tier` 按 `medium` 校验，省略 `route` 按 `single`。为方便人工阅读建议都写全。无法匹配卡头的普通文字可能被忽略，所以扫描成功还要核对卡号列表。
3. 未传 `--cards` 时，`validate` 到这一步就返回活动卡列表。显式选卡时，再检查非空、无重复、首次派发只选 Todo，恢复加 `--resume` 只选 In Progress，且直接依赖都在 Done。两种操作均核对本地熔断状态和原卡最后一次失败编号。恢复通过也不能重派，先查收据与现场。
4. 首次派发时一张卡只能走 `single` 或 `research+single`。两到三张必须全是 `parallel`。另有 In Progress 卡时，合并计算数量和冲突，所有并发卡都要满足 parallel 条件。
5. 对批次及其他执行中的卡，检查原路径与解析软链接后的路径。越出项目、路径相同或互为父子都不通过。共享端口、数据库、生成物、协议等由人另查。`scope` 是声明，不会拦截后续越界写入，交付前还要检查实际 diff。

`--json` 返回 `ok`、`mode`、`checked_cards` 和 `error`。扫描的 `mode` 为 `scan`，首次派发为 `dispatch`，接续检查为 `resume`。校验成功返回 0，读取或校验失败返回 1。空的 `checked_cards` 结合 `ok` 判断，既可能是没有活动卡，也可能是解析失败。

<a id="breaker"></a>
## 4. failure_limit.py 如何把失败变成停止信号

[源码](workflow/failure_limit.py) · [执行与恢复](../skills/run/references/run.md) · [熔断与恢复测试](../tests/cases/test_m3_run.py)

`EVENT` 是原始执行编号，如 `job-174`。一轮执行的日志副本必须沿用同一编号，真实重跑使用新编号。编号与指纹冲突时停止核实。主 Agent 在卡下维护单行 `  - 失败记录: job-174` 引用最新一次记录，不复制次数。重置成功后撤掉活动引用，历史日志另存。已知发生失败但没有原始计数时必须暂停。

最重要的约束是**同一卡的一次真实失败只由一个执行者记录一次**。普通 `rail check` 和 `rail review` 不会自动记账。项目门禁如果已调用 `record`，主执行者只核对结果。不要把同一次失败的编译器输出、测试摘要和宿主总结分别记成三次。

```bash
# ID 应为真实活动卡号，LOG 应为绝对路径，包含该次失败的原始输出
(
  cd "$PROJECT" || exit 1
  python3 "$RAIL_ROOT/scripts/workflow/failure_limit.py" record \
    --card "$ID" --event-id "$EVENT" --step "pytest" --log-file "$LOG"
)
```

只有[工作流](../skills/run/references/run.md)负责将失败与原任务关联并调用计数器。[独立修复](../skills/fix-bug/SKILL.md)只返回诊断和验证证据。中间门禁清除继承的 `CARD_ID`，不传 `--card`，避免其他验收未过就清零。

**从日志到状态**

- `record` 支持 `--log-file` 或 `--error`。有日志时优先读日志，默认步骤名为 `gate`。直接传 `--error` 时使用提供的文本。相同问题应保持相同的步骤名和采集方式。
- `extract_error_signature` 优先取最多 5 行 pytest 的 FAILED / ERROR 和最多 3 行 E 断言信息。没有这些标记时取前 5 行有意义的输出。它会规整空白和部分计时、临时路径，无法消除一切随机值。
- `_fingerprint` 将规整后的文本计算 SHA-256，取前 12 个十六进制字符用于归组。指纹说明两段摘要相似，仍需回看原日志确认根因。
- `record_failure` 以卡号为键保存 `attempts`、`last_fp`、`consecutive`、`tripped`。指纹变化会把连续计数设为 1，总数继续上升。相同指纹连续 3 次或累计 8 次失败即熔断。已熔断的卡重复记录只返回阻塞状态。
- `append_blocked_to_board` 把活动卡头和紧随其后的连续缩进行移到 Blocked，附加原因、指纹、UTC 时间和最多 120 字符的摘要。边界与 AC 请紧贴卡头，至少缩进两个空格，中间不留空行。日志里若含敏感信息，先用保留错误特征的脱敏副本，避免摘要随看板进入 Git。

| 输入序列 | 最后一次的连续次数 / 总次数 | 结论 |
| --- | --- | --- |
| A、A、B、A | 1 / 4 | 换错不会清空总次数 |
| A、B、B、B | 3 / 4 | 连续同错熔断 |
| A、B、A、B、A、B、A、B | 1 / 8 | 即使每次都换错也停机 |

**退出码与恢复**　`record` 返回 0 表示失败已记下且未触发阈值，原命令仍然失败。返回 2 可能是熔断、已经阻塞或参数错误，要检查消息和实际文件。没有日志、日志为空或卡号非法时先修正输入。状态保存在项目的 `kanban/errors.json`。旧路径不读取、不迁移，看板默认是 `kanban/BOARD.md`。

看板不存在时不能自动移动卡。看板存在但找不到对应活动卡时可能新增一条只有卡号的记录。两个文件分别原子替换，但没有跨文件事务或并发写锁。熔断先写本地计数，再移原卡。后者失败也须停机并补齐看板。请由主执行者串行记账并检查两处结果，避免重复 ID 和丢失更新。正式工作流只使用统一状态文件，可用 `--project-dir` 指定项目根目录。`record` 另支持 `--board-file` 和 `--no-board`，适合在一次性环境中验证。不要在正式派发时隐藏阻塞。

全部验收通过后，`reset --accepted` 只清除正常计数，拒绝重置已熔断的卡。熔断解除须由人处置，`--human-unblock` 只供人工恢复使用，禁止 Agent 自行调用。若已经 Blocked，应停下交给人处理，恢复时还须单独确认看板列和依赖。以下命令不会把卡移到 Done。

```bash
(
  cd "$PROJECT" || exit 1
  python3 "$RAIL_ROOT/scripts/workflow/failure_limit.py" reset --card "$ID" --accepted
)
```

<a id="hook"></a>
## 5. check_tool.py 为什么有时询问、有时拒绝

[源码](checks/check_tool.py) · [Antigravity 事件配置](../hooks.json) · [Claude Code 注册逻辑](tools/install.sh)

它在宿主准备执行工具时接收一次请求。任何 Skill 都可能经过这层，脚本不需要知道任务卡号。下面的例子只把请求样本送给判断函数，不会实际编辑文件。

```bash
printf '%s\n' '{"tool_name":"Edit","tool_input":{"file_path":"scripts/tools/cli.py"}}' \
  | python3 scripts/checks/check_tool.py
```

预期 JSON 中 `decision` 为 `ask`。正常返回时进程退出 0，允许、拒绝、询问由 JSON 的 `allow`、`deny`、`ask` 表示。宿主负责解释结果和执行确认。

1. `_extract_tool_and_args` 把 Antigravity 的 `toolCall.name/args` 和 Claude Code 的 `tool_name/tool_input` 归一。Shell 调用按命令模式检查危险操作、绕过门禁、自行设置授权等命中项。
2. 文件编辑先检查是否操作人工解锁标记。如果事件提供了 `cwd` 或 `workspacePaths`，会解析路径和软链接，越出工作区返回 `ask`。
3. 工作区内存在人工标记时按该作用域处理文件编辑。严格模式下，`scripts/`、语言包 `runner.py`、钩子和指定护栏配置需要确认。环境中的测试修改授权不解除这一步的确认。
4. 对已识别的测试编辑，检查整文件覆盖以及新文本是否保留原片段作为前缀。它能发现一部分改写，无法证明新增断言有效。

**覆盖边界**　命令匹配、文件编辑事件和 Git 差异是三个观察角度。钩子不执行任意 Shell 的语义分析。宿主未发送事件、输入缺失或 JSON 无法解析时，不能依靠它证明操作安全。当前实现对无效 JSON 返回 `allow`。排查钩子时既要用样本验证脚本，也要确认宿主已注册并实际触发相应事件。

<a id="guard"></a>
## 6. check_test_edits.py 与业务项目测试保护的区别

[源码](checks/check_test_edits.py) · [CLI 内的 guard_tests](tools/cli.py)

| 保护点 | 触发时机 | 看得到什么 |
| --- | --- | --- |
| `check_tool.py` | 工具执行前 | 宿主传来的请求、路径和编辑片段 |
| `scripts/checks/check_test_edits.py` | 插件六项门禁的第五项 | 整个 `tests/` 的暂存、未暂存差异和 CI 指定范围。检查删除的 Python `assert` 与新增跳过标记 |
| `cli.guard_tests` | 业务项目 `check` 与 `review` 之前 | 目标项目下两层 diff，由各选中包的 `check_test_diff` 按语言解释 |

```bash
python3 scripts/checks/check_test_edits.py --self-test
python3 scripts/checks/check_test_edits.py
```

第一条运行内置样本，第二条检查本仓库。发现违规或 Git 读取失败返回 1，通过返回 0。本地经人工授权后，`.rail-unlock` 或 `ALLOW_TEST_MODIFY=1` 只在第五关放行断言删除，仍检查新增跳过标记。业务项目的 `cli.guard_tests` 和工具前钩子各有独立的判断逻辑。

CI 通过 `RAIL_GUARD_BASE` 指定完整基准提交，额外检查它与 `HEAD` 的差异，忽略本地解锁。开发 PR 和合并到 main 的检查可使用[经审核的测试快照](../doc/release.md#migration)。授权绑定整个 `tests/` 的指定快照。普通用例可按授权迁移。[迁移保护用例](../tests/cases/test_migration.py)、[发布用例](../tests/cases/test_release.py)和[离线发布环境](../tests/env/release_api.py)独立检查，CI 始终拦截其中的断言删除。两组都检查新增的跳过标记。文本检查不能判断替代用例是否等价，评审时仍须核对覆盖关系。

<a id="validator"></a>
## 7. check_plugin.py 具体证明了什么

[源码](checks/check_plugin.py) · [入口与安装测试](../tests/cases/test_m1_entry.py)

从插件根目录运行 `python3 scripts/checks/check_plugin.py`。这是门禁第四项。它收集发现的问题，输出 `[PLUGIN-INVALID]` 和定位信息时返回 1，未发现问题返回 0。

| 检查对象 | 实际检查 | 还需要其他证据的事项 |
| --- | --- | --- |
| 两份插件清单 | 文件存在、JSON 可解析、有非空 name | 两端版本一致、实际宿主可发现 |
| 根级 `hooks.json` | 检查结构，并在插件根目录用模拟的 `echo ok` 请求运行配置中的命令，检查退出码 | 宿主是否发出事件以及 allow / ask / deny 是否符合预期 |
| `rules/AGENTS.md` | 不超过 40 行且不超过 24,000 字节 | 规则是否有效、是否重复 |
| `skills/*/SKILL.md` | 简化解析 frontmatter，名称格式、唯一性、精确六个名称、非空描述、匹配的 `./` 相对资源链接 | 完整 YAML 语法、所有跨目录文档链接和 Skill 触发质量 |
| 语言包 | 内置三包及其他发现的包具备非空 `runner.py`、`checklist.md`、`resources/Makefile.tpl` | runner 运行结果、工具缺失时的行为、混合语言场景 |

这里会真实执行来自钩子配置的命令。检查陌生分支前先看配置变化。新增一种语言通常不需要改六个 Skill 的固定集合。若要改变核心 Skill 集合，必须同步安装器、校验器和测试预期。

<a id="gate"></a>
## 8. check_all.sh 如何验收 Rail 自身

[源码](checks/check_all.sh) · [CI 工作流](../.github/workflows/ci.yml) · [开发依赖和检查范围](../pyproject.toml) · [提交交接](../skills/commit/SKILL.md)

在插件根目录准备 Python 3.12、uv、Node 24、npm、C++20 编译器、CMake、CTest、clang-format 和 clang-tidy。首次同步依赖后可反复执行最后一条。

```bash
uv sync --frozen
npm ci --prefix tests/env/demo_project/typescript
bash scripts/checks/check_all.sh
```

| 顺序 | 实际动作 | 失败后先看哪里 |
| --- | --- | --- |
| 1 | `uv run ruff check scripts skills language-packs tests` | 第一条规则编号与文件行号 |
| 2 | `uv run ruff format --check scripts skills language-packs tests` | 待格式化文件。命令本身不改写 |
| 3 | `uv run mypy` | `pyproject.toml` 中 strict 和 files 指定的 scripts、skills、language-packs |
| 4 | `uv run python scripts/checks/check_plugin.py` | 清单、钩子命令、规则预算、入口和语言资源 |
| 5 | `uv run python scripts/checks/check_test_edits.py` | 测试目录的变更、CI 基准、迁移授权与独立保护范围 |
| 6 | `uv run python -m pytest tests/cases` | [工作流用例](../tests/README.md)、[迁移与发布检查](../tests/README.md#仓库维护检查)，含当前检出的八份版本文件 |

`run_step` 合并标准输出和错误输出，使用 `tee` 暂存该步日志，并读取 `PIPESTATUS[0]` 取得原命令状态。首个失败会结束流程，后续关卡没有执行。临时日志会被清理，需要长久保留时在外层保存完整输出和实际退出码。

**何时使用 `--card`**　只有给插件自身的真实活动卡验收时，才传 `bash scripts/checks/check_all.sh --card "$ID"` 或设置 `CARD_ID`。显式参数优先。失败会把步骤名和日志交给熔断器，记录失败时优先返回记账命令的非零退出码，记账成功仍保留原失败退出码。中间通过不清零。只有其他 AC 已全部满足才可显式传 `--card "$ID" --final`，全绿后重置本卡非熔断计数。没有卡号时不会更新计数或看板。即使有卡号，它也不会预先执行 `check_tasks.py` 或自动把成功任务移入 Done。

<a id="packs"></a>
## 9. 顺着 CLI 继续读三个语言包

[统一接口](../language-packs/README.md)

每个包共有四个主要函数。`detect` 决定是否自动选中，`run_format` 处理格式子命令，`check_test_diff` 在检查前识别测试弱化，`run_check` 决定工具顺序和退出码。`REVIEW_FILES` 和 `REVIEW_EXTENSIONS` 只用于选择风险清单。表中的触发条件都是针对 `--cwd` 指定的项目根目录。

| 包 | 自动识别条件 | 初始化时可挂载 | 评审时补充 |
| --- | --- | --- | --- |
| [cpp](../language-packs/cpp/runner.py) | 根目录有 CMakeLists.txt、meson.build、compile_commands.json 之一，或根目录、src、tests 中有支持的源文件 | `.clang-format`、`.clang-tidy` | [C++ 风险清单](../language-packs/cpp/checklist.md) |
| [py](../language-packs/py/runner.py) | 根目录有 pyproject.toml 或 setup.py，未发现配置时可识别根目录、src、tests 中的 `.py` 源码 | `ruff.toml` | [Python 风险清单](../language-packs/py/checklist.md) |
| [ts](../language-packs/ts/runner.py) | 根目录同时有 package.json 和 tsconfig.json，未发现配置时可识别根目录、src、tests 中的 `.ts`、`.tsx` 源码 | `biome.json` | [TypeScript 风险清单](../language-packs/ts/checklist.md) |

### C++ 从构建到测试

1. 格式检查寻找 clang-format。没有工具时只读检查会报告跳过，要求 `--write` 时缺少工具则失败。
2. 根目录有 CMakeLists.txt 且可用 cmake 时，配置并构建 `build/`，请求导出编译数据库。配置或构建失败就停。缺少这两个前提之一时尝试用 clang++ 或 g++ 按约定目录做 C++20 回退编译。识别到 meson.build 并不意味着 runner 会调用 Meson。
3. clang-tidy 先找 `build/compile_commands.json`，再看根目录的同名文件。有本地 `.git` 时按工作树、暂存、未跟踪文件计算受影响的源文件，并尝试从头文件找到引用它的源文件。项目根没有 `.git` 时走源码遍历。缺工具、数据库或目标时会提示跳过。
4. 有 CTest 配置且可调用 ctest 时运行带 `--no-tests=error` 的测试。否则寻找可执行的 `build/*_test`。没有可执行测试就失败。最后若有 `.harness/arch-check.py`，还会运行它。
5. 测试保护关注 `tests/` 或 `test_*`、`*_test` 命名的 C/C++ 文件。识别被删的 assert、require、EXPECT_*、ASSERT_* 等模式，以及新增 DISABLED_ 或 GTEST_SKIP。具体语法以正则为准。

实证入口是[有界队列示例](../tests/env/demo_project/cpp/README.md)。按示例说明先运行 `make test`，再在临时副本中改动容量边界，最后还原并重新构建。为不同快照使用独立构建目录，避免旧二进制掩盖缺陷。

### Python 由项目配置决定哪些步骤适用

1. 有 `uv.lock` 且能找到 uv 时优先 `uv run <tool>`，否则依次查找 `.venv/bin/` 和 PATH。先运行 Ruff lint，再运行格式检查。若无项目显式 Ruff 配置，使用包内默认文件。
2. 发现 pyproject 中的 mypy 配置或 mypy.ini、.mypy.ini 时运行 mypy。若检测到 `files` 设置，交给配置决定范围，否则追加 `.`。
3. 有根级 `tests/` 时运行 pytest，否则报告未执行。缺少已要求的工具会失败。项目把测试放在其他目录时，应在 AC 中补充真实命令。
4. 保护 `tests/`、`test_*.py`、`*_test.py` 中匹配的 Python 断言和 pytest 跳过标记。删除一行 assert 后改写成等价形式也可能触发，需要核对原意和授权。

[Python 命令行示例](../tests/env/demo_project/python/README.md)演示自动识别、输出错误和恢复验证。

### TypeScript 区分类型错误和运行时行为

1. 优先查找项目 `node_modules/.bin/` 的工具，再查 PATH。运行 Biome lint 和只读 format，缺少 Biome 会失败。
2. 有 npm 且项目声明 `typecheck` 时执行该脚本，否则使用 `tsc --noEmit`。两条路径都不可用会失败。类型严格度仍由项目配置决定。
3. 项目存在 `scripts/arch_lint.mjs` 时用 Node 执行。优先 `vitest run`，否则尝试有效的 `npm test`。没有测试入口会失败。
4. 对匹配 `.test.*` 和 `.spec.*` 的 JS/TS 文件，按文件计算删除和新增的 `expect(` 次数，检查新增 skip、only、xit 等标记。断言数量相等不能证明强度相等。

实证入口是[任务状态机示例](../tests/env/demo_project/typescript/README.md)。返回非法状态能由类型检查发现，而返回合法但错误的状态，要靠业务测试才能发现。这正是同时保留两层检查的原因。

<a id="prune"></a>
## 10. 顺着 rail-prune 读两个复盘脚本

[rail-prune](../skills/prune/SKILL.md) · [命令与任务格式](../skills/prune/README.md)

### prompt_audit.py 先找候选问题

[源码](../skills/prune/scripts/prompt_audit.py) 在目标目录递归寻找 AGENTS.md、CLAUDE.md、SKILL.md，过滤部分环境和缓存目录。汇总文件体积、发现的工具和可能失效的引用，提示部分重复规则和缺少来源的长规则。运行时不改规则文件。

```bash
python3 "$RAIL_ROOT/skills/prune/scripts/prompt_audit.py" "$PROJECT" --json
```

`findings` 中每条提示含等级、文件、行号及说明。正常生成报告返回 0，即使报告里有 ERROR，也要读内容。根项目 AGENTS.md 或 CLAUDE.md 的 30 行、4,096 字节是体检建议，区别于插件 `rules/AGENTS.md` 的 40 行和 24,000 字节硬限制。路径提示可能来自示例或占位符，先验证再修改。

### ablation_eval.py 比较删掉一句规则前后发生了什么

[源码](../skills/prune/scripts/ablation_eval.py) · [任务 JSON 模板](../skills/prune/resources/ablation_tasks.example.json)

1. 前提是可信的 Git 项目、真实任务、已核对的执行命令和验收命令。`load_tasks` 读取 id、prompt、verify_cmd、runs 等字段。`run_ablation` 在创建工作区前把基线和完成版本解析到具体提交。
2. 基线和候选使用目标仓库**当前的规则文件内容**。每轮任务代码从 `base_commit` 建立独立的临时 worktree。候选组只删除第一次精确匹配的文本。命中保护标记或受保护章节会拒绝删除。回放前确认规则文件本身没有意外的本地变更。
3. 每次先执行 `--runner-cmd`。若同时提供 `done_commit` 和 `test_files`，再从完成版本恢复指定测试，最后执行 `verify_cmd`。记录三步退出码，全部为 0 才记作本次通过。每轮结束尝试清理工作区。worktree 不能隔离网络、数据库或其他共享服务。
4. `decide_verdict` 按任务 ID 和轮次配对。先排除结果缺失、执行器或测试恢复异常。有效配对中只要出现通过变失败就 KEEP。基线零通过、候选仍有未解决失败时 INVESTIGATE。无回退、基线有通过且候选全部通过才给 CUT。
5. 正常完成时读取报告中的 `verdict`，退出 0 不代表建议删除。CUT 仍是待人复核的建议，脚本不会改主工作树里的规则。候选若在保护区，应在启动任何回放前排除，因为实现先跑基线组。

逐个回放已有任务与验证 Skill 在自然语言下是否正确触发是不同的问题。后者可参考 [Skill 评测设计](../doc/evaluation.md)，不属于当前两个脚本的输出。

<a id="troubleshooting"></a>
## 11. 从现象反查调用链

| 现场现象 | 先查哪里 | 接下来怎么办 |
| --- | --- | --- |
| 宿主能找到 Skill，终端找不到 `rail` | `command -v rail`、`~/.local/bin/rail` 的链接和 PATH | 对照[安装清单](#install)，检查是否移动了检出目录或刚卸载另一个目标 |
| `rail init` 后没有 PLAN.md | [初始化模板](#cli) | 计划获批后由宿主保存，不要反复初始化 |
| `scan OK` 但派发失败 | [批次校验](#route) 的实际卡号和 In Progress 列 | 确认所有依赖已经 Done，并检查父子路径以及已有执行者 |
| `record` 提示 Blocked，看板却没有卡 | [计数文件](#breaker)、进程工作目录、卡头和看板是否存在 | 先停下，核对真实项目和原日志，人工恢复一致状态 |
| `review --staged` 因未暂存代码失败 | [检查范围与材料范围](#cli) | 检查 `git diff`、`git diff --cached`，必要时在隔离副本验证待提交版本 |
| `review` 返回 2 | 检查有无 `INCOMPLETE` 和前置工具报错 | 有标记时补审文件，否则先处理参数或工具失败 |
| `GUARD-BLOCKED` 后不清楚是哪套保护 | [差异保护表](#guard) | 根据 `[5/6]` 或 `rail check` 入口，定位插件测试或语言包，再读双层差异 |
| 显示 `[skip]` 却返回 0 | [语言包分支](#packs)、授权状态 | 记录缺口。卡片要求该步骤时，补齐工具或前提后重新验证 |
| 消融返回 0，两组却都失败 | [判定逻辑](#prune) | 读 `verdict` 和每轮三项退出码，先让基线可用再评估 |

定位到具体模块后，可在插件根运行 `uv run pytest -q tests/cases/test_m3_run.py` 等对应测试，最后按[六项门禁](#gate)核对整体影响。
