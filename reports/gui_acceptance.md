# DaSheng Computer Use 界面验收

最后更新：2026-12-06 08:56:28（Asia/Shanghai）

## 环境

- macOS 26.5.1，Apple Silicon。
- 使用 Computer Use 绑定 bundle identifier `com.dasheng.voice-agent`。
- 测试对象为重新构建的 ad-hoc `DaSheng.app`。
- 测试前语言为简体中文、字号为标准。

## 已验证

### HUD

- HUD 可访问性树显示“空闲”、麦克风按钮“开始说话”和“按麦克风按钮开始说话”。
- HUD 截图正常显示状态、说明和麦克风图标，无裁切。
- 点击 HUD 的非按钮区域后，TextEdit 光标仍保持在原输入区。
- TextEdit 输入值从 `focus-before ` 连续变为 `focus-before focus-after focus-final`，证明 HUD 点击未接管键盘焦点。
- 点击“开始说话”后，HUD 进入“正在聆听 / 麦克风开启”，按钮变为“停止录音”。
- 在 DaSheng 本地接收 Esc 后，HUD 回到“空闲”，录制状态停止。
- TextEdit 全屏时 HUD 不再出现在 DaSheng 窗口中；退出全屏后 HUD 自动恢复“空闲”。

### 设置与权限

- 设置窗口正常显示 Runtime 和 Permissions。
- 启动 App 时未出现一次性权限弹窗。
- 已授权状态显示：
  - Microphone: Granted
  - Accessibility: Granted
  - Screen Recording: Granted
- Speech Recognition 和 Automation 显示按需申请，并提供 Request 与 System Settings 操作。
- 设置控件可访问名称和状态完整，顺序与视觉顺序一致。

### 双语与字号

- 简体中文和英文界面均可切换。
- 小、标准、大三档字号均可选择。
- English + Small、English + Standard、English + Large 的设置窗口截图均无文字重叠或按钮挤压。
- 英文 HUD 正确显示 `Idle` 和 `Press the microphone button to speak`。
- 英文历史窗口标题已修正为 `Session History`，正文为空状态完整。
- 测试结束后已恢复简体中文 + 标准字号。

### 历史

- 历史窗口可打开。
- 空状态正确显示图标、说明和“最多保留 100 条”的限制。
- 无历史时“清空历史”按钮禁用。

## 仍需人工或真实设备

- 真实麦克风说完整命令并检查转写质量。
- 系统权限的实际拒绝、授权和撤销流程。
- 系统设置深链跳转。
- VoiceOver 实际朗读内容与遍历顺序；本轮已检查 AX 标签和顺序。
- 多显示器、不同缩放和真实屏幕共享。
- 从其他 App 触发的全局 Option+Space；CUA 合成按键未证明其跨应用行为。
- Esc 的实际毫秒延迟。
- 历史面板在真实会话条目下的复制、重跑和删除。

