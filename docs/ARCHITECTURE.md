# DaSheng macOS App 架构

最后更新：2026-12-07 16:42:49（Asia/Shanghai）

## 目标与边界

采用已批准方案 A：SwiftUI/AppKit 负责 macOS 应用生命周期、菜单栏、HUD、权限页、确认卡片、历史和设置；现有 Python 代码继续负责语音、意图、编排和受控执行。

应用不是 App Store 版本，不启用 App Sandbox。主程序和所有嵌套可执行组件启用 Hardened Runtime。现有意图、路由、权限判定、风险分级和工具执行逻辑保持原行为；本次只增加进程、事件、资源路径和界面适配层。

保留终端入口，便于故障隔离和回归。GUI 故障不能阻止开发者直接运行现有 `main.py`。

## 进程模型

```text
DaSheng.app
├── SwiftUI/AppKit 主进程
│   ├── AppDelegate / MenuBarExtra
│   ├── NSPanel HUD
│   │   ├── HUDOrbView / WKWebView + WebGL
│   │   └── HUDOrbSettings.json
│   ├── 设置与历史窗口
│   └── EngineClient
└── Python headless engine 子进程
    ├── app_engine.py
    ├── main.py 及其现有模块
    ├── whisper-cli 与动态库
    ├── ggml-small.bin
    └── 权限、语音和 AX helpers
```

Swift 主进程是唯一应用入口和 TCC 权限归属主体。Python engine 使用标准输入和标准输出上的换行分隔 JSON（NDJSON）通信。协议不开放 TCP/UDP 端口，不使用本地 HTTP 服务。

engine 崩溃或管道断开时，主进程停止音频、关闭确认状态并显示可恢复错误；用户可以重新启动 engine。退出主进程时必须终止 engine、朗读子进程和全部 helper，避免孤儿进程。

## NDJSON 协议

客户端命令：

```json
{"id":"c1","type":"start_recording"}
{"id":"c2","type":"stop_recording"}
{"id":"c3","type":"submit_text","text":"现在几点"}
{"id":"c4","type":"set_muted","value":true}
{"id":"c5","type":"set_speech_rate","value":1.0}
{"id":"c6","type":"pause_microphone","seconds":900}
{"id":"c7","type":"shutdown"}
{"id":"c8","type":"confirm_execution","index":2,"token":"opaque-one-time-token"}
{"id":"c9","type":"resume_microphone"}
{"id":"c10","type":"rerun_text","text":"音量调到30%，锁屏"}
{"id":"c11","type":"get_privacy_stats"}
{"id":"c12","type":"clear_privacy_usage"}
```

engine 事件：

```json
{"type":"engine_ready","version":"0.1.0"}
{"type":"state","value":"idle"}
{"type":"recording","active":true}
{"type":"audio_level","level":0.42}
{"type":"transcribing","active":true}
{"type":"transcript","text":"打开终端","final":true}
{"type":"assistant_reply","text":"已打开 Terminal"}
{"type":"action_started","index":1,"description":"打开 Terminal","status":"running"}
{"type":"action_finished","index":1,"status":"success","message":"已打开"}
{"type":"confirmation_required","index":2,"risk":"R3","token":"opaque-one-time-token","summary":"目标=备忘录","message":"第 2 步需要确认"}
{"type":"safety_blocked","reason":"secure_input","message":"检测到安全输入，已暂停麦克风与听写"}
{"type":"privacy_stats","privacy_total":3,"privacy_days":7,"privacy_categories":{"conversation":2,"screen_context":1},"privacy_bytes":120,"privacy_action_audit_bytes":17,"privacy_risk_audit_bytes":23}
{"type":"undo_available","label":"最近编排"}
{"type":"error","code":"ENGINE_ERROR","message":"..."}
```

协议规则：

- 每行必须是完整 UTF-8 JSON 对象。
- `id` 只用于请求关联；事件允许没有 `id`。
- 未知事件由客户端忽略并记录本地诊断，未知命令由 engine 返回错误事件。
- 单次录音的麦克风预检失败时，引擎仅发出 `microphone_unavailable`（缺默认设备／暂不能确认），不发送设备细节，不启动录音；界面保持真实状态，可检查输入设备后主动重试，不自动更换设备。
- `confirm_execution` 只接受当前 `confirmation_required` 返回的步骤号和一次性 token；它是 GUI 确认通道。实时麦克风语音可以单独确认 `sys.power` 的 R3 锁屏步骤，不携带 GUI 授权；终端文本和历史重跑不能代替实时语音。
- `rerun_text` 表示历史重跑开始新的用户回合；engine 先清除上一轮待确认或待澄清编排，再按普通文本来源处理新命令。该命令不携带 GUI 来源、步骤号或 token，不能确认 R3 操作；R3 锁屏仍须来自实时麦克风。
- engine 在开始录音、文本注入、GUI 确认和录音过程中检查屏幕锁定与 `IsSecureEventInputEnabled()`；任一状态不安全时停止采集并发送 `safety_blocked`。
- 安全状态恢复后仍需显式 `resume_microphone`；状态仍不安全时恢复命令被拒绝。
- 转写暂时只在完成后发送 `final:true`；协议保留 `final:false`，供后续流式后端使用，但当前不得伪造 partial 结果。
- `plan_stopped` 表示引擎已结束该计划且不是成功完成；HUD 只关闭待确认卡片、取消尚未开始的步骤，保留已派发、已完成和撤销状态。
- `undo_available` 只对应当前编排的已记录快照。没有快照时发送 `undo_unavailable`，旧计划的记录和 HUD 撤销入口不沿用。
- `recording` 开始和最终 `transcript` 可携带 `continues_plan`，由引擎依据当前等待中的计划设置；UI 据此保留同一计划已完成的步骤。没有该字段时沿用旧协议的显示处理；它不代表用户已确认。
- `audio_level` 是录音回调计算的真实麦克风电平，限定在 0–1，约每 60ms 最多发送一次；停止录音时发送 0。
- 上云统计文件位于 Application Support 下的 DaSheng 隐私目录，权限 `0600`；每条只保存时间戳和 `conversation`、`screen_context`、`selected_text`、`cross_app` 四类固定值，保留滚动 7 天。`privacy_stats` 只读取动作审计与风险审计的文件大小，不读取内容；`clear_privacy_usage` 只操作上云统计文件，不清理动作/风险审计。
- 日志不能包含录音、剪贴板正文、API Key 或未脱敏屏幕内容。
- `turn_timing` 单独报告 `recording_ms`（录音有效帧时长）、`asr_ms`（真实转写调用）和 `reply_ready_ms`（最终转写至首条回复就绪，非扬声器首声）；未观测为 `null`。终端文本注入不伪造录音或 ASR 耗时。默认不落盘；现有验收日志开关仅记录这些数字或空值，不记录本轮正文。

## 状态模型

界面状态统一为：

- `idle`：可用但未录音。
- `listening`：正在采集麦克风。
- `thinking`：转写、理解、执行或等待 LLM。
- `speaking`：正在朗读。
- `error`：本轮失败，可恢复。
- `paused`：麦克风暂停，其他受控功能仍可用。
- `permission_needed`：当前动作缺少权限，等待用户处理。

状态以 engine 事件为准，SwiftUI 不根据动画或超时猜测执行结果。Esc 和停止按钮发送中止命令，并立即把界面切回可恢复状态；已完成动作保持原结果。

HUD 与菜单栏按当前界面语言显示已知的安全暂停、麦克风占用与锁屏后恢复提示；未知事件的既有错误正文原样回退。文案选择不参与安全判定，也不随语言切换改变暂停状态。

HUD 的六种视觉状态不新增业务状态值：`recognizing` 由 `transcribing.active=true` 派生，转写结束后回到真实的 `thinking`。`speaking` 当前只同步真实开始与结束，因为既有 `/usr/bin/say` 调用没有输出音量采样接口，不能用模拟振幅冒充真实播放电平。

球体由 `HUDOrbView` 在 `WKWebView` 中加载与 `ai-orb-replica.html` 相同的 WebGL 渲染器。Swift 将版本化 `HUDOrbSettings.json` 注入页面，并把真实语音状态、音频电平和频谱传给 `window.__zaiaOrb`。画布和页面背景保持 100% 透明，原生层不再绘制黑色圆形；WebGL 尺寸倍率固定为 `1.0`，第 2 预设当前整体亮度为 `0.13`。HUD 使用 `.normal` 窗口层级和非 floating panel，不永久占据其他 App 上方；菜单栏入口可显式将 HUD 带到前台。窗口本身保持透明，不绘制矩形背景或窗口阴影。HUD 文字每 0.75 秒采样下层文字区域的平均亮度：深色背景白字、浅色背景黑字；没有采样权限或采样失败时使用白字和对比阴影。

## 系统状态管理（T92 设计约束）

沿用现有原生 helper 和 Swift 主进程的系统事件桥；在执行端归拢为一个逻辑上的 `System State Manager`。它提供只读状态和变化通知，供语音、桌面执行和后续 Agent 使用；最终门禁由执行入口复核，不能由各 Agent 自行探测、覆盖或依据旧快照放行。先复用 `RuntimeSafetyState`，不另建常驻服务，也不让 GUI 和终端各维护一套探测规则。

- **状态与授权分离。** 锁态为 `locked / unlocked / unknown`。系统睡眠、显示器电源、图形会话归属、安全输入各自独立；亮屏、唤醒或会话切回都不等于解锁。信号缺失、失联或无法确认当前会话时，不把旧的 `unlocked` 当作新的放行依据。屏幕共享、远程控制和多用户会话可按需补独立状态，不改变锁态含义。
- **T92 保持进程运行，分开管理敏感交互。** 主动锁屏请求期间，状态管理器关闭新指令通道；系统调用及回执结束后进入等待显式恢复状态，不退出引擎。外部暂停或安全检测仍拦截新指令、录音、播报和桌面操作。仅在明确锁定且非安全输入时，已接单计划按原顺序继续本地查找和状态查询；保留结构化游标及已完成结果，不重放原始指令或旧确认。主动继续后重新检查，无法核对的前台目标不执行。本人解锁后首次主动录音可发起安全复核；通过后同进程恢复，不自动打开麦克风、不解除用户手动设定的暂停。菜单恢复仍保留；兼容判定仅限可读、当前用户的已登录本机控制台，没有检测到锁定提示时允许交互。明确锁定、安全输入、无效或非控制台状态仍阻断；公开锁态仍可能未知，兼容判定不证明解锁。
- **后台能力另行决策。** 本地唤醒词检测不等于开启对话：若后续批准锁屏监听，限于本地判断唤醒词，不保留录音、不转写、不联网、不触发任务。锁屏对话不能凭唤醒词放行，须另定授权策略。已开始的纯本地只读工作不因锁屏取消；这不授权新指令、扩大文件范围、接触桌面或联网。唤醒与锁屏对话属于另行授权选项，本轮未开启。

## 资源与路径

最终 App 使用固定相对路径，不依赖项目目录、Homebrew 或开发虚拟环境：

```text
Contents/Resources/engine/...
Contents/Resources/models/whisper/ggml-small.bin
Contents/Resources/whisper/bin/whisper-cli
Contents/Resources/whisper/lib/*.dylib
Contents/Resources/helpers/dasheng-permissions
Contents/Resources/helpers/DaShengBargeIn.app
Contents/Resources/HUDOrbSettings.json
Contents/Resources/HUDOrbWebView.html
```

Python engine 在启动时通过 App 环境变量或自身位置解析资源根目录，并将现有模块的模型、CLI 和 helper 常量指向 App 内路径。路径适配只能改变资源来源，不改变命令参数、安全校验或业务逻辑。

开发模式允许从仓库运行；打包模式不得回退到 `/opt/homebrew` 或当前 `.venv`。

## 权限与签名

不启用 `com.apple.security.app-sandbox`。首轮 entitlements：

- 主 App：`com.apple.security.device.audio-input`、`com.apple.security.automation.apple-events`
- Python engine：音输入和 AppleEvents；仅在必要时考虑 `com.apple.security.cs.disable-library-validation`
- barge-in helper：麦克风与语音识别用途
- whisper-cli、动态库和其他 helper：Hardened Runtime；动态库按嵌套代码规则签名

默认不加入 `get-task-allow`、JIT、unsigned executable memory 或全局 DYLD 环境变量权限。若真实签名验证证明必须放宽，必须在 `reports/distribution.md` 记录失败证据、最小权限和验证结果。

本机自用构建默认调用 `scripts/resolve_codesign_identity.sh` 选择有效 Apple Development 身份，并把证书 SHA-1 持久化到 Git 忽略的 `.signing/codesign-identity`。主 App 与 `DaShengBargeIn.app` 的 designated requirement 均绑定各自 bundle ID 和证书，不绑定 cdhash，因此代码内容重建不会改变 TCC 身份。显式设置 `DASHENG_CODESIGN_IDENTITY=adhoc` 才使用 ad-hoc 回退。

从旧 ad-hoc 包迁移到稳定签名时，macOS 会把权限视为新身份，必须为麦克风、辅助功能、屏幕录制、语音识别和自动化分别完成最后一次授权；授权后同一证书和 bundle ID 下重建应保留权限。

`Info.plist` 包含：

- `NSMicrophoneUsageDescription`
- `NSAppleEventsUsageDescription`
- `NSScreenCaptureUsageDescription`
- `NSSpeechRecognitionUsageDescription`
- `LSUIElement=true`

权限只在动作首次使用时申请。Accessibility 与 Screen Recording 使用系统预检和深链；Automation 针对具体目标 App 触发；麦克风和 Speech Recognition 通过实际采集动作触发。权限撤销后下一次调用必须重新检查并显示恢复入口。

## 构建与签名顺序

1. 在独立构建虚拟环境安装固定版本构建工具和运行依赖，并解析或复用持久化代码签名身份。
2. 构建 Swift 主程序、权限 helper、barge-in helper 和 Python onedir engine。
3. 复制模型、whisper-cli 及其动态库，修正 `@rpath` 和安装名。
4. 签名最深层动态库和 helper，再签名 Python engine 内部可执行文件，最后签名主 App。
5. 使用 `codesign --verify --deep --strict` 验证签名结构。
6. 本机自用包使用 Apple Development 签名；只有正式公开分发才构建 DMG、使用 Developer ID 并提交公证。
7. `stapler staple`、`stapler validate`、`spctl` 和干净环境验收。

构建脚本不得接收明文密码。公证凭据通过 `notarytool` 的本机 Keychain profile 提供；缺少证书或凭据时任务标记 `WAITING_USER`，仍可完成 ad-hoc 构建和脚本测试。

## 失败与恢复

- engine 启动失败：显示资源缺失或签名错误，提供重试和查看本地日志入口。
- ASR 失败：保留错误状态，不删除用户历史中的上一轮结果。
- 权限缺失：停止当前动作，不自动重复申请；提供对应系统设置入口。
- 确认超时或界面关闭：取消未执行步骤，已完成步骤保留并显示。
- 安全输入：公开 `IsSecureEventInputEnabled()` 为 true 时停止麦克风与听写、丢弃当前未完成录音，并要求显式恢复。
- 锁屏：公开探针目前返回 `unknown`；生产 `runtime-safety` 仍使用未列入 Apple 标准会话属性的 `CGSSessionScreenIsLocked` 键，因此不能宣称锁屏自动检测或拒执已由公开 API 验证。T92 锁屏分支保持 blocked。
- `ExistingActionExecutor` 仅为 `sys.power` 的 `action=lock` 发送固定 Control-Command-Q 快捷键；执行结果只表示快捷键已发送，锁屏状态需现场核对。语音引擎留在当前进程但锁屏尝试不朗读、不开启新录音；睡眠和关闭显示器仍未接入。
- HUD 全屏或屏幕共享异常：按 SP-17 降级，允许菜单栏显示状态和手动隐藏。
- 应用崩溃：下次启动读取本地历史，不恢复未确认的高风险动作。

## 不变量

- UI 不能绕过现有执行器直接调用系统命令。
- 高风险步骤必须经现有确认状态；R3 默认点击确认卡片发送 `confirm_execution`，R2 可使用语音明确确认或 HUD 按钮；R3 `sys.power` 锁屏也接受实时麦克风的明确语音确认。其他 R3 不接受语音放行。
- R2/R3 确认卡片必须复述风险级、关键参数和影响范围；R3 的一次性 token 在对应步骤执行前消费，不能跨步骤或重放。
- 多步编排的 R0/R1 每次尝试写入最小动作审计，只含动作 ID、步骤、尝试次数、意图、风险、状态、结果码和来源，不含转写、参数、描述或结果正文；开始审计失败时不得执行该动作，结束审计失败时不得自动重跑已发起动作。已处理且明确返回结果的常用单步动作只追加一条完成态元数据；结构化结果区分 succeeded/failed，纯字符串系统动作记录 completed/returned，不推断业务成功，也不伪造开始时间。文本改写、撤销、朗读、会话控制和停止只记录结果状态，不记录正文或目标。R2/R3 仍使用独立强审计。
- 原始音频只用于一次本地转写，完成后删除。
- 未脱敏屏幕文本不进入 UI 历史或 LLM。
- App Sandbox 始终关闭；Hardened Runtime 始终开启。
- 终端入口保持可运行。

## 验证

- Swift：`swift test` 覆盖事件解码、状态机、历史持久化和权限映射。
- Python：新增 engine 协议单元测试；现有 `make test` 全部通过。
- HUD 配置：Swift 测试必须成功解码第 2 套柔光薄雾 JSON，并校验 `audio_level` 事件与状态映射。
- 构建：稳定 Apple Development 包、`codesign --verify --deep --strict`、designated requirement 对比、启动和退出清理。
- UI：SP-17 焦点、全屏、多屏、屏幕共享、VoiceOver、Esc 和 CPU 检查。
- 分发：Developer ID、notarytool、stapler、spctl、DMG 安装和新用户账户验收。

## 未决技术风险

- Apple Development 证书续期或替换会改变代码身份，届时每种 TCC 权限仍需重新授权一次。
- PyInstaller onedir 运行时能否在最小 entitlements 下通过公证。
- whisper-cli Homebrew 动态库必须重新布局并重签名。

