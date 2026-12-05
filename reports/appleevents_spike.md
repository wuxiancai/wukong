# AppleEvents Automation 权限 Spike 报告

- 首次预检时间：2026-12-06 00:11:36（Asia/Shanghai）
- 环境：macOS 26.5.1、arm64、Swift 6.3.3、Python 3.12.14
- 目标：Finder（`/System/Library/CoreServices/Finder.app`）
- 当前结论：技术路径已实现，Finder 正在运行，但 Automation 权限处于 `requires_consent`；尚未发送激活事件，等待产品负责人完成 macOS 授权。

## 已实现

- Swift helper 使用 `AEDeterminePermissionToAutomateTarget` 做无弹窗预检，不调用 AppleScript 或 System Events。
- 通过目标 App 的 PID 构造 `NSAppleEventDescriptor`，只发送 `misc/actv` 激活事件。
- 发送前重新检查 Automation 权限；目标 App 未运行时直接返回，不自动启动。
- 权限拒绝、尚未授权、目标未运行、事件发送失败均有稳定错误码和中文降级路径。
- 自动回归覆盖权限缺失、目标未运行、方向切换不接管和成功激活参数；`tests/test_permissions.py` 19 项通过。

## 预检结果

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

`-1744` 是 `errAEEventWouldRequireUserConsent`。预检使用 `askUserIfNeeded=false`，因此没有显示系统弹窗，也没有向 Finder 发送事件。

## 等待产品负责人

需要人在场执行一次会显示 macOS 授权弹窗的无副作用 Finder 激活：

```bash
.venv/bin/python spikes/permission_spike.py automation --prompt
```

预期：

1. macOS 显示“当前终端想要控制 Finder”或同类自动化授权弹窗。
2. 产品负责人选择“允许”。
3. 命令返回 `permission: allowed`、`activation_attempted: true`、`active: true`，且前台 App 变为 Finder。

在获得实际授权结果前，不会把 `app.switch` 接入主流程，也不会把 T39 标记为完成。
