# 本机自用代码签名稳定性验证

最后更新：2026-12-07 10:34:46（Asia/Shanghai）

## 修复前

旧包使用 ad-hoc 签名：

```text
Signature=adhoc
TeamIdentifier=not set
designated => cdhash H"d327c2e6d37fbd63a1095991bac38f256bfe23a0"
```

TCC 以 designated requirement 识别 App。ad-hoc requirement 直接绑定 cdhash，因此任何重建都可能被 macOS 视为新 App。

## 稳定身份

- 本机存在有效 Apple Development 身份，构建选择并持久化 SHA-1 `C42DE378377CC52771C812F6C2BA699261C9F56A`。
- 持久化文件为 `.signing/codesign-identity`，权限 `0600`，已被 Git 忽略。
- 主 App 和语音识别 helper 均由同一 Team ID `HFWNA4T469` 的 Apple Development 证书签名。

主 App designated requirement：

```text
identifier "com.dasheng.voice-agent" and anchor apple generic
and certificate leaf[subject.CN] = "Apple Development: ..."
and certificate 1[field.1.2.840.113635.100.6.2.1] exists
```

语音识别 helper designated requirement：

```text
identifier "com.dasheng.voice-agent.barge-in" and anchor apple generic
and certificate leaf[subject.CN] = "Apple Development: ..."
and certificate 1[field.1.2.840.113635.100.6.2.1] exists
```

两条 requirement 都不包含 cdhash。

## 连续构建

| 构建 | 主 App cdhash | designated requirement |
|---|---|---|
| 第一次 | `0e1ed28a5e09c2a15426907c50ee3205bcb65e79` | 稳定证书 requirement |
| 第二次 | `6c327c44a9bac99483602d047b98094c3f51e9b9` | 与第一次完全相同 |
| 授权后重建 | `910ebf801d2c09a9214ef94fbb3bcc440ca27e49` | 与前两次完全相同 |

cdhash 随构建变化，但 requirement 不变。

## 真实 TCC 验收

1. 启动稳定签名 App。
2. 产品负责人授权麦克风，设置显示“麦克风：已授权”。
3. 完全退出 App 并再次完整重建。
4. 重新启动后打开设置，麦克风仍显示“已授权”，没有再次弹窗。

辅助功能、屏幕录制、语音识别和自动化使用相同稳定代码身份；从旧 ad-hoc 包迁移后，每项只需最后一次授权。

## 结论与限制

- 重建后按 cdhash 反复授权的问题已修复。
- 本轮真实验收使用麦克风作为代表权限。
- Apple Development 证书续期、替换或显式使用 ad-hoc 时，代码身份会变化，仍需重新授权。
- 本机自用签名不改变没有 Developer ID、没有公证、未公开分发的前提。
