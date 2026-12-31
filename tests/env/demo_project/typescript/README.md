# TypeScript 任务状态机

验证输入与状态迁移。禁止阻塞卡直接启动，必须先明确重置。

在本目录中执行以下命令。先将仓库的 `bin/` 加入 PATH，工具版本及隔离要求见[验收说明](../../../../doc/tests.md)。

```sh
npm ci
make build test
make check
make review
```

在两个独立的临时副本里修改 [task.ts](src/task.ts)。第一份让 `block` 返回未声明的状态，预期 `make build` 报类型错误。第二份让它返回合法但错误的 `todo`，预期类型检查通过，`make test` 在[阻塞与重置用例](tests/task.test.ts)失败。还原后重新运行 `make build test` 和 `make check`。
