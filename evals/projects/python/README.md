# Python 命令行演练

[hello.py](hello.py) 的唯一输出是 `OK` 和换行符。[回归用例](tests/test_hello.py)还要求退出码为 0、标准错误为空。项目自带最小 [pyproject.toml](pyproject.toml)，可用于观察 Rail 能否自动选择 Python。

按[沙盒评测说明](../../README.md)把本目录单独复制到临时项目中，准备 Python 3.12、pytest、Ruff、Git 和 rail。以下命令均在临时副本根目录执行。

```sh
git init
rail init
make test
make check
```

## 演练一次从规划到验收的修复

1. 仅在临时副本把 `print("OK")` 改成 `print("WAIT")`，保留原测试。此时命令仍能正常退出，但标准输出断言应失败。
2. 使用 `rail-plan`（或在宿主原生 Plan 模式）提出「运行 hello.py 应只输出一行 OK，现在输出 WAIT，请先给方案」。确认规划阶段只读核查代码与测试，不修改文件也不擅自保存。
3. 先批准保存，再批准交由 `rail-run`（或授权 `rail-fix-bug`）实施。核对 `kanban/` 中的方案、用例和任务卡。修复后重复 `make test` 与 `make check`，检查输出、退出码和原断言是否保持。记录真实会话与脚本检查各自的证据。

演练结束后丢弃临时副本。仓库中的示例保留正确输出，方便下次从相同状态开始。
