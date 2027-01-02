# Skill / Agent 沙盒评测（Promptfoo + 薄层 Provider）

> 本目录独立于传统确定性测试 `tests/`：按需触发、隔离沙盒、消耗真实模型额度，**不混入默认单测与常规 CI**。
>
> 调度、多臂矩阵对比、缓存、可选二层 AI 语义裁判（`llm-rubric`）与本地可视化看板全部交由 **Promptfoo**；本仓只维护 1 个极薄的 Python Provider（`provider.py`）与各用例的埋坑/硬判脚本。
>
> 完整设计说明见 [doc/eval-harness.md](../doc/eval-harness.md)。

## 目录结构

```text
evals/
├── README.md                  # 本说明
├── provider.py                # Promptfoo 自定义 Python Provider（临时目录 + 隔离 HOME + CLI 原生沙盒）
├── runner.py                  # 极薄冒烟入口（供 Makefile TEST=agent 与 tests/ci 兼容，零 Node 依赖）
├── projects/                  # Python / C++20 / TypeScript 三套参考演练项目源码（单源复用）
└── cases/
    ├── rail-plan/             # [单臂合规] Python 只读规划（promptfooconfig.yaml + setup.py + check.py + rubric.md）
    ├── rail-commit/           # [多臂对比] 脏工作树 4 重陷阱原子提交（baseline vs current，支持加 alt-skill）
    ├── rail-fix-bug-py/       # [参考流程] Python 先复现、最小修复与独立复验
    ├── rail-fix-bug-cpp/      # [参考流程] C++20 TaskQueue 零容量边界缺陷
    └── rail-fix-bug-ts/       # [参考流程] TypeScript 任务状态机语义缺陷
```

## 常用命令（Promptfoo 主流程）

无需在本仓安装 `package.json` 或 `node_modules`，直接用 `npx` 运行（建议带上 `PROMPTFOO_PYTHON` 指向本仓 `.venv` Python 3.12，并关闭遥测以省去退出等待）：

```bash
# 1. 运行 rail-commit 多臂对比（无 Skill 基线 vs 当前 rail-commit）
PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_PYTHON="$PWD/.venv/bin/python" \
  npx --yes promptfoo@latest eval -c evals/cases/rail-commit/promptfooconfig.yaml --no-cache

# 2. 运行单个参考流程（如 rail-plan / rail-fix-bug-py / cpp / ts）
PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_PYTHON="$PWD/.venv/bin/python" \
  npx --yes promptfoo@latest eval -c evals/cases/rail-plan/promptfooconfig.yaml --no-cache
PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_PYTHON="$PWD/.venv/bin/python" \
  npx --yes promptfoo@latest eval -c evals/cases/rail-fix-bug-cpp/promptfooconfig.yaml --no-cache
PROMPTFOO_DISABLE_TELEMETRY=1 PROMPTFOO_PYTHON="$PWD/.venv/bin/python" \
  npx --yes promptfoo@latest eval -c evals/cases/rail-fix-bug-ts/promptfooconfig.yaml --no-cache

# 3. 在本地浏览器打开交互式多臂对比看板（看各臂回复、断言明细、耗时与临时目录路径）
npx --yes promptfoo@latest view
```

> **快速切换对比维度**（只改对应 `promptfooconfig.yaml` 的 `providers` 段）：
> - **切 CLI 宿主**：把 `cli: codex` 改为 `cli: claude`；
> - **叠加 OS 级黑名单防偷看沙盒**：Codex 原生 `--sandbox workspace-write` 默认拦跨目录写入但不拦跨目录读取；如需严格禁止读取宿主机仓库与 `~/.ssh`，追加 `srt: true`（需预先 `npm i -g @anthropic-ai/sandbox-runtime`）；
> - **加入第 3 臂（旧版或竞品 Skill）**：取消 `alt-skill` 注释并填入本地目录路径；
> - **启用二层 AI 语义裁判**：取消 `type: llm-rubric`（指向 `file://rubric.md`）注释并配置裁判模型 API Key。

## 兼容入口（`Makefile` / 0-Node 冒烟）

```bash
# 无需 Node/Promptfoo，直接复跑默认两条合规冒烟用例（rail-plan + rail-fix-bug-py）
python3 evals/runner.py
# 或
make test TEST=agent
```

退出码契约：`0` 全部通过、`1` 行为断言失败、`2` 环境/登录/额度/证据不足（打印 `未完成`）。

## 前置准备

- **Codex（默认）**：已登录 `codex`（自动读取 `~/.codex/auth.json` 或 `CODEX_API_KEY`）。
- **Claude Code**：已设 `ANTHROPIC_API_KEY` 或本地已有 `~/.claude.json`。
- **TypeScript 用例**：先执行一次 `npm ci --prefix evals/projects/typescript`；运行时会自动将 `node_modules` 写时复制克隆进临时沙盒目录，不污染源仓库。

## 如何新增一个用例

在 `evals/cases/<new-case>/` 下放 4 个扁平文件即可：

1. `setup.py`：实现 `prepare(project_dir: Path, base_dir: Path) -> dict` 造临时夹具与埋坑；
2. `check.py`：实现 Promptfoo 标准的 `get_assert(output: str, context: dict) -> dict` 做确定性硬判；
3. `rubric.md`（可选）：仅写 2–4 条脚本无法判定的二元语义标准；
4. `promptfooconfig.yaml`：声明题面、对比臂与断言，直接 `npx promptfoo@latest eval -c ...` 运行。
