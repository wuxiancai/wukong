# DaSheng 本机稳定签名 App 打包验证

最后更新：2026-12-07 10:34:46（Asia/Shanghai）

## 构建

命令：

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
scripts/build_macos_app.sh
```

产物：

```text
.build/macos-app/DaSheng.app
```

包大小约 `505 MB`，主要由约 `465 MB` 的 Whisper small 模型和 Python onedir engine 构成。

## 资源布局

```text
DaSheng.app/Contents/
├── MacOS/DaSheng
├── Info.plist
└── Resources/
    ├── engine/dasheng-engine + _internal
    ├── helpers/dasheng-permissions
    ├── helpers/DaShengBargeIn.app
    ├── models/whisper/ggml-small.bin
    └── whisper/bin + lib
```

## 已验证

- PyInstaller 6.16.0 在隔离 `.build/app-build-venv` 中构建 onedir engine。
- Python engine 从 App 资源根读取 helper，权限状态探测成功。
- 文本注入“现在几点”完成 transcript、intent、reply 和 turn_completed 事件。
- bundled whisper-cli 使用 App 内模型，固定中文 WAV 输出“你好,我是大盛,现在测试中文语音转写。”
- `whisper-cli`、whisper/ggml/omp 动态库不再包含 `/opt/homebrew` 绝对依赖。
- `codesign --verify --deep --strict` 通过。
- 主 App、engine 和 barge-in helper 使用 hardened runtime；本机默认使用持久化 Apple Development 身份。
- 主 App 与 barge-in helper 的 designated requirement 绑定 bundle ID 和证书，不绑定 cdhash。
- App 启动后 Swift 主进程和 bundled engine 形成正确父子进程，退出后无孤儿进程。
- 运行期转写日志、临时 WAV 和 `.env` 改到 `~/Library/Application Support/DaSheng`，不会写入 App 包或破坏签名。

可复现验证：

```bash
scripts/verify_macos_app.sh
```

该脚本检查资源、签名、最小 entitlements、Homebrew 绝对依赖、engine NDJSON 闭环和 bundled Whisper 转写；运行后再次执行 `codesign --verify --deep --strict` 仍通过。

## Entitlements

当前有效权限只有：

- `com.apple.security.device.audio-input`
- `com.apple.security.automation.apple-events`

实测最小 entitlements 下 engine 和 App 均可启动，因此当前不包含 `disable-library-validation`。

## 当前限制

- Apple Development 签名仍不满足 Gatekeeper 对外分发要求，未做公开分发或公证评估。
- 尚未 Developer ID 签名和公证。
- 稳定签名已完成两次连续构建 requirement 对比和一次麦克风 TCC 重建保留验收；其他 TCC 权限需在首次使用时各自最后一次授权。

