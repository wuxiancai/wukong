# DaSheng macOS 分发与权限指南

最后更新：2026-12-06 04:23:00（Asia/Shanghai）

## 当前状态

- ad-hoc Hardened Runtime App 已构建并验证：`.build/macos-app/DaSheng.app`。
- 正式 Developer ID 签名和公证尚未执行。
- 当前 Keychain 只有 Apple Development 证书，没有 `Developer ID Application`。
- 未配置可验证的 notarytool Keychain profile。
- 外部干净 Mac 验收尚未执行。

本地分发脚本已经完成；真实公证需要产品负责人安装证书并在本机配置公证凭据。

## 分发约束

- 不使用 App Sandbox。
- 主 App、Python engine、helper 和 whisper 可执行文件全部启用 Hardened Runtime。
- 正式分发使用 Developer ID Application，不走 App Store。
- 凭据只保存在本机 Keychain，不写入仓库、日志或脚本。

## Entitlements

主 App 与 Python engine：

```xml
com.apple.security.device.audio-input = true
com.apple.security.automation.apple-events = true
```

barge-in helper：

```xml
com.apple.security.device.audio-input = true
```

当前不包含：

- `com.apple.security.app-sandbox`
- `com.apple.security.cs.disable-library-validation`
- `com.apple.security.get-task-allow`
- JIT 或 unsigned executable memory

最小 entitlements 下的 ad-hoc App 和 Python engine 均已实际启动通过。

## 构建

ad-hoc 构建：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
scripts/build_macos_app.sh
```

正式 Developer ID 构建：

```bash
DASHENG_CODESIGN_IDENTITY="Developer ID Application: Your Name (TEAMID)" \
    scripts/build_macos_app.sh
```

构建顺序：

1. 创建隔离 `.build/app-build-venv` 并安装固定 PyInstaller。
2. PyInstaller 生成 onedir Python engine。
3. 构建 Swift release 主程序和 helper。
4. 复制模型、whisper-cli、动态库和 helper。
5. 修正所有动态库加载路径。
6. 从最深层 Mach-O 开始签名。
7. 使用主 App entitlements 签名 App 和 engine。
8. 最后签名 App bundle 并执行 `codesign --verify --deep --strict`。

## 验证

```bash
scripts/verify_macos_app.sh
```

检查项：

- Info.plist 格式。
- 必需资源和可执行权限。
- deep/strict 签名。
- 不含 `disable-library-validation`。
- 不含 `/opt/homebrew` 绝对动态库依赖。
- bundled engine 完成 NDJSON 文本注入闭环。
- bundled whisper-cli 使用 App 内模型完成中文 WAV 转写。
- 运行后签名仍然有效。

ad-hoc 签名被 `spctl` 拒绝是预期行为，不能作为可分发包。

## Developer ID 与公证

产品负责人需要准备：

1. Apple Developer Program 账号。
2. 安装 `Developer ID Application` 证书。
3. 在系统 Keychain 中创建 notarytool profile。

示例：

```bash
xcrun notarytool store-credentials "dasheng-notary" \
    --apple-id "你的 Apple ID" \
    --team-id "TEAMID" \
    --password "App 专用密码"
```

凭据命令由产品负责人在本机执行，不要把密码发给 Codex，也不要写入项目文件。

执行公证：

```bash
DASHENG_CODESIGN_IDENTITY="Developer ID Application: Your Name (TEAMID)" \
DASHENG_NOTARY_PROFILE="dasheng-notary" \
    scripts/notarize_macos_app.sh
```

脚本依次执行：

1. 使用 Developer ID 构建和签名 App。
2. 创建 DMG。
3. 签名 DMG。
4. `notarytool submit --wait`。
5. `stapler staple`。
6. `stapler validate`。
7. `spctl` 检查。

## 权限授予步骤

程序启动时不批量请求权限。首次使用对应能力时：

1. 麦克风：点击开始录音；系统询问后允许。
2. Accessibility：首次窗口、菜单或文字操作；在“隐私与安全性 → 辅助功能”允许 DaSheng。
3. Automation：首次控制具体 App；系统按目标 App 询问。
4. Screen Recording：首次读取当前窗口；在“隐私与安全性 → 屏幕与系统音频录制”允许 DaSheng。
5. Speech Recognition：首次启用语音打断时按需申请。

权限撤销后，下一次操作重新检查并显示恢复入口；应用不得崩溃。

## 干净 Mac 验收

在未安装 Xcode、未登录开发者账号的新用户账户或外部干净 Mac：

1. 下载 DMG，核对 SHA-256。
2. 挂载并把 DaSheng 拖入 Applications。
3. 首次打开，确认 Gatekeeper 允许 Developer ID 公证应用。
4. 逐项完成渐进授权。
5. 用真实麦克风说“现在几点了”。
6. 验证窗口、Automation 和屏幕读取的拒绝/允许路径。
7. 在系统设置撤销权限，确认下次操作明确降级。
8. 退出并重启，确认历史和设置保留、未执行动作不恢复。
9. 运行卸载脚本，确认本地配置和缓存被清理。

```bash
scripts/uninstall_dasheng.sh
scripts/uninstall_dasheng.sh --yes
scripts/uninstall_dasheng.sh --yes --reset-permissions
```

## 当前阻塞

需要在产品负责人机器上完成：

- 安装 Developer ID Application 证书。
- 配置 notarytool profile。
- 在干净 Mac 或新用户账户执行安装、真实麦克风和权限验收。

完成前不能宣称公证通过，也不能发布测试版。

