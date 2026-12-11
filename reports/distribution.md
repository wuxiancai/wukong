# DaSheng 本机自用分发报告

最后更新：2026-12-09 21:51:04（Asia/Shanghai）

## 产品决定

产品负责人使用免费 Apple ID，明确选择方案 B：

- 不加入 Apple Developer Program。
- 不申请 Developer ID 或 App 专用密码；本机自用构建使用已经存在的 Apple Development 身份。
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
27d5b26f32194c7e2d1778869ac79bf9b8fc736b4a1bc0c4f82b39df74487767
```

包大小 `464,171,574` 字节，约 443 MiB。SHA 清单：`.build/local-dist/DaSheng-local.zip.sha256`。App 可执行文件 SHA-256：`f509f3549eebab628f8694781c1b440bfe292b85eb9c56fbfe41a21ed26290e5`。App 内容清单 SHA-256：`8f90a9e12e18b0d14d0f9a024d2f0529419f8df934a948c2f9ad97fba560da2b`。

## 构建与验证

```bash
make build-app
make verify-app
make package-local
```

验证结果：

- App 和语音识别 helper 使用 Hardened Runtime 与 Apple Development 签名。
- designated requirement 绑定 bundle ID 和证书，不随构建 cdhash 变化。
- `codesign --verify --deep --strict` 通过。
- bundled Python engine 和 Whisper 中文转写通过。
- 不包含 `/opt/homebrew` 绝对动态库依赖。
- ZIP 内 App 签名仍有效。
- `unzip -t` 检查压缩包内容无错误。
- ZIP 包含 ASCII 文件名的 `INSTALL.md`。
- ZIP 内 `Contents/Resources/HUDOrbSettings.json` 与仓库第 2 预设配置 SHA-256 一致，均为 `b8b225b8aeee07be1e20d98dca8e1853ff58575fea77bf9e2f8bc516c05528ac`；HUD 页面 SHA-256 为 `f87efe0204dd639e7c8a290e50206e4c52a013495527bf28edc75968849e1bbe`。
- 当前构建环境：MacBookAir10,1、arm64、macOS 26.5.1（25F80）。
- 本次复核：2026-12-09 21:51:04（Asia/Shanghai）。新 ZIP 完整性和 SHA 校验通过；解包 App 通过严格签名验证。ZIP 内外 160 个文件和 4 个符号链接，以及执行位均一致；App 已通过 Info.plist、PortAudio、资源及本地合成语音转写校验。
- 历史任务校验值只查任务台账；旧 ZIP 已保留为带时间戳的本机备份。未替换正在使用的 App。
- T90/T91/T93 的现场验收证据分别记录在 `docs/TASKS.md`；包核验本身仍不等于所有真机安全场景已通过。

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
- 从旧 ad-hoc 包迁移到稳定签名时，每项 TCC 权限需要最后一次重新授权；之后同一证书和 bundle ID 下重建不应再次重置。
- 替换或更新签名证书会改变代码身份，仍需重新授权一次。
- 本机自用包不能宣称是公开测试版、正式版或公证包。
- 未来如改为公开分发，需要重新授权方案 A，加入 Apple Developer Program 后再启用 `scripts/notarize_macos_app.sh`。

## 卸载

```bash
scripts/uninstall_dasheng.sh
scripts/uninstall_dasheng.sh --yes
scripts/uninstall_dasheng.sh --yes --reset-permissions
```

