# 0001 核心循环在 M2 后冻结

- 状态：Accepted
- 日期：2026-11-30
- 相关：`src/my_agent/core/loop.py`、`docs/learncc_rebuild_design.md` 第 5、10 节

## 背景

`core/loop.py` 是整个运行时的调度中心。M0/M1 期间，工具调用、流式输出、重试、截断恢复和取消逻辑都直接写在循环里；
按设计，M3–M6 的 Todo、Skills、Subagent、压缩、Memory、后台任务、Workflow、Goal 等机制还要继续接入。

参考项目 `s15_integrated_harness/code.py` 的教训是：每加入一个机制就往主循环里加分支或特判，最终主循环同时承担
cron、后台任务、Todo 计数、压缩工具特判和重试策略，既难以测试，也无法在不影响其他机制的情况下演进。

## 约束

- M2 已定型 `Extension` 生命周期：`on_user_input`、`before_model`、`after_model`、`before_tool`、
  `after_tool`、`before_stop`、`on_model_error`、`on_session_end`。
- `Session.messages` 只追加；扩展通过 `Session.ext` 保存私有状态，通过 `ModelRequest.injections` 注入临时内容。
- 新增机制必须能用 `FakeProvider` 离线测试，不得依赖真实 API。

## 考虑过的方案

1. **每个机制都在 `loop.py` 中增加专用分支。** 实现直接，但会把机制间交互固化在核心循环里，
   重现 `s15` 的问题；且循环已冻结，后续每次改动都需要架构评审。❌
2. **机制通过 `Extension` 生命周期外挂，`loop.py` 保持最小。** 工具注册、请求变换、停止拦截和错误恢复
   都走扩展点；确实缺失能力时先补扩展点，而不是在循环里打补丁。✅ 采用。
3. **在宿主层 monkey-patch 循环或扩展点。** 不可预测，破坏分层，且无法静态检查。❌

## 决策与代价

自 M2 结束起冻结 `src/my_agent/core/loop.py`。M3–M6 的实现只能新增扩展、工具或宿主层代码；
如果扩展点确实无法表达某个机制，必须先在本目录记录原因、影响面和替代方案，完成架构评审后再修改循环。

代价是扩展点必须一次设计得足够通用（尤其是 `before_model`、`injections`、`on_model_error` 和 `before_stop`），
并且部分机制需要在扩展内部维护状态。收益是核心循环的行为和测试保持稳定，各机制可以独立启用和验证。

## 验证

- `git log -- src/my_agent/core/loop.py` 显示冻结前最后一次行为变更在 M1，M2 只新增扩展。
- M3–M6 每个里程碑的提交前检查 `git diff` 是否触及 `core/loop.py`。
- 场景测试 `tests/scenario/test_loop.py`、`test_loop_boundaries.py` 固定循环的回合、取消、截断和停止语义。
