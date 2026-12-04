# DaSheng 开发交接

最后更新：2026-12-04 23:54:32（Asia/Shanghai）

## 当前状态

项目已完成 [T04](TASKS.md#t04)：从项目 `.venv` 使用 `sounddevice` 录音，第一次回车开始、第二次回车结束，并保存为 `reports/recording.wav`。

当前录音格式为单声道 16 kHz、16-bit PCM。依赖版本固定为 `sounddevice==0.5.6`、`numpy==2.5.5`。

技术验证已生成 2 秒 WAV，`afinfo` 能识别，音频信号不是全零。产品负责人仍未进行“说一句话并播放”的人工听感验收。

[T05](TASKS.md#t05) 已修复系统 Python 找不到 `numpy` 的启动错误。现在直接运行 `python main.py` 会自动使用项目 `.venv`；`python main.py --version` 可只检查环境。

## 如何运行

```bash
cd /Users/wuxiancai/Documents/ChatGPT/wukong
python main.py
```

按第一次回车后开始说话，按第二次回车结束。录音保存在 `reports/recording.wav`。

## 当前等待

请下载 `ggml-small.bin` 到 `models/`。具体地址、大小和 SHA-256 见 `models/README.md`。

`whisper.cpp 1.9.6` 已通过 Homebrew 安装，`whisper-cli` 位于 `/opt/homebrew/bin/whisper-cli` 且帮助命令正常。模型仍在由产品负责人下载。

[T08](TASKS.md#t08) 已接入：录音完成后会调用本地 `whisper-cli`，语言固定为中文，转写文本写入 `reports/recording.txt`。固定回归 3 项测试通过。

[T09](TASKS.md#t09) 已完成：模型 SHA-256 正确，真实 `whisper.cpp 1.9.6` 成功转写已知中文测试 WAV，并完成真实 Qwen 回复与 `say` 朗读。

[T10](TASKS.md#t10) 已完成 `say` 中文朗读，固定使用 `Tingting`（zh_CN），提供 `--say-text` 独立测试。固定回归 5 项通过。

[T11](TASKS.md#t11) 已完成 OpenAI 兼容配置，内置 `qwen`、`openai`、`deepseek`、`custom`；固定回归 10 项通过。

[T12](TASKS.md#t12) 已完成：真实 Qwen `/models` 和 `/chat/completions` 调用成功，`qwen-plus` 返回“测试成功。”。

[T13](TASKS.md#t13) 已完成端到端模拟回归，确认主链路顺序和输出正确，固定回归 11 项通过。

[T14](TASKS.md#t14) 已完成真实麦克风端到端验收。实际录音 5.69 秒，转写为“您好 请用一句话介绍你自己”，Qwen 回复和中文朗读正常，产品负责人确认一切正常。

## 恢复入口

先读 [GOAL.md](GOAL.md)，再查看 [T14](TASKS.md#t14) 和 [TEST-REPORT.md](TEST-REPORT.md)。MVP-1 已完成，后续变更从新的增量任务开始。
