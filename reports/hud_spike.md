# DaSheng HUD 与 SP-17 验证

最后更新：2026-12-06 03:59:32（Asia/Shanghai）

## 实现

- 使用 `NSPanel`、`.borderless` 和 `.nonactivatingPanel`。
- HUD 使用 `HUDWindow` 覆写 `canBecomeKey=false`、`canBecomeMain=false`。
- 使用 `orderFrontRegardless()` 显示，不调用 `makeKeyAndOrderFront()`。
- HUD 加入所有 Spaces，并设置 `.fullScreenAuxiliary`。
- 可拖动，位置写入 `UserDefaults`。
- `Esc` 和 `⌥Space` 通过本地/全局键盘监听映射。
- 全屏窗口使用 CoreGraphics 窗口边界检测；会议类 App 使用受限名称识别。
- 屏幕共享自动隐藏可关闭，菜单栏提供手动开关。

## 自动证据

命令：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong/macos/DaShengApp
swift test
```

结果：

- 6 项 Swift 测试通过。
- HUD 面板 style mask 同时包含 borderless 和 nonactivatingPanel。
- `canBecomeKey` 和 `canBecomeMain` 均为 false。
- collection behavior 包含 fullScreenAuxiliary。
- Esc 映射为 abort；Option+Space 映射为开始/停止录音。
- 关闭自动隐藏时检测器返回 false。

## 尚未完成的现场指标

- 在 VS Code 输入过程中显示 HUD，确认键盘焦点和光标保持 100%。
- 全屏视频、Xcode 和 Keynote 上的覆盖行为。
- 多显示器与缩放。
- ScreenCaptureKit/会议软件屏幕共享的真实隐藏行为。
- VoiceOver 遍历和完整键盘路径。
- Esc 从按键到 Idle 的实际延迟。

这些项目需要真实 GUI 和产品负责人现场观察。当前 Computer Use 连续三次超时，不能把自动样式检查冒充现场验收。

## 已知限制

屏幕共享检测不是系统级权威状态。目前只识别全屏窗口和常见会议应用名称，无法保证覆盖所有共享方式。因此产品保留“屏幕共享时保留 HUD”的手动开关；若现场测试发现自动隐藏误判，按 SP-17 Plan B 降级为菜单栏状态加手动开关。

