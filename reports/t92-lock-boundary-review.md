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
