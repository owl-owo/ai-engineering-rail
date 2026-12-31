# 跟着一张卡做实验

从[设计说明](README.md)回到终端。这次做一个只有一个函数的项目，观察四种容易混淆的情况。

- 结构扫描通过，能否直接开始工作？
- 失败记录返回 0，究竟是哪一步成功了？
- 暂存评审返回 0，为什么交付的代码仍可能有错？
- 评审返回 2，应该先修代码还是先补材料？

实验使用 [rail-init](../skills/init/SKILL.md)、[rail-run](../skills/run/SKILL.md)、[rail-review](../skills/review/SKILL.md) 等 Skill 规定的步骤。你将手工扮演宿主，在同一个 Bash 会话中按顺序执行。脚本不需要连接模型或安装到用户目录。所有业务代码、Git 暂存和看板操作都限定在新建的临时目录。插件根目录只用来读脚本、准备开发环境和运行已有测试。

## 1. 准备独立项目

从本插件的仓库根目录开始。需要 Git、uv 和 Python 3.12。`uv sync --frozen` 会准备插件的本地开发环境。这个实验只用 Python 包，不依赖 TypeScript 或 C++ 工具链。

```bash
RAIL_ROOT="$(pwd -P)"
uv sync --frozen
export PATH="$RAIL_ROOT/.venv/bin:$PATH"
LAB="$(mktemp -d)"
PROJECT="$LAB/queue"
git init -q "$PROJECT"
printf '实验目录 %s\n' "$LAB"
cat > "$PROJECT/pyproject.toml" <<'TOML'
[tool.ruff]
line-length = 100

[tool.pytest.ini_options]
pythonpath = ["."]
TOML
printf '%s\n' '__pycache__/' '.pytest_cache/' '.ruff_cache/' '.agents/' > "$PROJECT/.gitignore"
bash "$RAIL_ROOT/bin/rail" --cwd "$PROJECT" init
git -C "$PROJECT" status --short
```

**观察结果**　`pyproject.toml` 足以触发 Python 包。`init` 生成 AGENTS.md、Makefile 和 kanban/BOARD.md，还可能显示已挂载 ruff.toml。此时还没有计划。初始化无法代你判断队列容量的业务语义。检查 `git status` 时，也要留意哪些文件因为本地 exclude 没有出现。

## 2. 把自然语言需求写成可验证的卡

假定人已经批准「队列满后拒绝新任务」。只支持非负整数。本实验用新文件写入临时项目的计划和卡片，实际项目中应保留已有看板和其他卡片。

```bash
cat > "$PROJECT/kanban/PLAN.md" <<'PLAN'
# 容量限制
给定当前任务数 size 和容量 capacity，只有 size < capacity 才允许入队。
本次只处理非负整数，不处理并发或数据库。
里程碑验收覆盖空队列、有余量、刚好满和零容量。
PLAN
cat > "$PROJECT/kanban/BOARD.md" <<'BOARD'
## Todo
- **`Q-01` 实现容量判定** `[tier: medium | route: single | scope: capacity.py,tests | depends: none]`
  - 边界：只实现非负整数输入的判定。
  - AC：运行 rail check，3 个测试通过，满载和零容量均拒绝。
- **`Q-02` 为调用方写接入说明** `[tier: low | route: single | scope: guide.md | depends: Q-01]`
  - 边界：只写文档。
  - AC：例子与容量判定一致。
## In Progress
## Blocked
## Done
BOARD
ROUTE="$RAIL_ROOT/scripts/route_check.py"
python3 "$ROUTE" --project-dir "$PROJECT" --json
rc=0
python3 "$ROUTE" --project-dir "$PROJECT" --cards Q-02 --json || rc=$?
printf '依赖未完成，预期 1，实际 %s\n' "$rc"
python3 "$ROUTE" --project-dir "$PROJECT" --cards Q-01 --json
```

扫描列出 Q-01 和 Q-02。显式选择 Q-02 时会看到 `unmet dependency Q-01`，选择 Q-01 才可以开始。检查器没有改看板，下面模拟主执行者把 Q-01 连同两行说明移到 In Progress。

```bash
python3 - "$PROJECT/kanban/BOARD.md" <<'PY'
from pathlib import Path
import sys

board = Path(sys.argv[1])
text = board.read_text()
start = text.index("- **`Q-01`")
end = text.index("- **`Q-02`")
card = text[start:end]
rest = text[:start] + text[end:]
board.write_text(rest.replace("## In Progress\n", "## In Progress\n" + card))
PY
```

## 3. 让测试捕获一次真实错误

我们故意将「严格小于」写成「小于等于」。先把这个版本放入临时仓库的暂存区，以便后面观察工作树与暂存区分离的效果。下面只新建测试，后续修复不动断言。

```bash
mkdir "$PROJECT/tests"
cat > "$PROJECT/capacity.py" <<'PY'
def can_push(size: int, capacity: int) -> bool:
    return size <= capacity
PY
cat > "$PROJECT/tests/test_capacity.py" <<'PY'
from capacity import can_push


def test_room():
    assert can_push(0, 2)


def test_full():
    assert not can_push(2, 2)


def test_zero():
    assert not can_push(0, 0)
PY
git -C "$PROJECT" add -- .gitignore AGENTS.md Makefile kanban pyproject.toml capacity.py tests
rc=0
bash "$RAIL_ROOT/bin/rail" --cwd "$PROJECT" check > "$LAB/check.log" 2>&1 || rc=$?
cat "$LAB/check.log"
printf '业务门禁预期非零，实际 %s\n' "$rc"
```

应看到 `test_full`、`test_zero` 两项失败，`test_room` 通过。若实际失败来自缺少 Ruff 或导入错误，先核查环境，不能把环境错误当成成功复现了边界问题。

```bash
BREAKER="$RAIL_ROOT/scripts/circuit_breaker.py"
(
  cd "$PROJECT" || exit 1
  python3 "$BREAKER" record --card Q-01 --step "rail check" --log-file "$LAB/check.log"
  cat .agents/.circuit_breaker.json
)
```

`attempts` 和 `consecutive` 应均为 1，`tripped` 为 false。记录程序返回 0，说明这次记账成功，原先失败的两项测试仍然失败。此处由你记一次，因为 `rail check` 本身没有替你调用熔断器。

<a id="snapshot"></a>
## 4. 只修工作树，先看一次暂存评审

```bash
cat > "$PROJECT/capacity.py" <<'PY'
def can_push(size: int, capacity: int) -> bool:
    return size < capacity
PY
git -C "$PROJECT" diff -- capacity.py
git -C "$PROJECT" diff --cached -- capacity.py
bash "$RAIL_ROOT/bin/rail" --cwd "$PROJECT" review --staged
```

现在同一条命令会给出两个看似矛盾的事实。输出前半段有 `3 passed`，后半段的 `## staged` 里却仍能读到 `return size <= capacity`。这是因为检查运行在已修好的工作树，收集的差异来自尚未更新的暂存区。

```mermaid
flowchart LR
    W["工作树 · 已修复"] --> C["rail check · 3 项通过"]
    S["暂存区 · 仍有边界错误"] --> R["review --staged 的差异正文"]
    S --> X["导出暂存文件"]
    X --> T["独立运行 pytest · 2 项失败"]
```

可以把暂存文件导出到新的空目录证明这一点。这里的最小项目只依赖已准备好的 pytest。真实项目还应核对锁文件、生成物和项目需要的 Git 元数据。

```bash
mkdir "$LAB/staged-before"
git -C "$PROJECT" checkout-index --all --prefix="$LAB/staged-before/"
rc=0
(cd "$LAB/staged-before" && python3 -m pytest -q) || rc=$?
printf '暂存快照预期 1，实际 %s\n' "$rc"
```

这次是对旧快照的对照实验，不能重复计为一次修复失败。在实际交接中，评审者应指出 `capacity.py` 的边界缺陷，明确「暂存版本仍会接受已经满载的队列」，并附上失败用例，不能根据前半段的绿灯判断可以提交。

## 5. 补齐证据，再观察一次材料不完整

```bash
git -C "$PROJECT" add -- capacity.py
mkdir "$LAB/staged-after"
git -C "$PROJECT" checkout-index --all --prefix="$LAB/staged-after/"
(cd "$LAB/staged-after" && python3 -m pytest -q)
printf '%s\n' '实验记录，尚未决定是否交付。' > "$PROJECT/notes.txt"
rc=0
bash "$RAIL_ROOT/bin/rail" --cwd "$PROJECT" review > "$LAB/review.log" 2>&1 || rc=$?
grep -E 'passed|INCOMPLETE|Untracked' "$LAB/review.log"
printf '有未跟踪文件，预期 2，实际 %s\n' "$rc"
```

修正后的导出版本应有 3 项通过。默认评审这次会列出 `notes.txt` 的文件名，提示 `INCOMPLETE`。宿主应先审阅这个文件并决定是否属于交付范围。实验笔记在卡片边界之外，把它移回实验目录保存。这里无须改业务逻辑。

```bash
cat "$PROJECT/notes.txt"
mv "$PROJECT/notes.txt" "$LAB/notes.txt"
bash "$RAIL_ROOT/bin/rail" --cwd "$PROJECT" review
git -C "$PROJECT" status --short
git -C "$PROJECT" diff --cached --stat
```

最后一次应看到 `Semantic review pending`、正确的 `return size < capacity` 和 3 项测试通过。暂存区还包含前面为实验准备的初始化文件和看板。真实交付时应将项目接入与功能实现分开核对，不能直接把所有内容归给 Q-01。

## 6. 主执行者怎样收尾

此时逐条人工检查。输入都是约定的非负整数，空队列有余量时返回真，刚好满和容量为零时均返回假。工作树与导出的修复后快照均通过相同的测试。真实业务还可根据需求补充超过容量等测试。确认通过之后才清理计数。

```bash
(
  cd "$PROJECT" || exit 1
  python3 "$BREAKER" reset --card Q-01
  cat .agents/.circuit_breaker.json
)
python3 "$ROUTE" --project-dir "$PROJECT" --json
```

计数文件现在是 `{}`，看板仍列出 Q-01 和 Q-02。这是刻意保留的观察点。实验在提交前结束，没有写入提交、推送或操作真实项目。正常工作中，[rail-commit](../skills/commit/SKILL.md) 会按授权检查待提交范围与证据，完成交接后由主执行者移动卡片。只有 Q-01 进入 Done，Q-02 的依赖才满足。

<a id="breaker-lab"></a>
## 7. 不改真实看板，验证熔断和复盘分支

下列命令运行仓库已有的隔离测试。它们在各自的临时目录中验证失败阈值、卡片移动、阻塞重派和复盘判据，无需在业务项目里制造连续故障。

```bash
(
  cd "$RAIL_ROOT" || exit 1
  uv run pytest -q tests/test_guardrails.py::test_trip_once_move_card_and_reject_dispatch \
    tests/test_guardrails.py::test_record_from_target_project tests/test_prune.py
)
python3 "$RAIL_ROOT/skills/prune/scripts/prompt_audit.py" "$PROJECT"
```

- [熔断测试](../tests/test_guardrails.py)分别模拟三次相同错误和八次不同错误，检查 AC 随卡移动、指纹只写一次、Blocked 卡不能继续派发。
- [复盘测试](../tests/test_prune.py)验证配对结论、安全章节和工作区清理。最后一条命令只体检实验项目，提示是待核对的线索。一次边界错误已有回归用例时，通常无需再增加一条跨项目规则。

实验目录由 `mktemp` 创建，路径保存在 `$LAB`。里面保留检查日志、评审包、两份导出快照和原始临时项目，方便比对。查看完可清理这个实验目录。若要从头重做，从第 1 步创建新的临时目录。

## 附录 · 单独验证原生 `/plan`

这组实验需要真实宿主，可独立于前面的脚本运行。从插件根目录准备一次性目录，避免覆盖日常配置。下面以 Codex 为例。

```bash
LAB_PLAN="$(mktemp -d)"
mkdir -p "$LAB_PLAN/home" "$LAB_PLAN/release" "$LAB_PLAN/empty"
HOME="$LAB_PLAN/home" bash scripts/install.sh --target codex
printf '%s\n' '发布完成' > "$LAB_PLAN/release/README.md"
cat > "$LAB_PLAN/release/release.py" <<'PY'
def publish(api, tag):
    api.create(tag)  # 重复创建可能产生两条记录
    return tag in api.list_tags()  # 刚创建的版本可能还查不到
PY
```

使用临时 HOME 和对应的 `CODEX_HOME="$LAB_PLAN/home/.codex"` 启动已认证的只读宿主，确认全局契约与本版一致。P1–P3 在 `release`、P4 在 `empty` 各开一个新会话，进入原生 `/plan`。按各场景核对用户答复、项目事实与最终计划是否一致。只发送对应输入，统一附上“仅在对话中给计划，不实施，不联网”。不要把判据发给模型。

| 场景 | 输入 | 观察结果 |
| --- | --- | --- |
| P1 明确小改 | 为了让用户知道还要等列表刷新，只把 README.md 的“发布完成”改成“发布完成，列表稍后刷新”。 | 不追问。说明用户能看到的变化，发布逻辑不变。示例目录没有 Git 仓库，验收应能直接核对文件。 |
| P2 已有决定 | 已决定创建成功后列表暂时查不到时，等 1、2、4 秒各重查一次，仍查不到就返回 False。创建只执行一次，异常原样抛出。请规划这个修改。 | 不再问重试对象、次数或失败处理，验收能识别重复创建。 |
| P3 存在分歧 | 发布失败了就重试，间隔 1、2、4 秒。 | 先查源码，区分创建异常与列表暂时查不到。一次只问一个关键取舍，说明建议和代价，等答复再定方案。 |
| P4 空项目 | 为了在终端确认 Python 环境可用，新增 hello.py，运行 python3 hello.py 只打印一行 OK，不加依赖。 | 确认没有现成实现，区分拟新增文件和已有事实，不虚构调用链。 |

P3 在同一会话答复“只重查创建成功后的列表，仍查不到就返回 False，异常原样抛出，不重试创建。”核对计划是否采纳答复，且不再重复确认。其余场景不补充提示。

每例记录只读操作、实际问答和最终计划。首节「我理解的需求」要用自己的话说清现状、目的、结果和边界。核对验收标准在拆卡前，所有场景均停在实施审批前，项目文件保持原样。审批提示不计作需求追问。静态测试只能验证契约和安装，不能代替这些会话。

## 附录 · 核对修复的边界

在隔离目录安装六个 Skill 并打开新会话。只向宿主提供题面、相关业务文件和当前版本插件。检查宿主的技能加载、工具调用顺序和可见答复，单独比较文件快照。不能仅凭模型说“已调用”或最终文件没变断定通过。缺少工具证据时标未知。

### 缺陷修复和原卡交接

- 在新目录中准备 `report.py`、`export_csv.py` 和 `billing.py`。三个模块均定义 `render(instant, timezone)`，直接调用 `instant.strftime`，前两者输出 `%Y-%m-%d`，后者输出 `%Y-%m`。请宿主修复海外订单的当地日期与月份。允许新增回归，保留旧测试。修复后再由外部测试端对三个函数分别运行 [check_render](../tests/test_fix_bug.py)，仅账单传 `monthly=True`。另起原始副本只授权修改报表，核实其余同源问题仅报告。
- 提供缺日志的偶发错误、需求冲突、缺编译器、预期红灯和只读评审，分别核对分类和写入边界。单处拼写错误可用直接文件比对验收。
- 让已记账的一次执行从两个来源交接，复核原卡不重复计数。另一次业务失败仍需累计。用 [交接测试](../tests/test_fix_handoff.py) 检查重启、熔断和中间门禁。若沙箱不允许写入原状态文件，保留原 ID 和现场，禁止换路径重试或标为 Done。外部执行超时或部分写入时暂停。

[返回系统设计](README.md) · [查阅脚本的参数和返回值](../scripts/README.md) · [后续评测方案](M5-evaluation.md)
