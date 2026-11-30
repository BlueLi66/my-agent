# 0003 非交互轮次默认拒绝审批请求

- 状态：Accepted
- 日期：2026-11-30
- 相关：`src/my_agent/core/hooks.py`、`src/my_agent/cli/approval.py`、`docs/learncc_rebuild_design.md` 第 7 节

## 背景

M2 的审批流程允许扩展返回 `Ask`，由 `ApprovalBroker` 询问用户。M5/M6 会引入后台 Bash、Cron 唤醒和
Teammate 收件箱等非交互轮次；这些轮次没有终端，或与前台输入共享同一个 `stdin`。

## 约束

- 后台/定时轮次不能抢占终端输入，也不能在无人的情况下默认放行写文件或执行命令。
- 硬拒绝词表（如 `sudo`、`mkfs`、递归删除根目录）在任何轮次都必须生效。
- 同一进程内多个会话并发时，审批状态不能互相串扰。

## 考虑过的方案

1. **非交互轮次也弹出审批提示。** 会阻塞后台任务、抢占 `stdin`，在无终端时甚至直接挂起。❌
2. **非交互轮次默认放行 `Ask`。** 把危险操作暴露给无人值守的自动流程，违背权限闸门的设计目标。❌
3. **非交互轮次把 `Ask` 视为 `Deny`，并返回可读原因；需要写/执行的后台任务必须事先获得会话授权。** ✅ 采用。

## 决策与代价

`HookDispatcher.before_tool` 在 `ctx.is_interactive is False` 时，对任何 `Ask` 直接返回
`Deny("Tool approval requires an interactive run.")`，不调用 `ApprovalBroker`；`TerminalApprovalBroker` 也做同样的
防御性检查。硬拒绝词表和路径边界在更早的闸门执行，仍会优先拒绝。

代价是非交互任务无法临时询问用户：调用方需要预先配置允许规则，或在交互轮次中授予 `allow_session`。
收益是后台任务不会死锁、不会偷用终端，也不会在无人确认时执行需要审批的操作。

## 验证

- `tests/scenario/test_permissions_and_hooks.py::test_noninteractive_run_does_not_call_broker_or_execute_ask`
- `tests/unit/test_cli_approval.py::test_terminal_broker_can_decline_without_reading_input`
- `tests/unit/test_permission.py` 覆盖硬拒绝/路径拒绝先于会话授权
