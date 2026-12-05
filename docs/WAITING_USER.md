# 等待产品负责人处理

最后更新：2026-12-06 04:00:47（Asia/Shanghai）

本文只列仍需产品负责人处理、真实设备验收或外部条件的条目。已完成能力记录在 [TASKS.md](TASKS.md)，不保留在本清单中。识别成功不等于执行授权；未接入执行的意图会在语音会话中明确提示“只完成识别”。

## T64 最小外壳现场验收

当前执行环境的 Computer Use 两次超时，无法自动检查菜单栏和 HUD 画面；真实麦克风录入也需要产品负责人实际说话。代码构建、协议和文本注入闭环已通过。

请在方便时执行：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong/macos/DaShengApp
DASHENG_ENGINE_DISABLE_SPEECH=1 swift run DaShengApp
```

验收内容：

1. 菜单栏出现 DaSheng 波形图标。
2. 屏幕顶部出现无焦点 HUD。
3. 点击 HUD 麦克风后说一句“现在几点”，停止录音。
4. HUD 依次显示聆听、处理、最终转写和助手回复。
5. 说“退出对话”后下一轮不会继续执行。

完成后请告知实际结果；在此之前 T64 的自动证据有效，但真实麦克风与屏幕显示不作为已通过现场验收。

## T65 HUD 与 SP-17 现场验收

Computer Use 连续三次超时，当前只能自动确认窗口样式和快捷键映射。请在方便时启动开发版外壳，并在真实桌面中检查：

1. 在 VS Code 光标处打字时显示 HUD，焦点和光标完全不变。
2. 全屏视频、Xcode 全屏和 Keynote 演示时 HUD 的显示或降级符合预期。
3. 多显示器、不同缩放和深浅背景下的文字不重叠、不截断。
4. 开启会议软件或屏幕共享时 HUD 自动隐藏；关闭开关后 HUD 保留。
5. VoiceOver 能读完状态、转写、回复和麦克风指示。
6. 按 Esc 后 200ms 内回到 Idle，且不再执行未完成动作。

实际结果未确认前，SP-17 的目标指标不能宣称通过。

## T37 ASR 真实麦克风复测

在产品负责人实际运行以下语音命令后，才能把 T37 标记为 `PASSED` 并创建 `task-t37-asr-command-correction`：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
python main.py
```

依次说：

1. “打开深色模式”
2. “打开浅色模式”
3. “打开生声模式”

预期：

- 前两条保持精确意图 `sys.appearance.toggle`。
- “生声模式”显示 `ASR候选纠正：打开深色模式（低置信）`，要求重复，不尝试打开 App，不调用 LLM。
- `tail -n 20 reports/asr_observations.jsonl` 只出现命令记录；密码、密钥、普通私聊、口述和引用语句不应出现。

## Top 50 等待项

| Top 50 | 能力 | 需要用户处理的事项 | 解锁条件 |
|---:|---|---|---|
| 45 | `agent.stop` | T51 已实现流式接口与 Apple Speech 本地监听；真实检测一次成功但延迟约 21 秒，后续未稳定命中 | 需要可靠 AEC、独立麦克风或真正流式 ASR 后复测 |

## 明确排除项

私有 API、网络/蓝牙切换、电源、Shell、批量文件写入和删除类能力不在等待清单中；Accessibility、Automation、屏幕录制和 OCR 已按 T38–T41 授权完成安全子集，Top 20 App 覆盖与性能目标仍属于后续验证；详细原因见 [SAFE-FEATURE-BACKLOG.md](SAFE-FEATURE-BACKLOG.md)。
