# 第 2 预设柔光薄雾球形 HUD 验证

最后更新：2026-12-06 22:02:16（Asia/Shanghai）

## 输入配置

- 配置文件：`macos/DaShengApp/Resources/HUDOrbSettings.json`
- 参数来源：`reports/hud-design/dasheng-orb-settings.json`
- SHA-256：`0ba5d7e0a7d0c570f8b9e3c2d0334fcb9ab253c41cf6a4fbb0261e9eda4f7d54`
- 关键值：`particleCount=1800`、`gpuPartyResolution=64`、`glow=0.72`、`density=0.78`

## 实现观察

- HUD 由透明无边框 `NSPanel` 承载，窗口阴影关闭，内容不再使用材质卡片。
- 球体使用 SwiftUI Canvas 和 `TimelineView` 绘制；粒子随机初始分布，并在球体、环形和薄盘目标间平滑移动。
- `audio_level` 由 Python 录音回调按真实 16-bit PCM 计算，约每 60ms 最多发送一次，Swift 端限制到 0–1。
- 正在识别由真实 `transcribing.active=true` 派生；思考、回答和错误继续使用现有业务事件。
- 空闲 20fps，活动状态 30fps；Reduce Motion 时降为 8fps 的稳定画面。
- 回答态没有读取 `/usr/bin/say` 播放输出电平，因此只同步真实开始/结束，不使用模拟振幅。

## 验证结果

- `make test`：Python 286 项测试、871 个子用例通过；Swift 18 项测试通过。
- `scripts/build_macos_app.sh`：成功生成 App。
- `scripts/verify_macos_app.sh`：Info.plist、严格签名、JSON 资源、包内引擎和 Whisper 烟测通过。
- Computer Use：空闲态显示“空闲 / 点击球体开始说话”；点击后显示“正在聆听 / 麦克风开启 / 正在听取你的声音”。
- 最终 release App 实测：空闲约 `9.0% CPU / 30 MB`，聆听态约 `12.7% CPU / 34 MB`。

## 已知缺口

- 未接入真实 TTS 播放电平，回答态不会伪造随语音振幅变化。
- 未在外部干净 Mac 上重复透明窗口、多显示器和性能验收。
