# AppleEvents Automation 权限 Spike 报告

- 授权完成时间：2026-12-06 00:17:12（Asia/Shanghai）
- 环境：macOS 26.5.1、arm64、Swift 6.3.3、Python 3.12.14
- 目标：Finder（`/System/Library/CoreServices/Finder.app`）
- 当前结论：Finder Automation 授权、首次激活和后续静默调用均通过；`app.switch` 已接入主流程。

## 已实现

- Swift helper 使用 `AEDeterminePermissionToAutomateTarget` 做无弹窗预检，不调用 AppleScript 或 System Events。
- 通过目标 App 的 PID 构造 `NSAppleEventDescriptor`，只发送 `misc/actv` 激活事件。
- 发送前重新检查 Automation 权限；目标 App 未运行时直接返回，不自动启动。
- 权限拒绝、尚未授权、目标未运行、事件发送失败均有稳定错误码和中文降级路径。
- 自动回归覆盖权限缺失、目标未运行、执行后撤销、方向切换不接管、成功激活参数和主链路分流；`tests/test_permissions.py` 21 项通过。

## 首次预检

```bash
.venv/bin/python spikes/permission_spike.py automation
```

输出：

```json
{
  "preflight": {
    "bundle_id": "com.apple.finder",
    "ok": true,
    "permission": "requires_consent",
    "running": true,
    "status": -1744
  },
  "frontmost_before": {
    "app": "ChatGPT",
    "bundle_id": "com.openai.codex"
  },
  "activation_attempted": false
}
```

`-1744` 是 `errAEEventWouldRequireUserConsent`。预检使用 `askUserIfNeeded=false`，因此没有提前显示系统弹窗，也没有向 Finder 发送事件。

## 授权与激活结果

产品负责人确认可以弹窗后执行：

```bash
.venv/bin/python spikes/permission_spike.py automation --prompt
```

macOS 授权弹窗出现并选择“允许”后，结果：

- 首次调用 `activation_attempted=true`，`active=true`。
- 前台 App 从 ChatGPT 变为访达。
- Finder PID 为 `473`。
- 包含首次授权交互的完整耗时 `6710.69 ms`。

随后执行无 `--prompt` 的复测：

- 预检返回 `permission=allowed`、`status=0`。
- 无系统弹窗。
- Finder 激活成功并重新成为前台 App。
- 后续激活耗时 `183.47 ms`。

通过真实意图槽位调用：

```bash
.venv/bin/python - <<'PY'
from intent_matcher import match_intent
from permissions import handle_automation_command
print(handle_automation_command(match_intent("切到访达")))
PY
```

结果为 `已切换到 Finder`，未进入 LLM。

## 权限撤销

真实 TCC 撤销没有在本轮自动执行，因为关闭已授予的自动化权限属于用户安全设置变更。自动回归使用“首次成功、下一次返回 `AUTOMATION_PERMISSION_DENIED`”验证程序每次操作都重新检查权限、不缓存授权状态，并把拒绝转换为中文降级提示。
