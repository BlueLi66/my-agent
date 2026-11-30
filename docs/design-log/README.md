# 设计日志（Architecture Decision Records）

本目录记录 `my-agent` 中影响架构、接口或安全边界的决策，模板见
[`docs/learncc_rebuild_design.md`](../learncc_rebuild_design.md) 第 11 节。

约定：

- 编号一经分配不再复用；新决策使用下一个编号。
- 状态取 `Proposed`、`Accepted`、`Superseded` 或 `Rejected`。
- 变更既有决策时新增一篇 ADR，并在旧记录中标注被取代。
- **核心循环冻结**后若确实必须修改 `src/my_agent/core/loop.py`，先在本目录写清原因并完成架构评审，再动手。

`0001`–`0003` 是在 M2 收尾时补录的已实施决策，用于固化“为什么这样做”，日期为补录日期。

## 索引

| 编号 | 标题 | 状态 | 日期 |
| --- | --- | --- | --- |
| [0001](./0001-core-loop-freeze.md) | 核心循环在 M2 后冻结 | Accepted | 2026-11-30 |
| [0002](./0002-state-context-separation.md) | State 与 Context 分离 | Accepted | 2026-11-30 |
| [0003](./0003-noninteractive-approval-deny.md) | 非交互轮次默认拒绝审批请求 | Accepted | 2026-11-30 |
