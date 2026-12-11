# T92 终版锁屏拒执：信号核对

## 本机只读复现

在 macOS 26.5.1 的正常桌面运行，没有锁屏、启用麦克风、读取密码/钥匙串、申请权限或修改生产代码：

| 观测 | 结果 | 能说明什么 |
|---|---|---|
| `.build/dasheng-permissions runtime-safety` | `screen_locked:false` | 生产 helper 读未文档化会话键，缺失也得到 false。这个布尔值不能区分「确认未锁」和「无法判定」。 |
| `.build/dasheng-permissions public-runtime-status` | `screen_lock_status:unknown`、`session_on_console:true` | 公开观测和生产 helper 是两条不同命令；在控制台并不等于未锁。 |
| `NSApplication.shared.isProtectedDataAvailable` | `true` | 只说明本轮 AppKit 可访问受保护数据，不能作为可靠的锁屏放行票据。 |
| 当前 App 签名 entitlements | 无 `com.apple.developer.endpoint-security.client` | 当前版本不能直接部署 Endpoint Security 事件监听。 |

7 项相关回归通过，覆盖现有安全状态拒绝和验收探针语义；这些不是新锁屏实测，不代表 T92 已通过。原有真实安全输入暂停、恢复证据仍有效。

## 公开候选与取舍

- [Core Graphics 会话属性](https://developer.apple.com/documentation/coregraphics/window-server-session-properties)没有锁屏字段；[NSWorkspace 会话切出](https://developer.apple.com/documentation/appkit/nsworkspace/sessiondidresignactivenotification)只保证会话切换语义。二者不能证明未锁。
- [AppKit 受保护数据通知](https://developer.apple.com/documentation/appkit/nsapplicationprotecteddatawillbecomeunavailablenotification)可触发保守暂停，不能据其恢复来自动放行。[Apple DTS 对 macOS 场景的说明](https://developer.apple.com/forums/thread/850327)也明确没有这一锁屏保证。
- [Endpoint Security 锁屏事件](https://developer.apple.com/documentation/endpointsecurity/es_event_lw_session_lock_t)和 SDK 的 unlock 事件最贴近目标，但 [Apple 专项授权](https://developer.apple.com/documentation/bundleresources/entitlements/com.apple.developer.endpoint-security.client)是必要前提。SDK 说明事件的图形会话 ID 不等于审计会话 ID；订阅本身也不等于已获得启动时的锁态快照。若进入可部署验证，应先证明会话绑定、启动/重启和事件丢失后的保守处理，不能仅凭一次通知得出终版通过。

## 终版验收边界

按原冻结要求保留 `BLOCKED`，待有可信实现；不以私有键、屏幕是否熄灭、空闲时长、登录窗口名或受保护数据可用来证明未锁。也不把「所有状态都拒绝」误当作完成：必须同时验证已知安全时正常使用。若产品决定采用前台人工恢复/显式确认替代部分自动锁屏感知，应先明确缩小支持范围并记录基线变更，不能称为原要求达标。

合格候选进入生产前，至少覆盖：启动及重启时已锁/未知、锁定时停止采集并拒绝新指令、清理尚未执行的指令和确认、锁定期间没有转写/上云/写入、解锁不重放旧指令、显式恢复后正常执行，以及快速切换用户和休眠唤醒。录音/语言失败不能代替锁屏拒绝证据。真实测试须本人锁屏和解锁；不由开发者操作或留存登录数据。

## 已选路线：Endpoint Security 可部署性（不申请、不安装）

负责人确认保留冻结版原要求，只验证 Apple 授权路线。

1. **SDK 与本机运行分开看。** Apple SDK 的 `libEndpointSecurity` 可正常链接，存在 LoginWindow 的锁定/解锁通知。macOS 26.5.1 上把临时测试程序直接以当前普通用户运行，只调用 `es_new_client`、不订阅事件，实际返回 `ERR_NOT_PRIVILEGED (5)`。这验证了普通进程的权限门槛，不是 `ERR_NOT_ENTITLED` 实测；正式 App 的签名清单另证未包含 Endpoint Security 专项 entitlement。本轮没有提权、安装扩展或改变系统权限。
2. **开发与分发要分别验证。** [Apple 对专项授权的说明](https://developer.apple.com/documentation/BundleResources/Entitlements/com.apple.developer.endpoint-security.client)要求向 Apple 申请。[受管权限签名配置](https://developer.apple.com/help/account/reference/provisioning-with-managed-capabilities/)说明批准可只覆盖部分分发方式，[Apple DTS 的 Endpoint Security 示例](https://developer.apple.com/forums/thread/721563)进一步区分开发授权和 Developer ID 分发授权。没有发现当前免费自用签名能跳过这些门槛，也没有依据保证个人应用获批。若采用系统扩展，还需按 [Apple 系统扩展示例](https://developer.apple.com/documentation/endpointsecurity/monitoring-system-events-with-endpoint-security)单独设计部署与用户批准流程。不能以会员、开发签名或一次开发授权替代正式分发授权。
3. **拿到授权后仍有安全门槛。** 验证图形会话绑定、冷启动/监控重启时的状态来源，以及延迟或遗漏通知时是否能保守禁用。[`global_seq_num`](https://developer.apple.com/documentation/endpointsecurity/es_message_t/global_seq_num)可发现后续消息所暴露的序号缺口；据此不能断言最后一个未届达的锁屏事件不存在。收到“解锁”也不能自动重放旧语音或旧确认。这些条件尚无部署证据。

若后续获准向 Apple 咨询，先确认两件事：仅订阅本人图形会话的锁定/解锁、用于停止录音及拒绝命令，是否符合这个语音工具的开发与 Developer ID 分发授权范围；有没有公开支持的方式，把实时事件绑定到本 App 的图形会话，并在观察者启动或失联恢复时取得可信初始状态。确认前不建议仅为这一个功能付费加入开发者计划。

## T92 范围恢复与合并

产品负责人确认原要求保留，主动锁屏子项归入同一个 T92，原实施提交与历史标签仍可追溯。

- 本机只读运行 `/usr/bin/eslogger --list-events`，确认两个 LoginWindow 事件名。系统自带手册明确：真正订阅需要管理员权限和完全磁盘访问，输出不是供 App 依赖的稳定接口。因此可作为将来的受控观测工具，**不**作为 DaSheng 的生产锁态判定。没有运行带权限的事件订阅，也没有锁屏。
- 运行时已先处理收到锁定或未知状态后的拒绝行为；这个回归不证明当前签名已能取得真实锁屏事件。生产来源与真实现场闭环仍是本任务阻塞。

## 分开观察图形会话、显示器和系统睡眠

负责人明确区分锁定、正常未锁和睡眠/显示器关闭。建模时显示器电源是独立信号，系统入睡/唤醒是事件；锁状态仍另列 `unknown`，不可从屏幕亮灭或控制台归属推导。依据：[公开会话属性](https://developer.apple.com/documentation/coregraphics/window-server-session-properties)、[显示器睡眠状态](https://developer.apple.com/documentation/coregraphics/cgdisplayisasleep%28_%3A%29)、[AppKit 屏幕睡眠通知](https://developer.apple.com/documentation/appkit/nsworkspace/screensdidsleepnotification)。

在真实正常桌面读回 macOS 26.5.1：会话存在、当前会话在控制台、主显示器 awake；私有 `CGSSessionScreenIsLocked` 字段**不存在**。这解释旧实现返回 false 的原因，不能把它算作已验证的解锁信号。这是正常桌面的单次读回；本人锁屏/解锁采样见下。

`spikes/t92_session_probe.swift` 仅输出时间、事件和上述状态，不记录用户名、屏幕和录音，也不依赖管理员权限。默认单次读回；加 `--watch` 后监听公开的系统睡眠、显示器睡眠及会话切换通知，另每 4 秒观察状态变化，60 秒结束。私有字段只进单独的提示列，绝不填入可信锁态。4 秒校验适用于观测和诊断，不能凭它承诺「锁起即停」；生产门禁仍未接入该探针。

本人验证时可在正常桌面的终端运行 `/usr/bin/swift spikes/t92_session_probe.swift --watch`，看到 snapshot 后按 Control+Command+Q，等约 8 秒，自行解锁并等待 finished；只核对这几行。无需修改电源、系统权限或运行大圣的麦克风；这一轮只验证本机线索，不能以两次观测代替可靠的系统契约。

### 本人真实系统快捷键采样

按本轮步骤操作后，负责人提供三条脱敏观测（UTC+08:00）：

| 时间 | 私有锁屏提示 | 主显示器 | 在控制台 | 公开可信锁态 |
|---|---|---|---|---|
| 22:53:59 | unknown | awake | yes | unknown |
| 22:54:11 | locked | awake | yes | unknown |
| 22:54:15 | unknown | awake | yes | unknown |

这一次真实锁屏中，私有字段确实出现正向提示；显示器一直是 awake，控制台状态一直为 yes。解锁后提示消失而不是变成明确的 unlocked。因每 4 秒采样且未独立记录用户按键时刻，不推算检测延迟；不外推为系统菜单、自动锁屏、切换会话或其他 macOS 版本的证据。该提示最多可作为额外拒执线索，不能作为自动恢复或开放麦克风的依据。

只读诊断取样完成，不需重复同一轮。后续生产方案仍需证明安全恢复与未知状态默认拒绝，不能因这一次观测关闭 T92。

## 公开源码复核：IORegistry、Electron 和 Codex

在本机 macOS 26.5.1（25F80，Darwin 25.5.0 / XNU 12377.121.6）读取正常桌面，确实多得到一个**显式布尔值**：IORegistry 的 `IOConsoleLocked=false`；此时 Core Graphics 私有字段仍缺失，公开会话字段显示 on-console / login-done，主显示器 awake。这个值不是把缺失字段填成 false，但它也不是本图形会话的未锁证明。

| 候选 | 实际依据 | 对 T92 的结论 |
|---|---|---|
| IORegistry `IOConsoleLocked` | 本机普通用户可通过 [公开的 IOKit 读取函数](https://developer.apple.com/documentation/iokit/1514293-ioregistryentrycreatecfproperty/) 取得该值。核对 [同版本 XNU 的更新逻辑](https://github.com/apple-oss-distributions/xnu/blob/xnu-12377.121.6/iokit/Kernel/IOService.cpp#L7506-L7581)：它是 registry root 上的全局值，与活跃控制台登录状态、系统电源、启动器状态及锁屏时间有关。 | 公共读取函数不等于该属性有公开契约。不能把 false 当作当前图形会话未锁；也不能把 true 一律解释为屏幕已锁，它也可能因为系统睡眠或无控制台登录而为真。一次正常桌面读回不证明锁定转场。 |
| Electron 的 `lock-screen` / `unlock-screen` | [Electron macOS 源码](https://github.com/electron/electron/blob/main/shell/browser/api/electron_api_power_monitor_mac.mm) 订阅系统分布式通知名称，并未提供可信初始快照。Apple 的 [DistributedNotificationCenter 文档](https://developer.apple.com/documentation/foundation/distributednotificationcenter?language=objc) 不保证安全通信；[Apple DTS](https://developer.apple.com/forums/thread/850327) 把这些锁屏广播归为实现细节。 | 通知可记录或用于保守撤销，不能在启动、重启或漏收时证明未锁；`unlock` 不放行。引入 Electron 不改善来源。 |
| Codex CLI 和其他应用的会话探测 | [Codex CLI macOS 源码](https://github.com/openai/codex/blob/main/codex-rs/tui/src/session_lock/macos.rs) 读同一 Core Graphics 私有提示。 | 适合其自身策略，不能替代大圣要求的正向解锁证明。 |
| 公开系统信号 | [Apple DTS](https://developer.apple.com/forums/thread/850327) 明确 AppKit 受保护数据可用性不能保证覆盖所有图形锁。Endpoint Security 有正式锁/解锁事件，但目前的专项授权、会话绑定与可信启动/失联恢复条件未完成。 | 当前保留原规格不变。既不把屏幕亮着、任一私有否定值或广播当作解锁授权，也不采用单次状态缓存或自动重放。 |

只读诊断现在同时记录两个提示、公开会话属性、显示器和公开睡眠/切换事件，并加上两种分布式广播作时间对照。不记录身份、屏幕或录音，不修改系统权限，不调用锁屏或解锁。复核可运行 `/usr/bin/swift spikes/t92_session_probe.swift --watch 2`，应有 `snapshot` 和 `finished`；已在正常桌面测得 `io_console_locked_hint=no`、`session_login_done=yes`、`private_lock_hint=unknown`、`screen_lock_status=unknown`。默认仍观察 60 秒；可设 1–1800 秒。250 ms 周期仅用于对照转场提示，不是承诺的检出上限。新增候选的真人锁定/解锁覆盖尚未实测；上次已完成的快捷键取样不需重做，更不能凭新的私有读数把冻结基线标成通过。

**停在产品边界，不再用重测凑通过。** 只要保持“未知不放行”、不采用无契约信号授权、不联系 Apple 或引入额外权限，现有证据仍不足以交付完整 T92。下一条能改变结论的证据是：有可部署的受支持来源，同时给出当前图形会话的初始/实时状态和观测失联语义。仅在找到此类来源后，再把锁屏菜单、快捷键、自动锁定、恢复及重启合并做一次端到端验收；在此之前没有必须请本人执行的重复锁屏试验。
