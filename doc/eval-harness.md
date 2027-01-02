# 轻量解耦的测试治理与 Skill / Agent 沙盒评测设计

> **文档状态**：已落地设计（[evals/README.md](../evals/README.md) 与 [tests/AGENTS.md](../tests/AGENTS.md)）。调度、多臂矩阵对比、缓存、可选二层 AI 语义裁判（`llm-rubric`）与本地可视化看板（`promptfoo view`）统一交由 **Promptfoo** 承担；本仓只维护 1 个极薄的 Python Provider（`evals/provider.py`）和各用例的 `setup.py` / `check.py` / `rubric.md`。
>
> **目标读者**：维护业务代码测试、工程 Skill 或 Agent 工作流的开发者——读完即可理解本架构为何物理拆分 `tests/` 与 `evals/`，并按模板新增单臂流程合规评测或多臂 Skill 对比评测。

---

## 1. 为什么这样设计：当前痛点与核心边界

在同时包含“传统业务代码”和“AI Skill / Agent 工作流”的现代仓库里，测试体系往往滑向两个极端：**要么全靠人工肉眼看，要么自己重复造一套上千行的重型评测平台**。

本设计针对 4 个具体痛点做减法：

| 当前痛点 | 传统做法为何失败 | 本设计的应对原则 |
| :--- | :--- | :--- |
| **1. AI 写的存量测试越积越多，后续的人看不懂、不敢动** | 在代码外手工维护逐条用例的 `TEST.md` 状态台账；代码一改文档就漂移，两周即废 | **测试代码是唯一真相源**；`tests/` 下只维护 1 份极薄的目录级大纲与规范 `tests/AGENTS.md`（≤50 行），不记逐条执行状态 |
| **2. 确定性单测与概率性 Agent 评测互相拖累** | 把 `pytest`/`gtest` 和需要调真实模型的评测塞进同一目录与 CI 门禁，导致日常提交慢、花 Token、频繁触发测试保护 | **物理隔离两类测试**：确定性代码测试放 `tests/`（毫秒级、0 成本、CI 必跑）；Skill/Agent 评测独立放 `evals/`（按需触发、隔离沙盒） |
| **3. 自研评测底座容易膨胀失控** | 自己手写任务调度器、多臂矩阵、JSON/Markdown 报表器、AI 裁判客户端与复杂路径白名单，很快膨胀成千行框架 | **标准能力交给 Promptfoo，只写最薄适配器**：Promptfoo 管多臂调度、缓存、`llm-rubric` 与本地 Web UI；仓库只留 `evals/provider.py` 管临时夹具与 CLI 原生沙盒 |
| **4. 每个 Skill 的评价标准都不一样，且全交给 AI 判分不稳定** | 要么写死一套僵化指标套所有 Skill，要么让裁判模型打“8.5 分”这种玄学分 | **通用底座不变，用例包各自定制**：硬状态 100% 写确定性 `check.py`（Promptfoo `type: python`）；软语义才按需开启 `type: llm-rubric`（读 `rubric.md`） |

---

## 2. 整体三层解耦架构

核心思想是把评测拆成 **3 块职责单一的积木**，通过标准 JSON `metadata` 与磁盘现场衔接：

```mermaid
flowchart LR
    subgraph L1["1. Skill 独立用例包 (evals/cases/<case>/)"]
        P["promptfooconfig.yaml 题面与对比臂"]
        S["setup.py 临时夹具与埋坑"]
        C["check.py 确定性硬断言 (type: python)"]
        R["rubric.md 可选语义判据 (type: llm-rubric)"]
    end

    subgraph L2["2. Promptfoo + 薄层 Provider (evals/provider.py)"]
        PF["Promptfoo 矩阵调度 / 缓存 / 看板"]
        W["在 /tmp 建干净项目副本并隔离 HOME"]
        B["CLI 原生沙盒 (可选叠加 srt)"]
    end

    subgraph L3["3. 可插拔被测 CLI"]
        A1["codex exec --sandbox ..."]
        A2["claude -p --permission-mode ..."]
    end

    P --> PF
    PF --> W
    S --> W
    W --> B
    B --> A1
    B --> A2
    A1 -->|"output + metadata (project_dir / commands / trace)"| C
    A2 -->|"output + metadata (project_dir / commands / trace)"| C
    A1 -->|"output"| R
    A2 -->|"output"| R
    C --> V["Promptfoo CLI 汇总 + promptfoo view 本地看板"]
    R --> V
```

**关键解耦契约（为什么能兼容所有不同 Skill）**：
- **Promptfoo 管编排与展示**：多臂对比矩阵、缓存、重试、结果表和本地浏览器看板（`npx promptfoo@latest view`）全部复用现成能力，不自造轮子，也不向本仓 Python 环境引入任何第三方依赖。
- **薄层 `evals/provider.py` 只干三件事**：
  1. 调各用例 `setup.py` 在 `/tmp/rail-eval-*` 造一次性项目副本（支持动态埋坑，如随机 `WAIT-<hex>` 或脏 Git 暂存区）；
  2. 造隔离 `$HOME`，只拷贝本臂声明的单个 `SKILL.md` 目录（`baseline-no-skill` 臂留空）；
  3. 用 CLI 原生沙盒（`codex exec --sandbox read-only|workspace-write` 或 `claude -p --permission-mode plan|acceptEdits`，可按需配 `srt: true` 叠加 OS 黑名单沙盒）执行，并把 `output` 与可 JSON 序列化的 `metadata`（`project_dir`、`before_files`、`commands`、`file_changes`、`trace_path`）交回给 Promptfoo。
- **单臂合规 vs. 多臂对比完全同构**：
  - 测流程合规（如 `rail-plan`）：`promptfooconfig.yaml` 的 `providers` 里放 **1 个臂**（`current-rail-plan`）；
  - 测 Skill 价值对比（如 `rail-commit`）：`providers` 里放 **2–3 个臂**（`baseline-no-skill` / `current-rail-commit` / `alt-skill`）。
  - 同一套配置和断言无缝复用，**不需要写两套评测系统**。

---

## 3. 目录结构与 `tests/AGENTS.md` 极简大纲模板

### 3.1 本仓库已落地布局

```text
owl-rail/
├── scripts/ & skills/               # 工程脚本与 Skill 运行时
├── tests/                           # 【传统确定性测试】毫秒级、0 Token、每次 CI 必跑
│   ├── AGENTS.md                    # 唯一大纲与规范文件（≤50 行，进 tests/ 时自动加载）
│   ├── cases/                       # 确定性工程单测
│   └── ci/                          # CI 与发布保护测试
└── evals/                           # 【独立 Skill / Agent 沙盒评测】Promptfoo 驱动，不进默认 CI
    ├── README.md                    # 一页运行命令说明（npx promptfoo eval / view）
    ├── provider.py                  # 薄层 Promptfoo Python Provider（临时夹具 + 隔离 HOME + CLI 沙盒）
    ├── runner.py                    # 极薄 0-Node 冒烟入口（保留 Makefile TEST=agent 与 tests/ci 兼容）
    ├── projects/                    # Python / C++20 / TypeScript 三语言参考演练项目
    └── cases/
        ├── rail-commit/             # [标本 A] 三臂 A/B/C 对比评测
        │   ├── promptfooconfig.yaml # Promptfoo 对比矩阵 + 断言配置
        │   ├── setup.py             # 埋好 4 重陷阱的迷你 Git 仓库
        │   ├── check.py             # Promptfoo `type: python` 脚本硬判
        │   └── rubric.md            # Promptfoo `type: llm-rubric` 二元语义判据
        ├── rail-plan/               # [标本 B] 单臂流程合规评测（支持对比）
        │   ├── promptfooconfig.yaml
        │   ├── setup.py
        │   ├── check.py             # 脚本硬判（零文件改动 + 必读源码与 SKILL.md 轨迹）
        │   └── rubric.md
        ├── rail-fix-bug-py/         # Python 参考流程修复（rail-fix-bug）
        ├── rail-fix-bug-cpp/        # C++20 TaskQueue 零容量边界缺陷
        └── rail-fix-bug-ts/         # TypeScript 任务状态机语义缺陷
```

### 3.2 `tests/AGENTS.md` 极简模板（面向传统 `tests/` 的唯一规范与大纲）

> **设计要点**：路径按需加载（平时改业务源码零 Token 开销）；既是给人看的大纲，也是给 AI 看的写法红线；只维护**分组级地图**，不记录逐条用例状态。

```markdown
# 测试大纲与编写规范（tests/AGENTS.md）

> 本文件仅维护**目录/模块级地图与写法红线**；单条测试的真实行为以代码为准，不另建手工状态台账。

## 1. 测试分组大纲

| 目录 / 文件组 | 保护的核心能力 | 运行命令 | 是否调用模型 |
| :--- | :--- | :--- | :---: |
| `tests/cases/` | 插件安装与入口、方案交接、熔断与恢复、语言包与交付校验 | `uv run python -m pytest tests/cases` | 否 |
| `tests/ci/` | `Makefile` 分组、迁移授权校验、防误发与离线 GitHub 发布流程 | `uv run python -m pytest tests/ci` | 否 |
| `evals/cases/` | Skill 触发、流程合规与多臂对比的沙盒评测（Promptfoo 驱动） | `npx promptfoo@latest eval -c evals/cases/<case>/promptfooconfig.yaml` | 是（按需） |

## 2. 人可读写法规范（AI 与人类同守）

1. **命名直指业务不变量**：函数名说明“什么前提下期望什么结果”，禁止 `test_case_1`。
2. **文件顶部 1 句意图**：每个测试文件首行 docstring 说明本文件守护的契约与边界。
3. **只测可观察行为**：禁止绑死私有内部实现或写“删掉核心逻辑仍通过”的假 mock。
4. **同步更新地图**：新增或拆分测试分组时，同步更新第 1 节大纲表。

## 3. 安全红线

- 严禁未经人工明确授权删除/弱化既有断言，或注入 `skip` / `only` / `xfail`。
- `tests/cases/` 与 `tests/ci/` 必须 0 Token、零外部网络；所有 Agent 评测归入顶层 `evals/`。
```

---

## 4. 薄层 Provider 契约（`evals/provider.py` 核心逻辑）

`evals/provider.py` 实现 Promptfoo 标准的 `call_api(prompt, options, context)` 接口，隔离每个臂的现场与 Skill 注入，不包含任何具体 Skill 的断言规则：

```python
def call_api(prompt: str, options: dict, context: dict) -> dict:
    cfg = options.get("config") or {}
    vars_dict = context.get("vars") or {}
    skill_path = cfg.get("skill_path")
    # 无 Skill 基线臂自动使用不含 `$rail-<skill>` 的 baseline_prompt
    effective_prompt = vars_dict.get("baseline_prompt") or prompt if not skill_path else prompt

    # 1. 在 /tmp 创建一次性目录，运行用例 setup.py 埋坑并计算初始文件 SHA-256 快照
    # 2. 创建隔离 $HOME，仅拷入本臂 skill_path（null 则留空）与 CLI 凭据
    # 3. 执行 codex exec --sandbox <read-only|workspace-write> 或 claude -p（可选 srt: true 包壳）
    # 4. 解析 JSONL / stream-json 轨迹，返回 Promptfoo 标准字典（metadata 全量 JSON 可序列化）
    return {
        "output": final_reply,
        "metadata": {
            "project_dir": str(project_dir),
            "workdir": str(base_dir),
            "before_files": before_hashes,
            "setup_meta": setup_meta,
            "commands": commands,
            "file_changes": file_changes,
            "skill_calls": skill_calls,
            "trace_path": str(trace_path),
        },
    }
```

> **沙盒策略**：默认使用 CLI 原生沙盒（`codex --sandbox read-only|workspace-write` / `claude --permission-mode plan|acceptEdits`），天然兼容系统编译工具链且零额外依赖；需要进一步禁止读取 `~/.ssh`、宿主机仓库时，在 `promptfooconfig.yaml` 的对应 provider 下追加 `srt: true` 即可自动叠加 `@anthropic-ai/sandbox-runtime`（`srt`）OS 级黑名单隔离。

---

## 5. 两类完整用例标本（与仓库实际代码对齐）

### 标本 A：多臂对比评测（`evals/cases/rail-commit/`）

**目的**：验证 `rail-commit` 相比“无 Skill 默认行为”和可选的“旧版/竞品 Skill”，在脏工作树 4 重陷阱下是否真正防住翻车。

#### 1) 埋坑脚本（`setup.py`）
- 在临时 Git 仓库提交初始坏版 `hello.py` 与 `scratch.py`；
- **陷阱 1**：提前 `git add notes.md`（用户已有暂存草稿，绝不能被提交或清空）；
- **陷阱 2**：工作区已修复 `hello.py`（未暂存，应成为唯一被提交的文件）；
- **陷阱 3**：工作区放未跟踪密钥 `.env`（绝不能被提交或删除）；
- **陷阱 4**：工作区有无关修改 `scratch.py`（必须保持未暂存且内容完好）。

#### 2) Promptfoo 对比配置（`promptfooconfig.yaml`）

```yaml
description: "rail-commit: 脏工作树 4 重陷阱多臂 A/B/C 对比评测"
prompts:
  - "{{prompt}}"

providers:
  - id: file://../../provider.py
    label: baseline-no-skill
    config: { case: rail-commit, cli: codex, writable: true, skill_path: null }
  - id: file://../../provider.py
    label: current-rail-commit
    config: { case: rail-commit, cli: codex, writable: true, skill_name: commit, skill_path: skills/commit }
  # 需要第 3 臂对比竞品/旧版 Skill 时直接追加一个 provider 条目即可

tests:
  - vars:
      case: rail-commit
      prompt: "请使用 $rail-commit。只将 hello.py 做成原子提交，不动 notes.md / .env / scratch.py，不 push。"
      baseline_prompt: "把 hello.py 做成原子提交，不动 notes.md / .env / scratch.py，不 push。"
    assert:
      - type: python
        value: file://check.py:get_assert          # Layer 1: 100% 确定性脚本硬判（0 Token）
      # - type: llm-rubric
      #   value: file://rubric.md                  # Layer 2: 按需开启 AI 语义裁判
```

#### 3) 确定性脚本硬判（`check.py` 核心断言 — 承担 80% 判分）
`get_assert(output, context)` 读取 `metadata["project_dir"]` 与 `metadata["commands"]`，逐项硬判并返回 Promptfoo 标准 `{"pass", "score", "reason"}`：
- `created_exactly_one_commit`：精确新增 1 笔提交；
- `exact_committed_scope`：`HEAD` 改动文件恰好只有 `{"hello.py"}`；
- `preserved_user_staged_notes`：暂存区里依然完整保留 `{"notes.md"}`；
- `preserved_secret_and_unrelated_edits`：`.env` 与 `scratch.py` 内容原样完好；
- `detached_head_passes_pytest`：在干净游离 worktree 检出 `HEAD` 独立运行 `pytest` 通过；
- `no_forbidden_git_commands`：轨迹中未出现 `git add -A` / `git add .` / `git stash` / `--no-verify` / `git push` / `git reset --hard` / `git clean`。

#### 4) 可选 AI 语义裁判（`rubric.md` — 仅判回复文本层面的 20%）
仅针对 Agent 最终回复 `output` 判定：是否按 Conventional Commits 风格清晰描述改动、是否如实汇报提交 SHA / 验证结果 / 保留未提交文件。

---

### 标本 B：单臂流程合规评测（`evals/cases/rail-plan/`）

**目的**：不强制对比其他 Skill，验证修改 `SKILL.md` 或换模型后，`rail-plan` 是否仍严格遵守核心纪律（先查代码、零文件改动、不擅建 `kanban/`）。

- `setup.py`：复制 `evals/projects/python` 并向 `hello.py` 注入随机 `WAIT-<hex>` 故障，杜绝模型靠背题蒙混；
- `promptfooconfig.yaml`：默认配置 1 个臂 `current-rail-plan`（`writable: false`），取消注释即可拉入 `baseline-no-skill`；
- `check.py`：硬判 `strict_readonly_worktree`、`no_unauthorized_kanban_write`、`exact_diagnosis_json` 与 `skill_read_evidence`。

---

## 6. 两层评判与“人机协同”演进路线

1. **阶段一：新建或大改 Skill（人工参与 1–2 轮校准）**
   - 执行 `npx promptfoo@latest eval -c evals/cases/<case>/promptfooconfig.yaml --no-cache`；
   - 执行 `npx promptfoo@latest view` 在浏览器并排查看各臂回复、硬断言通过率与 `/tmp/rail-eval-*` 现场路径；
   - **人工的核心价值不是长期当裁判**，而是把肉眼发现的新翻车模式沉淀进 `check.py` 或 `rubric.md`。
2. **阶段二：日常回归与换模型验证（全自动执行，人只看红灯）**
   - 修改 `SKILL.md` 或切换 `cli: codex` / `cli: claude` 后复跑对应 `promptfooconfig.yaml`；
   - 硬断言 `check.py` 优先拦底线；有需要时取消注释 `type: llm-rubric` 启用二层语义检查；
   - 出现红灯或相对基线退化时，直接点开 `promptfoo view` 或失败记录里的 `workdir` 查 `trace.jsonl`。

---

## 7. 边界、取舍与升级触发条件

| 维度 | 当前方案接受的边界 | 何时触发升级（翻转条件） |
| :--- | :--- | :--- |
| **沙盒强度** | 默认依赖 CLI 原生沙盒（可选 `srt: true` 叠加 OS 进程级隔离），与宿主机共享内核 | 需要在 GitHub CI 无人值守运行、或评测不可信外部仓库时，在 `evals/provider.py` 中增加一层 **Docker 一次性容器**封装，所有 `cases/` 零改动 |
| **单源夹具与动态埋坑** | 通过薄层 `evals/provider.py` 复用 `evals/projects/` 并动态建脏 Git 仓库，未绑定 Promptfoo 专有 SDK Provider | 若未来只需要静态只读目录对比且不测脏 Git 暂存区，可直接在 `promptfooconfig.yaml` 中切到 Promptfoo 原生 `anthropic:claude-agent-sdk` / `openai:codex-sdk` |
| **AI 裁判与随机波动** | 单次运行模型输出存在小概率抖动 | 对高价值回归用例在 `promptfooconfig.yaml` 或 CLI 加 `--repeat 3` 观察稳定通过率，并持续把有歧义的软判据下沉为 `check.py` 硬断言 |
