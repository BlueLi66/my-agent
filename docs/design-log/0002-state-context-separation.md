# 0002 State 与 Context 分离

- 状态：Accepted
- 日期：2026-11-30
- 相关：`src/my_agent/core/session.py`、`src/my_agent/core/context.py`、`docs/learncc_rebuild_design.md` 第 4.2 节

## 背景

会话历史同时服务于三个目的：记录事实、驱动模型请求和支撑崩溃恢复。M3/M4 引入 Todo 提醒、动态记忆和上下文压缩后，
如果这些机制直接改写 `Session.messages`，就会破坏历史、让恢复结果不可重复，并让 `system`/`tools` 前缀频繁变化，
使 Prompt Cache 失效。

## 约束

- `Session.messages` 是事实来源，只能追加。
- 请求级临时内容不得写回会话历史。
- 任何裁剪都不得拆散 `assistant(ToolCall)` 与紧随其后的 `tool(ToolResult)`。

## 考虑过的方案

1. **在原消息列表上原地压缩。** 参考项目 `s15` 的 `prepare_context()` 做法，但会让历史不可恢复，
   且压缩结果依赖执行顺序。❌
2. **把 Todo/记忆直接写进 system prompt 或消息历史。** 实现简单，但会污染历史并让每轮前缀不稳定。❌
3. **State 与 Context 分离。** `Session` 保存只追加的完整历史与扩展状态；`build_request()` 复制出
   `ModelRequest` 视图；临时内容放入 `injections`；压缩只修改视图。✅ 采用。

## 决策与代价

`Session.messages` 只追加；扩展私有状态放入 `Session.ext`，必须可 JSON 序列化；临时提醒、动态记忆和后台通知
通过 `ModelRequest.injections` 注入；请求组装时对消息块和工具 Schema 做深拷贝，保证扩展无法意外改写 State。

代价是每次请求会复制历史，且压缩扩展必须自己维护覆盖边界和持久化索引。收益是会话可确定性恢复、
Prompt Cache 前缀稳定，并且所有机制可以独立测试。

## 验证

- `tests/unit/test_context.py::test_request_owns_its_message_blocks_and_schemas`
- `tests/scenario/test_loop.py` 断言 `injections` 不会进入 `Session.messages`
- `tests/scenario/test_loop_boundaries.py` 断言截断重试不写入被丢弃的文本
