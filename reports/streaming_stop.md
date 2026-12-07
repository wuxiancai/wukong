# 流式中止与朗读中打断报告

最后更新：2026-12-07 21:03:50（Asia/Shanghai）

## 已实现

- `streaming_asr.py`：可替换流式 ASR 后端协议。
- `WhisperChunkedBackend`：开发期滑动窗口 Whisper 后端，模型可替换。
- `native/barge_in_helper.swift`：本地 Apple Speech 实时关键词监听器。
- `barge_in.py`：通过 LaunchServices 启动 `.app` bundle，轮询本地 JSONL 协议；不保存音频。
- `main.speak_text()`：流式监听 ready 后启动 `say`，检测到停用词立即终止朗读。
- macOS App 在有效 R2/R3 确认卡片播报时收到停用词，会结束 TTS 并自动进入一轮实时录音；只在当前确认仍有效时触发，原倒计时继续，不视为授权。自动回归已覆盖有效 R3、无待确认朗读与过期确认；T90/T91 真实现场复测仍待完成。
- 等待确认/澄清的编排可直接用“停/取消”终止后续步骤。
- Apple Speech 使用 `.dictation` 提示并关闭自动标点；超时消息保留最后一段已识别文本，便于判断“听到了但未命中”和“完全没有识别”两类问题。

## TCC 与签名

初始裸 Swift 可执行文件请求语音识别时被 TCC SIGABRT，因为 Mach-O 和 bundle 都没有可识别的 usage description。修复后：

- 构建最小 `.app` bundle；
- Info.plist 声明 `NSSpeechRecognitionUsageDescription` 和 `NSMicrophoneUsageDescription`；
- 同时把 Info.plist 嵌入 Mach-O `__TEXT,__info_plist`；
- 对 bundle 做 ad-hoc deep signing；
- Python 通过 `open -b` 和 LaunchServices 启动；
- JSONL/pid 临时文件写入 `.build`，使用后删除。

## 真实验收历史

| 轮次 | 结果 |
|---|---|
| 首次长朗读 | `detected=true`，`say` 被终止 |
| 30 秒延迟测试 | `detected=true`，耗时 `21330.35 ms` |
| 开启 voice processing 后 | 30 秒内未检测到 |
| 关闭 voice processing、保留停用词上下文 | 30 秒内未检测到 |

## 2026-12-06 最终复测

- 最终 ad-hoc 构建在真实 TTS 朗读中连续 `4/4` 命中。
- 单说“停”在安静环境中返回 `{"detected": true, "phrase": "停"}`。
- 与 TTS 同时播放时，单说“停”也能终止朗读。
- 三轮长朗读从开始监听到结束分别约 `16.33 s`、`14.68 s`、`16.63 s`。
- 按对齐提示音测得最佳 `cue-to-exit=2007.3 ms`。
- 打包内 `DaShengBargeIn.app` 直接启动返回 `{"ok":true,"on_device":true,"status":"ready"}`。

## 结论

“停/停止/取消”短词识别和连续命中已经恢复；当前主要缺口是停止延迟仍明显高于 `200 ms`。

产品负责人已决定：

- 当前自用版本接受约 2 秒的可用降级，不宣称达到 `200 ms`。
- AEC、独立麦克风输入、真正流式 ASR 等核心改造进入后续版本，并在固定音频和真实办公环境中重新记录命中率、P50/P95 和误触发率。

## 测试

```text
285 tests passed
871 subtests passed
15 Swift tests passed
```
