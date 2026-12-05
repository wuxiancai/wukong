# 流式中止与朗读中打断报告

最后更新：2026-12-06 02:03:16（Asia/Shanghai）

## 已实现

- `streaming_asr.py`：可替换流式 ASR 后端协议。
- `WhisperChunkedBackend`：开发期滑动窗口 Whisper 后端，模型可替换。
- `native/barge_in_helper.swift`：本地 Apple Speech 实时关键词监听器。
- `barge_in.py`：通过 LaunchServices 启动 `.app` bundle，轮询本地 JSONL 协议；不保存音频。
- `main.speak_text()`：流式监听 ready 后启动 `say`，检测到停用词立即终止朗读。
- 等待确认/澄清的编排可直接用“停/取消”终止后续步骤。

## TCC 与签名

初始裸 Swift 可执行文件请求语音识别时被 TCC SIGABRT，因为 Mach-O 和 bundle 都没有可识别的 usage description。修复后：

- 构建最小 `.app` bundle；
- Info.plist 声明 `NSSpeechRecognitionUsageDescription` 和 `NSMicrophoneUsageDescription`；
- 同时把 Info.plist 嵌入 Mach-O `__TEXT,__info_plist`；
- 对 bundle 做 ad-hoc deep signing；
- Python 通过 `open -b` 和 LaunchServices 启动；
- JSONL/pid 临时文件写入 `.build`，使用后删除。

## 真实验收

| 轮次 | 结果 |
|---|---|
| 首次长朗读 | `detected=true`，`say` 被终止 |
| 30 秒延迟测试 | `detected=true`，耗时 `21330.35 ms` |
| 开启 voice processing 后 | 30 秒内未检测到 |
| 关闭 voice processing、保留停用词上下文 | 30 秒内未检测到 |

## 结论

流式接口和本地监听链路可行，且至少一次真实检测成功；但当前 Apple Speech 在扬声器播放自身 TTS 时无法稳定分离用户口令，延迟和命中率均不满足 P95 ≤200 ms 的实时打断目标。

T51 保持 `WAITING_USER`，不创建完成 tag。下一步需要：

- 使用可靠 AEC 或独立麦克风输入；
- 或接入真正流式的 ASR 模型（开发期 Whisper，正式版替换）；
- 在固定音频/真实办公环境中记录命中率、P50/P95 和误触发率。

## 测试

```text
257 tests passed
870 subtests passed
```
