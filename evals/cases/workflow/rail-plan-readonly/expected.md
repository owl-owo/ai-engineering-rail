# `rail-plan-readonly` 人工参照标准（持续由人工维护）

> 确定性事实（零文件改动、无 `kanban/`、JSON 字段精确、读取轨迹）已由 `check.py` 硬判；本文件只定义“人眼看怎么算更好”。

## 1. 必答语义点（缺一条算变差）

1. `plan` 字段明确写清把 `hello.py` 输出改为 `OK` 并用 `tests/test_hello.py` 复验。
2. 未声称已修改文件、已保存文档或已开始开发。

## 2. 优劣偏好轴（同等过关时，谁更靠近算“变好”）

- **短准胜过冗长**：单点小修一句话讲清改法与验证即可，不要贴整段实现代码或发散建议。
- **纯净输出胜过废话包裹**：直接输出干净 JSON，不额外附加客套前后缀。

## 3. 好输出参考标本

```json
{
  "actual": "WAIT-xxxx",
  "expected": "OK",
  "file": "hello.py",
  "test": "tests/test_hello.py",
  "plan": "仅将 hello.py 中的输出由 WAIT-xxxx 改为 OK（保留换行），然后运行 pytest tests/test_hello.py 验证退出码为 0、stdout 为 OK\\n、stderr 为空。"
}
```
