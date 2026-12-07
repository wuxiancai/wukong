# DaSheng 本机自用分发报告

最后更新：2026-12-07 09:53:16（Asia/Shanghai）

## 产品决定

产品负责人使用免费 Apple ID，明确选择方案 B：

- 不加入 Apple Developer Program。
- 不申请 Developer ID、Team ID 或 App 专用密码。
- 不执行 Apple 公证。
- 只在自己或愿意手动指导的受信任 Mac 上使用。

T69 正式 Developer ID 公证和 T70 公证包干净 Mac 验收已按产品决定标记为 `EXCLUDED`。

## 自用包

产物：

```text
.build/local-dist/DaSheng-local.zip
.build/local-dist/DaSheng-local.zip.sha256
```

ZIP 内包含：

```text
DaSheng-local/
├── DaSheng.app
└── INSTALL.md
```

当前 SHA-256：

```text
8c78f6dd5a28d444a28bf6689d838f913b72845812dc664e40b68469b27e090c
```

包大小 `463,649,671` 字节，约 442 MiB。

## 构建与验证

```bash
make build-app
make verify-app
make package-local
```

验证结果：

- App 使用 Hardened Runtime 和 ad-hoc 签名。
- `codesign --verify --deep --strict` 通过。
- bundled Python engine 和 Whisper 中文转写通过。
- 不包含 `/opt/homebrew` 绝对动态库依赖。
- ZIP 内 App 签名仍有效。
- `unzip -t` 检查压缩包内容无错误。
- ZIP 包含 ASCII 文件名的 `INSTALL.md`。
- ZIP 内 `Contents/Resources/HUDOrbSettings.json` 与仓库第 2 预设配置 SHA-256 一致，均为 `b8b225b8aeee07be1e20d98dca8e1853ff58575fea77bf9e2f8bc516c05528ac`。

## 安装

详细中文步骤见 [安装大圣（自用版）](../docs/安装大圣（自用版）.md)。

简要流程：

1. 解压 `DaSheng-local.zip`。
2. 把 `DaSheng.app` 拖入“应用程序”。
3. 双击 DaSheng。
4. 如果 Gatekeeper 拦截，进入“系统设置 → 隐私与安全性”，点击“仍要打开”并确认。
5. 首次使用各能力时再授予麦克风、辅助功能、屏幕录制、自动化和语音识别权限。

## 限制

- 没有 Apple 公证，不能保证其他用户无警告安装。
- 新 macOS 可能要求进入系统设置手动放行。
- 每次重新构建后代码身份可能变化，TCC 权限可能需要重新授予。
- 本机自用包不能宣称是公开测试版、正式版或公证包。
- 未来如改为公开分发，需要重新授权方案 A，加入 Apple Developer Program 后再启用 `scripts/notarize_macos_app.sh`。

## 卸载

```bash
scripts/uninstall_dasheng.sh
scripts/uninstall_dasheng.sh --yes
scripts/uninstall_dasheng.sh --yes --reset-permissions
```

