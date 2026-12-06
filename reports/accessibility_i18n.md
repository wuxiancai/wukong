# DaSheng 界面双语与可访问性验证

最后更新：2026-12-06 04:30:11（Asia/Shanghai）

## 已实现

- 简体中文与英文界面可切换并持久化。
- 首次启动按系统首选语言选择中文或英文。
- 字号支持小、标准、大三档并持久化。
- 菜单栏、HUD、权限页、设置和历史窗口使用同一语言与字号偏好。
- 状态同时使用图标、文字和颜色，不只依赖颜色。
- 关键按钮具有帮助文本或可访问标签。
- HUD 仍保持非激活面板，不因语言和字号切换获取键盘焦点。

## 自动测试

命令：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong/macos/DaShengApp
swift test
```

结果：

- 12 项 Swift 测试通过。
- 语言与字号偏好可写入并重新加载。
- 中英文状态标题、权限说明和设置 URL 完整。
- HUD borderless/nonactivating 和不抢焦点属性保持通过。

## Computer Use 现场确认

- English + Small、Standard、Large 设置页均无重叠或按钮挤压。
- 英文 HUD 正确显示 `Idle` 与 `Press the microphone button to speak`。
- 英文历史窗口标题为 `Session History`，空状态完整。
- 切换语言和字号后，点击 HUD 未抢走 TextEdit 焦点。

完整观察见 [GUI 验收](gui_acceptance.md)。

## 尚未现场确认

- VoiceOver 实际朗读内容和遍历顺序。
- 中文 Small/Standard/Large 下 HUD 和历史的完整现场检查。
- 真实重启后语言与字号的视觉恢复。

