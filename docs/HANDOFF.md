# DaSheng 开发交接

最后更新：2026-12-04 22:53:46（Asia/Shanghai）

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

`whisper.cpp` 当前未安装，本机有 Homebrew 7.0.16，可安装官方 formula `whisper.cpp 1.9.6`；尚未获得安装授权。若手动下载 v1.9.6 源码，位置见 `third_party/README.md`。

LLM 供应商、模型和 API Key 仍未确定，不影响下一步本地转写。

## 恢复入口

先读 [GOAL.md](GOAL.md)，再查看 [TASKS.md#t06](TASKS.md#t06) 的验证记录。产品负责人下载模型并授权安装 whisper.cpp 后，创建转写任务。
