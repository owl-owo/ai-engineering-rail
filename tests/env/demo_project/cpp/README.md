# C++20 有界任务队列

按容量接受任务，取出时保持先进先出。零容量、空队列、溢出、释放后重用都有测试。

在本目录中执行以下命令。先将仓库的 `bin/` 加入 PATH，工具版本及隔离要求见[验收说明](../../../../doc/tests.md)。

```sh
cmake --version
make test
make check
make review
```

在临时副本中，把 [task_queue.hpp](src/task_queue.hpp) 的容量判定从 `>=` 改为 `>`，再运行 `make test`。预期编译成功，CTest 在[零容量用例](tests/queue_test.cpp)报告 `zero capacity`。还原条件后重新执行 `make test` 和 `make check`，确认恢复。
