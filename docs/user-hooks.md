# 用户 Hook 配置（M2）

`UserHooksExtension` 让工作区通过外部脚本介入 Agent 生命周期，对应参考项目的 `s04`。
本页是面向使用者的配置说明；实现位于 `src/my_agent/extensions/user_hooks.py`。

## 配置文件

在启动目录（`-C/--workdir`）下创建 `.my-agent/hooks.yaml`、`.my-agent/hooks.yml` 或
`.my-agent/hooks.json`，按 `hooks.yaml` → `hooks.yml` → `hooks.json` 的顺序取第一个存在的文件。
文件使用 UTF-8（兼容 BOM）；YAML 用 `yaml.safe_load` 解析，JSON 用标准库解析。

配置是一个“事件 → 脚本列表”的映射；也可以包一层顶层 `hooks:`：

```yaml
hooks:
  UserPromptSubmit:
    - command: python .my-agent/hooks/prompt.py
  PreToolUse:
    - command: python .my-agent/hooks/guard.py
      matcher: "write_*"
      timeout_s: 5
  PostToolUse:
    - command: python .my-agent/hooks/log.py
  Stop:
    - command: python .my-agent/hooks/stop.py
```

每个条目只接受三个键：

| 键 | 必填 | 说明 |
| --- | --- | --- |
| `command` | 是 | 交给 `cmd.exe`（Windows）或 `sh`（POSIX）执行的命令，工作目录固定为启动目录 |
| `timeout_s` | 否 | 正数，默认 `10`；超时会终止脚本及其子进程 |
| `matcher` | 否 | 工具名 glob（大小写敏感，`fnmatchcase` 语义），仅 `PreToolUse` / `PostToolUse` 可用 |

支持的事件名严格为 `UserPromptSubmit`、`PreToolUse`、`PostToolUse`、`Stop`；其他事件或非法字段会
在启动时抛出 `HookConfigError`，CLI 直接报错退出。

## 输入与输出协议

所有脚本都会从标准输入收到一个 UTF-8 JSON 对象，公共字段为：

```json
{
  "event": "PreToolUse",
  "session_id": "…",
  "turn": 0,
  "workdir": "/path/to/workspace"
}
```

各事件追加的字段：

| 事件 | 追加字段 |
| --- | --- |
| `UserPromptSubmit` | `text`：用户原始输入 |
| `PreToolUse` | `tool_call`：`{"id", "name", "args"}` |
| `PostToolUse` | `tool_call` 与 `tool_result`：`{"call_id", "content", "is_error"}` |
| `Stop` | `text`：模型最终文本；`stop_reason` |

脚本正常退出（退出码 0）后，标准输出可以是 JSON 对象；不是以 `{` 开头时按“无操作”处理。
`PostToolUse` 的输出会被忽略。

### `UserPromptSubmit`

```json
{"text": "改写后的输入"}
```

```json
{"reply": "直接回复用户，跳过模型调用"}
```

`text` 会沿 Hook 链继续传递；任一脚本返回 `reply` 则立即结束本轮，不调用模型。

### `PreToolUse`

```json
{"decision": "allow"}
```

```json
{"decision": "deny", "reason": "禁止写入生成目录"}
```

`decision` 缺省为 `allow`，只接受 `allow` / `deny`。

### `Stop`

```json
{"action": "continue", "message": "还有未完成的检查，请继续"}
```

```json
{"action": "defer"}
```

`action` 缺省为 `allow`，可取 `allow` / `continue` / `defer`。`continue` 会把 `message` 作为新用户消息
追加后继续循环；`defer` 结束本轮但把会话标记为等待宿主唤醒。

## 失败语义

| 场景 | 行为 |
| --- | --- |
| `UserPromptSubmit` 脚本超时/非零退出/输出非法 | 拦截型，fail-closed：本轮返回 “Input blocked …”，不调用模型 |
| `PreToolUse` 脚本超时/非零退出/非法 decision | 拦截型，fail-closed：工具被拒绝，错误作为工具结果返回模型 |
| `Stop` 脚本超时/非零退出/非法 action | 拦截型，fail-closed：本轮以 `deferred` 结束 |
| `PostToolUse` 脚本失败 | 观察型，fail-open：记录 `HookError`，保留原工具结果继续 |
| 脚本超时 | 终止脚本子进程，并抛出包含 `timed out after …` 的错误 |

## 安全提示

Hook 脚本以运行 Agent 的用户身份执行，拥有与 Agent 相同的文件与命令权限；`workdir` 只是工作目录，
**不是沙箱**。Hook 脚本本身不经过 `PermissionExtension` 的工具审批，因此启用一个 Hook 等同于允许该脚本
直接执行命令。只应在可信的工作区启用 Hook，并避免在 Hook 中读取或打印密钥。
