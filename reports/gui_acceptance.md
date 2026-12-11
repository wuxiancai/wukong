# DaSheng Computer Use 界面验收

最后更新：2026-12-06 13:22:51（Asia/Shanghai）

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

### SP-17 最终验收

- 当前环境有两块未镜像显示器：主屏 `GX490WQR` 为 `5120×1440`、缩放 `1.0`；内建 Retina 屏为 `1440×900`、缩放 `2.0`。
- 将 HUD 实际移动到内建 Retina 屏后，窗口坐标为 `X=-901, Y=30`，状态、说明、麦克风按钮均完整显示且无重叠或裁切。
- 验证后把 HUD 恢复到主屏原位置 `X=3086, Y=30`。
- FaceTime 运行期间 HUD 自动隐藏；关闭“屏幕共享时自动隐藏 HUD”后 HUD 立即恢复，重新开启后再次隐藏。
- 开启系统“旁白”并启用旁白字幕面板，产品负责人实际听到朗读；验证后关闭旁白，恢复原系统状态。
- 从“正在聆听”按 Esc 到观察到“空闲”共 572 ms，包含 Computer Use 按键和 AX 状态读取开销。

### 设置与权限

- 设置窗口正常显示 Runtime 和 Permissions。
- 启动 App 时未出现一次性权限弹窗。
- 已授权状态显示：
  - Microphone: Granted
  - Accessibility: Granted
  - Screen Recording: Granted
- Speech Recognition 和 Automation 显示按需申请，并提供 Request 与 System Settings 操作。
- 设置控件可访问名称和状态完整，顺序与视觉顺序一致。
- 在 T79 最终构建上重新绑定 TCC：麦克风实际进入“正在聆听/麦克风开启”；辅助功能和屏幕录制移除旧条目、经 App 重新申请后重启检测，最终均显示“已授权”。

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
- 对真实条目点击“复制”后，系统剪贴板内容为“现在几点了”。
- 点击“重跑”后 HUD 显示“现在是 10:31”，历史新增对应记录。
- 经产品负责人确认后删除新增记录，历史条目从 3 条降为 2 条。

### 全局快捷键

- 原 `NSEvent.addGlobalMonitorForEvents` 实现无法接收其他 App 中的实体 `Option+Space`；临时授权“输入监控”后仍失败。
- 修复为 Carbon `RegisterEventHotKey`，撤销未采用的“输入监控”权限项。
- 产品负责人在 TextEdit 中真实按 `Option+Space`，DaSheng 成功进入录音并转写“读一下上一条回复、全读”，随后回到空闲。

### 执行卡片、确认与撤销

- 真实失败：确认卡片会在 `turn_completed` 后立即消失；已完成步骤被重复 `plan` 重置为“待执行”。
- 修复后从历史重跑“音量调到30%，锁屏”，确认卡片持续超过 3 秒。
- “设定音量”显示绿色“成功”和消息“音量 30%”；“电源与锁屏”保持“待确认”。
- 点击“取消任务”后系统未锁屏，任务回复说明第一步完成、后续步骤取消。
- 5 秒内出现“已执行，可撤销 / 撤销”，点击撤销后音量恢复到执行前状态。

### 语音识别与自动化权限

- 语音识别系统页初始显示 `DaSheng.app` 和 `DaShengBargeIn.app` 开启。
- 关闭两项并重启 App 后，DaSheng 权限页显示“已拒绝”且应用不崩溃。
- 最终 ad-hoc 重建后重新开启两项；打包内 `DaShengBargeIn.app` 直接启动返回 `{"ok":true,"on_device":true,"status":"ready"}`，证明语音识别与麦克风链路已恢复。
- 自动化系统页初始没有 DaSheng；通过 App 历史重跑“切换到访达”后新增 `DaSheng.app`。
- 展开 `DaSheng.app` 后开启 `访达.app` 子开关；最终重建后复查仍为开启，前台 App 实际切换验证通过。

### T51/T84 语音打断

- 最终代码在真实 TTS 朗读中连续 `4/4` 命中。
- 安静环境单说“停”返回 `{"detected": true, "phrase": "停"}`。
- 与 TTS 同时播放时，单说“停”也能停止；三轮长朗读整体耗时约 `16.33 s`、`14.68 s`、`16.63 s`。
- 按对齐提示音测得最佳 `cue-to-exit=2007.3 ms`，仍高于 PRD 的 `200 ms` 目标，因此只确认可用性，不宣称实时性能通过。

### T37 真实麦克风命令

- 第一次真实复测：“打开深色模式”和“打开浅色模式”命中；第三轮噪声转写进入 App 打开错误路径。
- 修复模式片段护栏后，15 秒真实录音得到“打开深声模式”，终端显示“ASR候选纠正：打开深色模式（低置信）”，要求重说，未打开 App、未进入 LLM。

## 仍需人工或真实设备

- 产品负责人决定接受约 2 秒的打断降级，或批准 AEC/真正流式 ASR 核心改造。
- 外部干净 Mac、新用户账户和系统升级后的安装、渐进授权、真实麦克风与权限撤销验收。

