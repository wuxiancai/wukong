# 第 2 预设柔光薄雾球形 HUD 验证

最后更新：2026-12-06 23:47:45（Asia/Shanghai）

## 输入配置

- App 配置文件：`macos/DaShengApp/Resources/HUDOrbSettings.json`
- HTML 参考页：`reports/hud-design/ai-orb-replica.html`
- App 嵌入页：`macos/DaShengApp/Resources/HUDOrbWebView.html`
- 配置 SHA-256：`b8b225b8aeee07be1e20d98dca8e1853ff58575fea77bf9e2f8bc516c05528ac`
- 关键值：`particleCount=1800`、`gpuPartyResolution=64`、`intensity=0.13`、`glow=0.72`、`density=0.78`

## 实现观察

- HUD 由透明无边框 `NSPanel` 承载，窗口阴影关闭，内容不使用材质卡片。
- App 的 `WKWebView` 直接运行与 HTML 第 2 预设相同的 WebGL 渲染器，Swift 只注入版本化 JSON 和真实业务状态。
- SwiftUI 只提供与 WebGL 球体同径的深色圆形内部；底层直径固定为画面短边的 `0.54`，不再按状态放大，也不绘制额外外壳轮廓。
- `audio_level` 和 `audio_spectrum` 由 Python 录音回调按真实 PCM 计算，可驱动聆听态的粒子、低频、中频和高频响应。
- 正在识别由真实 `transcribing.active=true` 派生；思考、回答和错误继续使用现有业务事件。
- 回答态没有读取 `/usr/bin/say` 播放输出电平，因此只同步真实开始/结束，不使用模拟振幅。

## 验证结果

- `make test`：Python 287 项测试、871 个子用例通过；Swift 19 项测试通过。
- `scripts/build_macos_app.sh`：成功生成 App。
- `scripts/verify_macos_app.sh`：Info.plist、严格签名、JSON/HTML 资源、包内引擎和 Whisper 烟测通过。
- Computer Use：空闲态显示单一深蓝球体和“空闲 / 点击球体开始说话”；点击后显示单一球体、白色粒子环、“正在聆听 / 麦克风开启 / 正在听取你的声音”。
- 根因修复：旧的 SwiftUI 近似球体与 WebGL 球体叠加时，原生底层按状态使用 `0.73`、`0.79` 等不同直径，形成第二圈边缘和错误亮度；页面参数本身没有读错。
- `make package-local`：重新生成 `.build/local-dist/DaSheng-local.zip`，大小 `463,607,544` 字节，SHA-256 为 `7f4f9020ff11cd02466768c4a5dfdc47ed74bb81ba32d1988d36a4e2342f72a4`；ZIP 内 HUD JSON 与最终 App 的 SHA-256 均为 `b8b225b8aeee07be1e20d98dca8e1853ff58575fea77bf9e2f8bc516c05528ac`。

## 已知缺口

- 未接入真实 TTS 播放电平，回答态不会伪造随语音振幅变化。
- 未在外部干净 Mac 上重复透明窗口、多显示器和性能验收。
