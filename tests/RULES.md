# 测试规范

## 选择测试范围

| 在仓库根目录执行 | 实际运行 | 使用模型 |
| --- | --- | --- |
| `make test` 或 `make test TEST=cases` | 仅 [cases/](cases/) | 否 |
| `make test TEST=ci` | 仅 [ci/](ci/)，使用临时 Git 历史和模拟 GitHub 接口 | 否 |
| `make test TEST=agent` | [Codex 真实会话](agent/run.py) | 是 |
| `make test TEST=all` | 依次执行以上三组，任一失败或未完成都返回非零 | 是 |

`TEST` 只接受表中四种取值。默认 pytest 只收集 cases。全量指三个可运行的测试组。需要人工交互的[对照场景](agent/scenarios.md)和三种语言的独立演练另行取证。

## 本地隔离

- 在独立临时副本中准备 Python 3.12、uv、Git、Make，执行 `uv sync --frozen`。自动化测试、安装和门禁用 Codex 原生 `workspace-write` 沙箱。每个独立组分别设置项目、HOME 和 CODEX_HOME。
- 先确认项目内的读写符合授权、越界写入被拒、隐藏标记与其他组的材料不可读。不符合时停止该组，调整权限后重新建组。禁止用沙箱外的结果代替。
- 只在无远端的临时 Git 仓库演练提交。不要在日常目录安装或改写个人配置。记录版本、命令、退出码、工具调用、文件差异和证据位置。分别记录预期红灯、失败、未完成和通过。

## 自动化测试

- cases 的页面回归使用 Node 24 和 npm，无需安装演练项目依赖。按名称筛选可用 `uv run python -m pytest tests/cases -k m3_04`。ci 还需要 Bash 和 jq。两组均不得启动模型。
- [工作流](../.github/workflows/ci.yml)通过 [check_all.sh](../scripts/checks/check_all.sh) 执行六项门禁。第五步检查整个 tests 的差异，普通[迁移授权](../doc/release.md#migration)不能放行 ci 下的断言删除或任何新增跳过。第六步只运行 `uv run python -m pytest tests/cases`。
- 新增自动化用例按职责放到 cases 或 ci。专用夹具在各自的 conftest.py 注册，环境放在各自的 env 下。旧测试调整须明确授权并保留覆盖，不得削弱断言或跳过失败用例。

## Agent 行为测试

在临时副本中从宿主启动 agent 入口，由入口为每个会话创建原生沙箱。需要支持具名权限配置的 Codex CLI 和有效登录，会消耗模型额度。每组仅提供题面、示例文件、全局契约和指定 Skill。受测工具禁网，不得提供评分材料、无关项目或业务凭据。

- **只读规划**。在 Python 示例中随机注入错误输出。使用 rail-run 核对现状、预期、修复对象和回归文件，检查会话工具证据及项目内容未变。
- **授权修复**。在独立副本中使用 rail-fix-bug 修正随机错误输出。核对修复前后证据、源文件和原测试，仅允许目标字符串改变。
- 保留入口打印的本地日志。模型自述、进程退出成功都不能单独证明通过。权限、额度、工具或可判定证据不足时记未完成并返回非零。自动门禁、可执行会话与人工评审分别记录。
- 多轮授权、换会话恢复和扩展能力对照按[场景表](agent/scenarios.md)验收。只读调查用 `read-only`。写入用 `workspace-write`。只传题面，不传判据，恢复时仅保留业务现场。混合场景须两类证据都齐全。
- [独立演练项目](agent/projects/)单独复制后按各自说明准备依赖。C++ 需要 C++20、CMake、CTest 和 Clang 工具。TypeScript 在项目副本内执行 `npm ci`。
