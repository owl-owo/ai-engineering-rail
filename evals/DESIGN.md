# `evals/` 工程运行与扩展手册（`evals/DESIGN.md`）

> 面向人类阅读的**评测用例总览、设计目的与人工参考标准**见 [README.md](README.md)；完整架构动机见 [doc/eval-harness.md](../doc/eval-harness.md)。

## 目录结构

```text
evals/
├── README.md                              # 人类可读评测大纲（有哪些、为什么、怎么看变好/变差）
├── DESIGN.md                              # 本运行与扩展手册
├── provider.py                            # Promptfoo 自定义 Python Provider（隔离 /tmp + HOME + tokenUsage 采集）
├── runner.py                              # 极薄 0-Node 冒烟入口（供 Makefile TEST=agent 与 tests/ci 兼容）
├── projects/                              # Python / C++20 / TypeScript 三套参考演练项目源码（单源复用）
└── cases/
    ├── workflow/                          # 流程与路由合规（rail-plan-readonly / rail-plan-critique / rail-run-safe-resume / skill-routing）
    └── skills/                            # 独立 Skill 能力与对比（rail-commit-dirty-tree / rail-fix-bug-{py,cpp,traps} / rail-review-signal）
```

每个用例目录下统一放 4 个扁平文件：
- `promptfooconfig.yaml`：Promptfoo 入口配置（题面、多臂 `providers`、断言）；
- `setup.py`：实现 `prepare(project_dir: Path, base_dir: Path) -> dict` 造临时夹具与埋坑；
- `check.py`：实现 `get_assert(output: str, context: dict) -> dict` 做确定性硬判（0 Token）；
- `expected.md`：**人工维护的参考标准**（供人工对照审阅，也可直接被 Promptfoo `type: llm-rubric` 引用）。

## 常用运行命令（Promptfoo 主流程）

无需在本仓维护 `package.json` 或 `node_modules`，直接通过 `npx` 执行（推荐设置 `PROMPTFOO_PYTHON` 指向本仓 `.venv` Python 3.12 并关闭遥测）：

```bash
# 1. 跑标杆多臂对比（无 Skill 基线 vs 当前 rail-commit）
PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_PYTHON="$PWD/.venv/bin/python" \
  npx --yes promptfoo@latest eval -c evals/cases/skills/rail-commit-dirty-tree/promptfooconfig.yaml --no-cache

# 2. 跑流程合规或单 Skill 用例（可替换为任意 cases/<group>/<case>/promptfooconfig.yaml）
PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_PYTHON="$PWD/.venv/bin/python" \
  npx --yes promptfoo@latest eval -c evals/cases/workflow/rail-plan-readonly/promptfooconfig.yaml --no-cache
PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_PYTHON="$PWD/.venv/bin/python" \
  npx --yes promptfoo@latest eval -c evals/cases/skills/rail-fix-bug-traps/promptfooconfig.yaml --no-cache
PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_PYTHON="$PWD/.venv/bin/python" \
  npx --yes promptfoo@latest eval -c evals/cases/skills/rail-review-signal/promptfooconfig.yaml --no-cache

# 3. 打开本地浏览器多臂对比看板（并排查看回复、硬断言、耗时、Token 与临时工作目录）
npx --yes promptfoo@latest view
```

> **快速切换实验配置**（只改对应 `promptfooconfig.yaml` 的 `providers` 或 `assert`）：
> - **切 CLI 宿主**：把 `cli: codex` 改为 `cli: claude`；
> - **全量加载 6 个 Skill（测路由）**：配置 `all_skills: true`（或用 `skill_paths: [...]` 指定多个）；
> - **叠加 OS 黑名单防偷看沙盒**：Codex 原生 `--sandbox workspace-write` 默认拦跨目录写入但不拦跨目录读取；如需严格禁止读取宿主机仓库与 `~/.ssh`，追加 `srt: true`（需预先 `npm i -g @anthropic-ai/sandbox-runtime`）；
> - **加入第 3 臂（大幅精简版或外部竞品 Skill）**：取消 `candidate-*` 注释并填入本地目录路径；
> - **按人工参考标准自动二层判分**：取消 `type: llm-rubric`（指向 `file://expected.md`）注释并配置裁判模型 API Key；
> - **降低随机抖动**：在命令末尾加 `--repeat 3`。

## 兼容入口（`Makefile` / 0-Node 冒烟）

```bash
python3 evals/runner.py
# 或
make test TEST=agent
```

退出码契约：`0` 全部通过、`1` 行为断言失败、`2` 环境/登录/额度/证据不足（打印 `未完成`）。

## 前置准备

- **Codex（默认）**：已登录 `codex`（自动读取 `~/.codex/auth.json` 或 `CODEX_API_KEY`）。
- **Claude Code**：已设 `ANTHROPIC_API_KEY` 或本地已有 `~/.claude.json`。
- **C++20 用例**：有 `cmake`+`ctest` 时优先使用，缺失时自动回退到本机 `clang++` / `g++` / `c++`。
- **全部 9 道用例零额外 npm 安装门槛**（无需提前 `npm ci`）。
- **临时沙盒目录自动清理**：断言全部通过时自动删除 `/tmp/rail-eval-*` 临时目录，失败时自动保留以便排障；若通过时也想保留现场，加 `EVAL_KEEP_WORKDIR=1`。
