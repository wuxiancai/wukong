# 等待产品负责人处理

最后更新：2026-12-06 08:56:28（Asia/Shanghai）

本文只列仍需产品负责人处理、真实设备验收或外部条件的条目。已完成能力记录在 [TASKS.md](TASKS.md)，不保留在本清单中。识别成功不等于执行授权；未接入执行的意图会在语音会话中明确提示“只完成识别”。

## T69 Developer ID 签名与公证

当前 Keychain 只有 Apple Development 证书，没有 `Developer ID Application`。需要产品负责人：

1. 安装有效的 Developer ID Application 证书。
2. 在 Keychain 配置 notarytool profile，例如 `dasheng-notary`。
3. 不要把 Apple ID 密码或 App 专用密码发到聊天、文档或 Git。

完成后执行：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
DASHENG_CODESIGN_IDENTITY="Developer ID Application: 姓名 (TEAMID)" \
DASHENG_NOTARY_PROFILE="dasheng-notary" \
    scripts/notarize_macos_app.sh
```

预期：DMG 生成，notarytool 返回 Accepted，staple 和 spctl 通过。

## T70 干净 Mac 最终验收

T69 公证通过后，需要在一个未安装 Xcode、未登录开发者账号的新用户账户或外部干净 Mac 上：

1. 安装 DMG 中的 DaSheng。
2. 确认 Gatekeeper 正常放行。
3. 真实麦克风完成“现在几点了”。
4. 按需授予 Accessibility、Automation 和 Screen Recording。
5. 撤销权限后确认应用不崩溃。
6. 重启、卸载并检查本地数据清理。

这是发布测试版前的硬门槛，不能由当前开发账户的 ad-hoc 运行代替。

## T64 最小外壳现场验收

Computer Use 已验证 HUD、麦克风按钮状态切换和本地 Esc 中止。仍需真实麦克风说完整命令，并确认菜单栏波形图标在真实菜单栏中的视觉状态。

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

完成后请告知实际结果；在此之前不宣称真实语音闭环与菜单栏图标现场验收通过。

## T65 HUD 与 SP-17 现场验收

Computer Use 已验证 HUD 点击不抢 TextEdit 焦点、全屏时隐藏并在退出全屏后恢复、本地 Esc 回到空闲。仍需检查：

1. 多显示器、不同缩放和深浅背景下的文字不重叠、不截断。
2. 真实会议软件或屏幕共享时 HUD 自动隐藏；关闭开关后 HUD 保留。
3. VoiceOver 实际朗读状态、转写、回复和麦克风指示。
4. Esc 从按键到 Idle 的实际毫秒延迟。
5. 从其他 App 触发全局 Option+Space；CUA 合成按键未证明其跨应用行为。

实际结果未确认前，SP-17 的目标指标不能宣称通过。

## T66 权限页现场验收

Computer Use 已验证启动无一次性权限弹窗、权限状态和按需申请/系统设置入口。仍需产品负责人：

1. 实际点击“申请”并确认只触发对应权限。
2. 检查系统设置深链。
3. 在系统设置撤销权限后重新检测，确认状态更新且应用不崩溃。

权限实际授予或撤销必须由你在系统界面完成。确认前不宣称干净权限流程通过。

## T67 卡片、历史与设置现场验收

请在开发版外壳中完成一次多步任务和一次高风险确认，检查：

1. 每个动作显示待执行、进行中、成功、失败或待确认状态。
2. 确认卡片清楚显示步骤和原因，取消按钮不会继续执行。
3. 可逆动作完成后 5 秒内出现撤销入口。
4. “打开历史”能看到转写、意图、结果和耗时；复制、重跑、删除可用。
5. 历史窗口重启后仍保留最近记录。
6. 系统音量、静音和 HUD 自动隐藏设置可操作。

当前语速滑块只保存偏好，正式变速仍依赖 T57 核心语音任务。

## T72 双语、字号与 VoiceOver 现场验收

Computer Use 已验证 English + Small/Standard/Large 设置页无重叠，英文 HUD 和 `Session History` 标题正常，切换后 HUD 点击仍不抢焦点。仍需：

1. 真实重启后的语言和字号持久化外观确认。
2. VoiceOver 按视觉顺序实际朗读状态、按钮、权限项和历史操作。
3. 中文 HUD、历史在 Small/Standard/Large 下的现场无截断检查。

当前自动测试只证明偏好、文本映射和窗口属性；真实视觉与 VoiceOver 仍需现场确认。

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
